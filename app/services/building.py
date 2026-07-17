"""建设服务 — 节点创建 + 分层判断 + 边创建 + Schema 校验

B1/B1a: TierClassifier — 自动推荐分层 (axiom/theorem/corollary)，含 C1-C7 程序化预检
B2: NodeCreator + EdgeCreator — 写入 kg_nodes/kg_edges
B4: SchemaValidator — 启动校验
"""

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.common.llm_client import call_llm
from app.models.kg_nodes import KgNode
from app.models.kg_edges import KgEdge
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.candidates import Candidate
from app.models.raw_materials import RawMaterial
from app.services.axiom_checker import check_axiom, format_check_report

logger = logging.getLogger(__name__)

VALID_EDGE_TYPES = {
    "derives_from", "sourced_from", "constrains", "depends_on",
    "applies_to", "relates_to", "contradicts", "supersedes",
    "triggers", "affects", "requires", "has_evidence",
}

# SSOT 块类型（可直接标 theorem 可信度的块类型）
_SSOT_BLOCK_TYPES = {"definition", "regulation", "rule", "threshold", "calc"}

# ── 18 类要素类型（公理/定理共用，子分类体系）──
ELEMENT_TYPES = {
    "纳税义务人": "纳税人：负有纳税义务的单位和个人",
    "课税对象": "征税对象：税法规定征税的标的物",
    "计税依据": "计算应纳税额的根据",
    "税率": "应纳税额与计税依据的比例或定额",
    "纳税环节": "税法规定的征税阶段",
    "纳税期限": "纳税计算期 + 税款缴库期",
    "税务登记": "设立/变更/注销/报验登记",
    "账簿凭证发票管理": "账簿设置、凭证保管、发票印制与领用",
    "纳税申报": "申报义务、申报方式、延期申报",
    "税款征收": "征收方式、延期缴纳、税款追征、多缴退税",
    "税务检查": "检查权、检查程序、配合义务",
    "税收保全与强制执行": "保全措施、强制执行措施",
    "税务争议处理": "行政复议、行政诉讼、处罚听证",
    "纳税地点": "税款缴纳的地理位置规则",
    "税收优惠": "免税/减税/抵免/退税/缓缴等优惠形式",
    "加成加倍征收": "加成征收、加倍征收等加重征收形式",
    "违章处理": "偷税/抗税/骗税/虚开发票等违章行为的法律后果",
    "征税主体": "税务机关、海关等征税权力主体",
}

# ── 11 种定理延伸类型（仅 theorem 使用）──
EXTENSION_TYPES = {
    "身份认定": "纳税人身份的认定规则",
    "程序义务": "纳税登记、申报、备案等程序性义务",
    "税率适用": "不同情形下的税率适用规则",
    "免税/减税": "免税、减税、退税的条件和规则",
    "不得扣除": "禁止税前扣除的项目规则",
    "视同/推定": "视同销售、核定征收等推定规则",
    "计算公式": "应纳税额、计税依据等的计算公式",
    "范围细化": "课税对象范围的具体细化",
    "条件判断": "条件判断型规则",
    "时效规则": "时间/期限相关规则",
    "救济程序": "行政复议、诉讼等救济程序",
}

LAYER_PROMPT = """你是财税知识分层专家。判断给定实体应放入公理（axiom）、定理（theorem）还是推论（corollary）层。

## 公理（axiom）——纯定义句式，回答"X是什么"

**来源铁律**：公理的唯一合法来源是法律/行政法规/部门规章原文，一字不改。
企业制度、行业惯例、最佳实践一律不是公理。

**定义标准**：
- 定义句式："X是指Y""X为Y""X包括Y""X，是指Y"
- 不含条件词（可以/应当/不得/允许/限于/必须/不超过/不高于/不低于）
- 不含行政程序词（备案/留存/报送/办理/主管税务机关）
- entity_name 不含并列连接词（和/及/与/、）
- 不含临时性词（执行至/试点/过渡期/暂行）
- 不含非基础条款模式（仅限X行业/负面清单/下列项目/经X批准/另有规定）
- definition 逐字引用法条原文，不可概括或改写

**element_type 必须是以下 18 类之一**：
""" + "、".join(ELEMENT_TYPES.keys()) + """

## 定理（theorem）——引用公理的延伸规则，回答"怎么判/怎么算"

**来源铁律**：定理仅来自公理的精确推导（计算公式+参数+约束），
不是经验归纳、不是行业惯例、不是 LLM 生成。

**定义标准**：
- 从公理精确推导的计算公式或判断条件
- 必须有明确的法律依据，引用具体法条
- extension_type 必须是以下 11 种之一：
  """ + "、".join(EXTENSION_TYPES.keys()) + """
- 自检规则：
  ① 定义句式"X是指Y"→ 不能标计算公式，应为身份认定或范围细化
  ② 无数学符号或比例数字 → 不能标计算公式
  ③ 内容核心是免征/减征/退税 → 应标免税/减税，不是条件判断
  ④ 内容核心是"应当办理/应当在X日内办理" → 应标程序义务
  ⑤ 定理必须至少引用一条公理

## 推论（corollary）——场景化应用解释

**来源铁律**：企业制度、采购政策、审批规则、费用标准、内部流程属于推论。
推论在企业域内有约束力，但层级低于公理/定理。
冲突时以上位公理/定理为准。

**定义标准**：
- 场景化应用解释、案例说明、风险提示
- 不入 KG 节点（推论不建立 kg_nodes 记录）
- 存入 knowledge_blocks 表

## 输出格式

返回 JSON: {"layer": "axiom|theorem|corollary", "reason": "<简要理由>", "confidence": 0.9}

**关键规则**：
- 来源决定层级。同样的计算公式，写在法律条文里是定理，写在企业 Excel 里是推论
- 不确定时倾向降级：axiom 不确定 → 标 theorem；theorem 不确定 → 标 corollary
- 宁可降级误判（丢一个 axiom 候选），不可升级误判（把一个企业制度标成法律公理）
"""


class TierClassifier:
    """分层判断器 — C1-C7 程序化预检 + LLM 分层判断"""

    @staticmethod
    def judge(candidate_id: int, db: Session) -> dict:
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            raise ValueError(f"候选 {candidate_id} 不存在")

        name = candidate.name or ""
        definition = candidate.definition or ""
        source_span = candidate.source_span or ""
        content = definition or source_span

        # ── C1-C7 程序化预检 ──
        is_axiom_candidate, checks = check_axiom(
            name=name,
            content=content,
            legal_ref=candidate.legal_ref if hasattr(candidate, 'legal_ref') else "",
        )

        if not is_axiom_candidate:
            # 程序化检查不通过 → 自动降级，不调 LLM
            check_report = format_check_report(checks)
            logger.info(
                "TierClassifier: %s (%s) C1-C7 未通过 → 自动降级为 theorem。%s",
                name, candidate.entity_type, check_report,
            )
            return {
                "layer": "theorem",
                "reason": f"C1-C7 公理检查未通过: {check_report}",
                "confidence": 0.95,
                "checks": checks,
            }

        # ── LLM 分层判断 ──
        try:
            result = call_llm(
                system_prompt=LAYER_PROMPT,
                user_prompt=f"""实体: {name}
类型: {candidate.entity_type}
定义: {definition}
原文: {source_span}

C1-C7 公理程序化检查：全部通过 ✓

请判断这个实体应该放入 axiom、theorem 还是 corollary 层。""",
                response_format={
                    "type": "object",
                    "properties": {
                        "layer": {"type": "string", "enum": ["axiom", "theorem", "corollary"]},
                        "reason": {"type": "string"},
                        "confidence": {"type": "number"},
                    },
                    "required": ["layer", "reason"],
                },
            )
            if isinstance(result, dict):
                result["checks"] = checks
                return result
            return {"layer": "corollary", "reason": "LLM 返回格式异常，默认降级", "confidence": 0.3, "checks": checks}
        except Exception as e:
            logger.warning("TierClassifier LLM failed for %d: %s", candidate_id, str(e))
            return {"layer": "corollary", "reason": f"LLM 分类失败: {str(e)}", "confidence": 0.3, "checks": checks}

    @staticmethod
    def derive_credibility(kg_node_ids: list[int], block_type: str = "", db: Optional[Session] = None) -> str:
        """推导知识块的 credibility 层级。

        铁律（来自 V3.0 §4.4 四行三列铁律）：
        - axiom 标签唯一合法位置是 kg_nodes.node_type
        - knowledge_blocks.credibility 可选值只有 theorem 和 corollary
        - 即使绑定 axiom 节点，块也标 theorem，不标 axiom

        Args:
            kg_node_ids: 知识块绑定的 KG 节点 ID 列表
            block_type: 块类型（definition/rule/calc/threshold/step/risk/example/root）
            db: 数据库会话（用于查询节点类型）

        Returns:
            "theorem" 或 "corollary"
        """
        if not kg_node_ids or db is None:
            return "corollary"

        try:
            from app.models.kg_nodes import KgNode
            nodes = db.query(KgNode).filter(KgNode.id.in_(kg_node_ids)).all()
            node_types = {n.node_type for n in nodes}

            if "theorem" in node_types and block_type in _SSOT_BLOCK_TYPES:
                return "theorem"
            if "axiom" in node_types and block_type in _SSOT_BLOCK_TYPES:
                return "theorem"  # 即使绑定 axiom，块也标 theorem
            return "corollary"
        except Exception as e:
            logger.warning("derive_credibility failed: %s", str(e))
            return "corollary"


class NodeCreator:
    """节点创建器 — 候选 → kg_nodes / knowledge_blocks"""

    @staticmethod
    def create_node(
        candidate_id: int,
        db: Session,
        legal_ref: Optional[str] = None,
        evidence_id: Optional[int] = None,
    ) -> dict:
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            raise ValueError(f"候选 {candidate_id} 不存在")

        # 自动分层
        tier = TierClassifier.judge(candidate_id, db)
        layer = tier.get("layer", "corollary")

        now = datetime.utcnow()
        batch_id = candidate.extraction_batch_id or "manual"

        if layer in ("axiom", "theorem"):
            # 创建 KG 节点
            node = KgNode(
                label=candidate.name,
                node_type=layer,
                definition=candidate.definition or "",
                domain_id=candidate.suggested_domain or "uncategorized",
                cluster_id=candidate.suggested_cluster,
                block_id=candidate.suggested_block,
                legal_ref=legal_ref,
                expression=None,
                evidence_id=evidence_id or candidate.source_chunk_id,
                source_batch_id=batch_id,
                created_at=now,
                updated_at=now,
            )
            db.add(node)
            db.flush()

            candidate.status = "approved"
            return {"node_id": node.id, "layer": layer, "type": "kg_node"}

        else:
            # 创建知识块（corollary / 推论）
            block = KnowledgeBlock(
                title=candidate.name,
                block_type="corollary",
                content=candidate.definition or "",
                domain_id=candidate.suggested_domain or "uncategorized",
                cluster_id=candidate.suggested_cluster,
                quality_score=candidate.confidence or 0.0,
                evidence_id=evidence_id or candidate.source_chunk_id,
                source_batch_id=batch_id,
                created_at=now,
                updated_at=now,
            )
            db.add(block)
            db.flush()

            candidate.status = "approved"
            return {"node_id": block.id, "layer": layer, "type": "knowledge_block"}

    @staticmethod
    def batch_create(candidate_ids: list[int], db: Session) -> list[dict]:
        results = []
        for cid in candidate_ids:
            try:
                r = NodeCreator.create_node(cid, db)
                r["candidate_id"] = cid
                results.append(r)
            except ValueError as e:
                results.append({"candidate_id": cid, "error": str(e)})
        db.flush()
        return results


class EdgeCreator:
    """边创建器 — 创建 KG 关系边"""

    @staticmethod
    def create_edge(
        source_id: int,
        target_id: int,
        edge_type: str,
        db: Session,
        evidence_id: Optional[int] = None,
        confidence: float = 1.0,
    ) -> dict:
        """创建单条边"""
        # 校验边类型
        if edge_type not in VALID_EDGE_TYPES:
            raise ValueError(f"无效的边类型: {edge_type}，必须是 {VALID_EDGE_TYPES}")

        # 校验两端节点存在
        source = db.query(KgNode).filter(KgNode.id == source_id).first()
        target = db.query(KgNode).filter(KgNode.id == target_id).first()

        if not source:
            raise ValueError(f"源节点 {source_id} 不存在")
        if not target:
            raise ValueError(f"目标节点 {target_id} 不存在")

        now = datetime.utcnow()
        edge = KgEdge(
            source_id=source_id,
            target_id=target_id,
            edge_type=edge_type,
            confidence=confidence,
            evidence_id=evidence_id,
            source_batch_id="manual",
            created_at=now,
            updated_at=now,
        )
        db.add(edge)
        db.flush()

        return {"edge_id": edge.id, "source_id": source_id, "target_id": target_id, "edge_type": edge_type}

    @staticmethod
    def create_derives_from(theorem_id: int, axiom_id: int, db: Session) -> dict:
        """快捷创建 theorem → axiom derives_from 边"""
        return EdgeCreator.create_edge(theorem_id, axiom_id, "derives_from", db, confidence=1.0)


# ── 块类型 × 节点类型相容矩阵（V3.0 §4.8.6 V3）──
# example 块不可挂 axiom 节点，definition 块不可挂 corollary 等
_BLOCK_NODE_COMPAT = {
    "root":       {"axiom", "theorem"},
    "definition": {"axiom", "theorem"},
    "rule":       {"axiom", "theorem"},
    "calc":       {"theorem"},
    "threshold":  {"theorem"},
    "step":       {"theorem", "corollary"},
    "risk":       {"theorem", "corollary"},
    "example":    {"theorem", "corollary"},
    "corollary":  {"corollary"},
}


class SchemaValidator:
    """Schema 校验器 — 启动校验 + 手动校验

    规则来源：V3.0 §4.0 R1-R13 + §4.8.6 V1-V4 + V10 C1-C7
    """

    @staticmethod
    def validate(db: Session) -> dict:
        """校验 KG 中所有节点 + 知识块"""
        errors = []

        # ── V1 引用完整性 ──
        # 1. axiom 必须有 legal_ref
        axioms_without_legal = db.query(KgNode).filter(
            KgNode.node_type == "axiom",
            (KgNode.legal_ref == None) | (KgNode.legal_ref == ""),
        ).all()
        for a in axioms_without_legal:
            errors.append({
                "type": "axiom_missing_legal_ref",
                "node_id": a.id,
                "label": a.label,
                "message": "axiom 节点必须有 legal_ref（R2：公理仅来自法律）",
            })

        # 2. theorem 必须有至少一条 derives_from 边指向 axiom
        theorems = db.query(KgNode).filter(KgNode.node_type == "theorem").all()
        for t in theorems:
            edges = db.query(KgEdge).filter(
                KgEdge.source_id == t.id,
                KgEdge.edge_type == "derives_from",
            ).first()
            if not edges:
                errors.append({
                    "type": "theorem_missing_derives_from",
                    "node_id": t.id,
                    "label": t.label,
                    "message": "theorem 节点必须有至少一条 derives_from 边指向 axiom（R3：定理仅来自推导）",
                })

        # ── C1-C7 公理程序化复查 ──
        axioms = db.query(KgNode).filter(KgNode.node_type == "axiom").all()
        for a in axioms:
            is_ok, checks = check_axiom(
                name=a.label or "",
                content=a.definition or "",
                legal_ref=a.legal_ref or "",
            )
            if not is_ok:
                report = format_check_report(checks)
                errors.append({
                    "type": "axiom_failed_c1_c7",
                    "node_id": a.id,
                    "label": a.label,
                    "message": f"C1-C7 公理检查未通过: {report}",
                    "checks": checks,
                })

        # ── 孤儿节点检测 ──
        all_nodes_with_edges = set()
        for edge in db.query(KgEdge).all():
            all_nodes_with_edges.add(edge.source_id)
            all_nodes_with_edges.add(edge.target_id)

        orphan_nodes = db.query(KgNode).filter(
            KgNode.id.notin_(all_nodes_with_edges) if all_nodes_with_edges else True
        ).all()
        for node in orphan_nodes:
            # axiom 节点允许暂时无入边（等 theorem 创建后再连）
            if node.node_type != "axiom":
                errors.append({
                    "type": "orphan_node",
                    "node_id": node.id,
                    "label": node.label,
                    "message": "非 axiom 节点没有任何边关联",
                })

        # ── domain_id + label 必填 ──
        invalid_nodes = db.query(KgNode).filter(
            (KgNode.domain_id == None) | (KgNode.domain_id == "")
            | (KgNode.label == None) | (KgNode.label == "")
        ).all()
        for node in invalid_nodes:
            errors.append({
                "type": "invalid_node",
                "node_id": node.id,
                "message": "domain_id 或 label 缺失",
            })

        # ── V3 类型相容性（block_type × node_type）──
        if hasattr(KnowledgeBlock, 'credibility'):
            blocks = db.query(KnowledgeBlock).all()
            for b in blocks:
                bt = getattr(b, 'block_type', 'corollary') or 'corollary'
                cred = getattr(b, 'credibility', '') or ''
                # axiom credibility 泄漏检查
                if cred == "axiom":
                    errors.append({
                        "type": "credibility_leak",
                        "block_id": b.id,
                        "title": b.title,
                        "message": "knowledge_blocks 的 credibility 不得为 axiom（四行三列铁律）",
                    })
                # block_type × credibility 相容性
                allowed = _BLOCK_NODE_COMPAT.get(bt, set())
                if cred == "theorem" and "theorem" not in allowed:
                    errors.append({
                        "type": "type_incompat",
                        "block_id": b.id,
                        "title": b.title,
                        "message": f"block_type={bt} 与 credibility=theorem 不相容",
                    })

        # ── credibility 非空检查 ──
        if hasattr(KnowledgeBlock, 'credibility'):
            empty_cred = db.query(KnowledgeBlock).filter(
                (KnowledgeBlock.credibility == None) | (KnowledgeBlock.credibility == "")
            ).all()
            for b in empty_cred:
                errors.append({
                    "type": "empty_credibility",
                    "block_id": b.id,
                    "title": b.title,
                    "message": "credibility_level 为空，应至少为 corollary（R10 红线）",
                })

        logger.info("SchemaValidator: %d errors found", len(errors))
        return {"valid": len(errors) == 0, "errors": errors, "error_count": len(errors)}
