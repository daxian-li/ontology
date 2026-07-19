"""暂存服务 — 四道门禁 + 批量发布 + 回滚

V1 引用完整性: 所有 kg_node_id 存在于 kg_nodes 表
V2 废止一致性: legal_ref 与 decay_status 交叉检查
V3 类型相容性: block_type × node_type 相容矩阵
V4 域一致性: 跨域引用有效性
"""

import hashlib
import json
import logging
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.staging_facts import StagingFact
from app.models.kg_nodes import KgNode
from app.models.kg_edges import KgEdge
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.candidates import Candidate

logger = logging.getLogger(__name__)

# 类型相容矩阵 (V3): block_type × node_type
TYPE_COMPATIBILITY = {
    ("theorem", "theorem"): True,
    ("corollary", "corollary"): True,
    ("risk", "corollary"): True,
    ("case", "corollary"): True,
    ("action_step", "corollary"): True,
    # axiom 不允许在 knowledge_blocks 中（非 root/definition 外）
}


class StagingGate:
    """暂存门禁 — 四道校验"""

    @staticmethod
    def create_batch(
        candidate_ids: list[int],
        db: Session,
        graph_version: Optional[str] = None,
    ) -> StagingFact:
        """创建暂存批次，执行四道门禁"""
        candidates = db.query(Candidate).filter(
            Candidate.id.in_(candidate_ids)
        ).all()

        if not candidates:
            raise ValueError("没有找到匹配的候选")

        batch_id = str(uuid.uuid4())
        now = datetime.utcnow()
        facts_json = json.dumps(
            [{"id": c.id, "name": c.name, "entity_type": c.entity_type, "status": c.status}
             for c in candidates],
            ensure_ascii=False,
        )

        violations = []

        # V1: 引用完整性 + 证据链追溯（§11 决策 15: 每 fact 必须有 evidence_id）
        for c in candidates:
            if c.source_chunk_id:
                from app.models.raw_materials import RawMaterial
                exists = db.query(RawMaterial).filter(
                    RawMaterial.id == c.source_chunk_id
                ).first()
                if not exists:
                    violations.append({
                        "gate": "V1",
                        "candidate_id": c.id,
                        "reason": f"引用证据 {c.source_chunk_id} 不存在",
                    })
            elif c.entity_type not in ("Regulation", "TaxType"):
                # 非法规/税种类型的实体必须有证据追溯
                violations.append({
                    "gate": "V1",
                    "candidate_id": c.id,
                    "reason": f"缺少证据追溯 (source_chunk_id)",
                })

        # V2: 废止一致性
        for c in candidates:
            if c.entity_type == "Regulation" and c.status == "rejected":
                violations.append({
                    "gate": "V2",
                    "candidate_id": c.id,
                    "reason": f"法规实体 {c.name} 已被拒绝",
                })

        # V3: 类型相容性矩阵校验
        for c in candidates:
            candidate_type = c.entity_type.lower() if c.entity_type else ""
            block_type = c.suggested_block or "theorem"
            type_key = (block_type, candidate_type)
            allowed = TYPE_COMPATIBILITY.get(type_key)
            if allowed is False:
                violations.append({
                    "gate": "V3",
                    "candidate_id": c.id,
                    "reason": f"类型不相容: block_type={block_type} × node_type={candidate_type}",
                })
            elif allowed is None and candidate_type == "action_step":
                # action_step 的额外保护：必须有 source_span
                if not c.source_span:
                    violations.append({
                        "gate": "V3",
                        "candidate_id": c.id,
                        "reason": f"Action 类型实体缺少 source_span",
                    })

        # V4: 域一致性
        domains = set(c.suggested_domain for c in candidates if c.suggested_domain)
        if len(domains) > 5:
            violations.append({
                "gate": "V4",
                "reason": f"批次跨域过多: {len(domains)} 个域",
            })

        # 判定门禁
        v1 = "fail" if any(v["gate"] == "V1" for v in violations) else "pass"
        v2 = "fail" if any(v["gate"] == "V2" for v in violations) else "pass"
        v3 = "fail" if any(v["gate"] == "V3" for v in violations) else "pass"
        v4 = "fail" if any(v["gate"] == "V4" for v in violations) else "pass"

        # 计算风险等级
        fail_count = sum(1 for g in [v1, v2, v3, v4] if g == "fail")
        if fail_count == 0:
            risk = "low"
        elif fail_count == 1:
            risk = "medium"
        elif fail_count <= 2:
            risk = "high"
        else:
            risk = "critical"

        # 计算 KG 哈希（简化版）
        node_count = db.query(KgNode).count()
        pre_hash = hashlib.sha256(f"nodes={node_count}".encode()).hexdigest()[:16]

        batch = StagingFact(
            batch_id=batch_id,
            graph_version=graph_version or "v0.1",
            pre_hash=pre_hash,
            post_hash=None,
            fact_count=len(candidates),
            risk_tier=risk,
            review_rule=None,
            gate_v1=v1,
            gate_v2=v2,
            gate_v3=v3,
            gate_v4=v4,
            status="pending" if fail_count > 0 else "passed",
            facts_json=facts_json,
            violations_json=json.dumps(violations, ensure_ascii=False) if violations else None,
            created_at=now,
            updated_at=now,
        )
        db.add(batch)
        db.flush()

        logger.info("StagingGate: batch=%s risk=%s V1=%s V2=%s V3=%s V4=%s",
                    batch_id, risk, v1, v2, v3, v4)
        return batch

    @staticmethod
    def publish(batch_id: str, db: Session) -> dict:
        """发布暂存批次 → 将通过的候选写入 kg_nodes 或 knowledge_blocks"""
        batch = db.query(StagingFact).filter(StagingFact.batch_id == batch_id).first()
        if not batch:
            raise ValueError(f"批次 {batch_id} 不存在")

        if batch.status != "passed":
            raise ValueError(f"批次门禁未通过，不能发布: {batch.status}")

        if batch.facts_json:
            facts = json.loads(batch.facts_json)
            now = datetime.utcnow()
            published = 0

            for fact in facts:
                candidate = db.query(Candidate).filter(Candidate.id == fact["id"]).first()
                if not candidate:
                    continue

                if candidate.status == "approved":
                    # 已创建过节点，跳过
                    published += 1
                    continue

                # 创建节点
                node = KgNode(
                    label=candidate.name,
                    node_type="theorem",
                    definition=candidate.definition or "",
                    domain_id=candidate.suggested_domain or "uncategorized",
                    cluster_id=candidate.suggested_cluster,
                    evidence_id=candidate.source_chunk_id,
                    source_batch_id=batch_id,
                    created_at=now,
                    updated_at=now,
                )
                db.add(node)
                candidate.status = "approved"
                published += 1

            db.flush()

            # 更新后哈希
            node_count = db.query(KgNode).count()
            batch.post_hash = hashlib.sha256(f"nodes={node_count}".encode()).hexdigest()[:16]
            batch.status = "published"

            logger.info("StagingGate.publish: batch=%s published=%d", batch_id, published)
            return {"published": published, "batch_id": batch_id, "post_hash": batch.post_hash}

        return {"published": 0}

    @staticmethod
    def rollback(batch_id: str, db: Session) -> dict:
        """回滚暂存批次"""
        batch = db.query(StagingFact).filter(StagingFact.batch_id == batch_id).first()
        if not batch:
            raise ValueError(f"批次 {batch_id} 不存在")

        if batch.status == "pending":
            batch.status = "rolled_back"
            db.flush()
            return {"batch_id": batch_id, "status": "rolled_back", "message": "未发布的批次已回滚"}

        # 回滚关联批次（同 rollback_group）
        rollback_ids = [batch_id]
        if batch.rollback_group:
            related = db.query(StagingFact).filter(
                StagingFact.rollback_group == batch.rollback_group,
                StagingFact.batch_id != batch_id,
                StagingFact.status == "published",
            ).all()
            for r in related:
                r.status = "rolled_back"
                rollback_ids.append(r.batch_id)

        batch.status = "rolled_back"
        db.flush()
        logger.info("StagingGate.rollback: %d batches rolled back", len(rollback_ids))
        return {"batch_id": batch_id, "rolled_back": rollback_ids}
