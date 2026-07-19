"""梳理服务 — 去重 + 消歧 + 分类 + 层级推断

O1: Deduplicator — 精确去重 + 语义去重
O2: Disambiguator — 加权消歧评分
O3: Classifier — LLM 推荐 domain→cluster→block
O4: HierarchyInferrer — is_a 层级推断
"""

import hashlib
import json
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.common.llm_client import call_llm
from app.models.candidates import Candidate
from app.models.kg_nodes import KgNode

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════
# Deduplicator — O1 去重
# ═══════════════════════════════════════════════

class Deduplicator:
    """候选实体去重器"""

    @staticmethod
    def exact_dedup(db: Session) -> dict:
        """精确去重：MD5(name+entity_type+source_span) 相同 → 自动合并"""
        candidates = db.query(Candidate).filter(
            Candidate.status.in_(["candidate", "pending_review"])
        ).order_by(Candidate.created_at).all()

        seen = {}
        merged = 0

        for c in candidates:
            key = hashlib.md5(
                f"{c.name}|{c.entity_type}|{c.source_span or ''}".encode()
            ).hexdigest()

            if key in seen:
                # 重复 → 标记为 duplicate
                c.duplicate_of = seen[key].id
                c.status = "duplicate_candidate"
                c.dedup_action = "auto_merge"
                merged += 1
            else:
                seen[key] = c

        if merged:
            db.flush()
        logger.info("Deduplicator.exact: %d duplicates merged", merged)
        return {"exact_duplicates_merged": merged}

    @staticmethod
    def semantic_dedup(db: Session, chroma_client=None, threshold: float = 0.95) -> dict:
        """语义去重：ChromaDB 余弦相似度 > threshold → 标记 duplicate

        MVP 阶段：使用 name+definition 简单字符串匹配替代向量相似度。
        V0.2 迁移至 ChromaDB 向量检索。
        """
        candidates = db.query(Candidate).filter(
            Candidate.status.in_(["candidate", "pending_review"])
        ).order_by(Candidate.created_at).all()

        similar_count = 0
        for i, c1 in enumerate(candidates):
            if c1.status == "duplicate_candidate":
                continue
            for c2 in candidates[i + 1:]:
                if c2.status == "duplicate_candidate":
                    continue
                sim = Deduplicator._text_similarity(
                    f"{c1.name} {c1.definition or ''}",
                    f"{c2.name} {c2.definition or ''}",
                )
                if sim > threshold:
                    c2.duplicate_of = c1.id
                    c2.status = "duplicate_candidate"
                    c2.similarity_score = sim
                    c2.dedup_action = "auto_merge"
                    similar_count += 1
                elif sim > 0.85:
                    c2.status = "similar_candidate"
                    c2.similarity_score = sim
                    c2.dedup_action = "human_review"
                    similar_count += 1

        if similar_count:
            db.flush()
        logger.info("Deduplicator.semantic: %d marked", similar_count)
        return {"semantic_dedup_marked": similar_count}

    @staticmethod
    def _text_similarity(a: str, b: str) -> float:
        """简单文本相似度（MVP 阶段，后续迁移 ChromaDB）"""
        if not a or not b:
            return 0.0
        set_a, set_b = set(a), set(b)
        intersection = len(set_a & set_b)
        union = len(set_a | set_b)
        return intersection / union if union > 0 else 0.0


# ═══════════════════════════════════════════════
# Disambiguator — O2 消歧
# ═══════════════════════════════════════════════

class Disambiguator:
    """候选实体消歧器 — 加权评分公式"""

    @staticmethod
    def score(
        name_similarity: float,
        entity_type_match: float,
        domain_overlap: float,
        neighbor_similarity: float = 0.0,
    ) -> float:
        """消歧评分公式 (REQ-O2a)

        score = name_similarity × 0.45 + entity_type_match × 0.2
              + domain_overlap × 0.2 + neighbor_similarity × 0.15
        """
        return (
            name_similarity * 0.45
            + entity_type_match * 0.2
            + domain_overlap * 0.2
            + neighbor_similarity * 0.15
        )

    @staticmethod
    def disambiguate(c1: Candidate, c2: Candidate) -> dict:
        """计算两个候选之间的消歧评分"""
        name_sim = Disambiguator._name_sim(c1.name, c2.name)
        type_match = 1.0 if c1.entity_type == c2.entity_type else 0.0
        domain_overlap = Disambiguator._domain_sim(
            c1.suggested_domain or "", c2.suggested_domain or ""
        )
        neighbor_sim = 0.0  # MVP 阶段暂不计算邻居项

        total = Disambiguator.score(name_sim, type_match, domain_overlap, neighbor_sim)

        if total >= 0.85:
            action = "auto_merge"
        elif total >= 0.60:
            action = "human_review"
        else:
            action = "keep_separate"

        return {
            "score": round(total, 4),
            "name_similarity": round(name_sim, 4),
            "entity_type_match": type_match,
            "domain_overlap": round(domain_overlap, 4),
            "action": action,
        }

    @staticmethod
    def batch_disambiguate(db: Session) -> dict:
        """批量消歧：对所有 similar_candidate 标记的候选执行消歧"""
        similars = db.query(Candidate).filter(
            Candidate.status == "similar_candidate",
            Candidate.duplicate_of.isnot(None),
        ).all()

        results = []
        for c in similars:
            master = db.query(Candidate).filter(Candidate.id == c.duplicate_of).first()
            if master:
                r = Disambiguator.disambiguate(c, master)
                r["candidate_id"] = c.id
                r["master_id"] = master.id
                results.append(r)

                if r["action"] == "auto_merge":
                    c.status = "duplicate_candidate"
                    c.similarity_score = r["score"]
                    c.dedup_action = "auto_merge"
                elif r["action"] == "human_review":
                    c.dedup_action = "human_review"
                    c.similarity_score = r["score"]

        if results:
            db.flush()
        logger.info("Disambiguator.batch: %d candidates scored", len(results))
        return {"scored": len(results), "results": results}

    @staticmethod
    def _name_sim(a: str, b: str) -> float:
        """名称相似度（字符级 Jaccard）"""
        if not a or not b:
            return 0.0
        sa, sb = set(a), set(b)
        return len(sa & sb) / len(sa | sb) if sa | sb else 0.0

    @staticmethod
    def _domain_sim(a: str, b: str) -> float:
        """领域重叠度"""
        if not a or not b:
            return 0.0
        if a == b:
            return 1.0
        # 同一主域（如都是 B1 开头）
        parts_a = a.split("_")
        parts_b = b.split("_")
        if parts_a and parts_b and parts_a[0] == parts_b[0]:
            return 0.5
        return 0.0


# ═══════════════════════════════════════════════
# Classifier — O3 分类建议
# ═══════════════════════════════════════════════

CLASSIFY_SYSTEM_PROMPT = """你是财税知识分类专家。对给定的实体推荐 domain→cluster→block 三级分类。

分类体系：
- domain（域）：B1=增值税, B2=企业所得税, B3=个人所得税, B4=印花税, B5=发票管理, B9=社保, M=经营管理
- cluster（簇）：C01=纳税人分类, C02=进项税额抵扣, C03=销项税额计算, C04=留抵退税, C05=发票管理, C06=税前扣除限额, C07=税收优惠, C08=薪酬个税
- block（块）：root(总览)/definition(定义)/rule(规则)/calc(计算)/threshold(阈值)/step(步骤)/risk(风险)/example(案例)

返回 JSON: {"domain": "B2", "cluster": "B2_C06", "block": "calc", "reason": "..."}
"""


class Classifier:
    """实体分类器 — LLM 推荐 domain→cluster→block"""

    @staticmethod
    def classify(candidate_id: int, db: Session) -> dict:
        """对单个候选推荐分类"""
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            raise ValueError(f"候选 {candidate_id} 不存在")

        prompt = f"""实体名称: {candidate.name}
实体类型: {candidate.entity_type}
定义: {candidate.definition or '无'}
原文: {candidate.source_span or '无'}

请推荐 domain→cluster→block 三级分类。"""

        try:
            result = call_llm(
                system_prompt=CLASSIFY_SYSTEM_PROMPT,
                user_prompt=prompt,
                response_format={
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string"},
                        "cluster": {"type": "string"},
                        "block": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": ["domain", "cluster", "block"],
                },
            )

            if isinstance(result, dict):
                candidate.suggested_domain = result.get("domain", "")
                candidate.suggested_cluster = result.get("cluster", "")
                candidate.suggested_block = result.get("block", "")
                db.flush()

                return {
                    "candidate_id": candidate_id,
                    "domain": candidate.suggested_domain,
                    "cluster": candidate.suggested_cluster,
                    "block": candidate.suggested_block,
                    "reason": result.get("reason", ""),
                }
        except Exception as e:
            logger.warning("Classifier failed for candidate %d: %s", candidate_id, str(e))

        return {"candidate_id": candidate_id, "error": "分类失败"}

    @staticmethod
    def batch_classify(db: Session, status_filter: Optional[str] = None) -> dict:
        """批量分类"""
        query = db.query(Candidate).filter(
            Candidate.status.in_(["candidate", "pending_review"])
        )
        if status_filter:
            query = query.filter(Candidate.status == status_filter)

        candidates = query.all()
        results = []
        for c in candidates:
            r = Classifier.classify(c.id, db)
            results.append(r)

        return {"classified": len(results), "results": results}


# ═══════════════════════════════════════════════
# HierarchyInferrer — O4 层级推断
# ═══════════════════════════════════════════════

HIERARCHY_SYSTEM_PROMPT = """你是财税知识层级分析专家。分析给定实体列表，推断实体之间的 is_a（子类/上层）关系。

is_a 关系示例：
- "增值税" is_a "税种"
- "业务招待费" is_a "费用"
- "一般纳税人" is_a "纳税人身份"

返回 JSON: {"relations": [{"child": "子类名", "parent": "父类名", "confidence": 0.9}]}

规则：
1. 只输出文本中明确或强暗示的层级关系
2. 不要让 tax_type（如增值税）is_a regulation（法规）——它们是不同维度的
3. 子类必须是父类的具体化
"""


class HierarchyInferrer:
    """层级推断器 — 推断 is_a 关系"""

    @staticmethod
    def infer(candidates: list[Candidate], db: Session) -> list[dict]:
        """从候选列表中推断 is_a 关系"""
        if not candidates:
            return []

        # 构建实体列表文本
        entity_list = "\n".join(
            f"- {c.name} ({c.entity_type}): {c.definition or ''}"
            for c in candidates[:20]  # 最多 20 个
        )

        try:
            result = call_llm(
                system_prompt=HIERARCHY_SYSTEM_PROMPT,
                user_prompt=f"分析以下实体，推断 is_a 层级关系：\n\n{entity_list}",
                response_format={
                    "type": "object",
                    "properties": {
                        "relations": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "child": {"type": "string"},
                                    "parent": {"type": "string"},
                                    "confidence": {"type": "number"},
                                },
                                "required": ["child", "parent"],
                            },
                        },
                    },
                    "required": ["relations"],
                },
            )

            if isinstance(result, dict):
                relations = result.get("relations", [])
                # 检测冗余层级
                cleaned = HierarchyInferrer._remove_transitive_redundancy(relations)
                logger.info("HierarchyInferrer: %d relations (removed %d redundant)",
                           len(cleaned), len(relations) - len(cleaned))
                return cleaned

        except Exception as e:
            logger.warning("HierarchyInferrer failed: %s", str(e))

        return []

    @staticmethod
    def _remove_transitive_redundancy(relations: list[dict]) -> list[dict]:
        """移除传递冗余：A is_a B, B is_a C, A is_a C → 移除 A is_a C"""
        # 构建父子图
        children = {}
        for r in relations:
            child = r["child"]
            parent = r["parent"]
            if child not in children:
                children[child] = set()
            children[child].add(parent)

        # 检测传递性冗余
        redundant = set()
        for i, r1 in enumerate(relations):
            for j, r2 in enumerate(relations):
                if i == j:
                    continue
                # 如果 A→B 且 B→C，检查是否有 A→C
                if r1["parent"] == r2["child"]:
                    # r1: A→B, r2: B→C
                    for r3 in relations:
                        if r3["child"] == r1["child"] and r3["parent"] == r2["parent"]:
                            redundant.add(frozenset({r3["child"], r3["parent"]}))

        return [r for r in relations if frozenset({r["child"], r["parent"]}) not in redundant]
