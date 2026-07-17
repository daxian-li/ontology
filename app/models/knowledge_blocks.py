"""表 7: knowledge_blocks — 知识块（定理 SSOT + 推论/风险/案例/步骤）"""

from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, CheckConstraint
from app.db import Base
from app.models.base import TimestampMixin


class KnowledgeBlock(Base, TimestampMixin):
    __tablename__ = "knowledge_blocks"
    __table_args__ = (
        CheckConstraint(
            "credibility IN ('theorem', 'corollary') OR credibility IS NULL",
            name="ck_kb_credibility",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(300), nullable=False)
    block_type = Column(String(20), nullable=False, index=True)  # theorem / corollary / risk / case / action_step
    content = Column(Text, nullable=False)  # 全文（FTS5 索引目标）
    domain_id = Column(String(50), nullable=False, index=True)
    cluster_id = Column(String(50), nullable=True)
    quality_score = Column(Float, default=0.0)  # 质量评分，👍/👎 反馈驱动

    # 可信度层级（四行三列铁律）
    # theorem = SSOT（来自 KG 节点）/ corollary = 推论（不入 KG）
    # 注意：axiom 标签禁止出现在 knowledge_blocks（axiom 只在 kg_nodes）
    credibility = Column(String(20), nullable=False, default="corollary", index=True)

    # 关联 KG 节点
    node_id = Column(Integer, ForeignKey("kg_nodes.id"), nullable=True, index=True)

    # 证据追溯
    evidence_id = Column(Integer, ForeignKey("raw_materials.id"), nullable=True)
    source_batch_id = Column(String(36), nullable=True, index=True)
