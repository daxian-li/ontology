"""表 5: kg_nodes — 知识图谱节点（axiom / theorem / entity_type / regulation）

设计决策（2026-07-16）：
TBox 定义 10 种实体类型：Axiom / Theorem / Regulation / TaxType / Enterprise /
Tenant / User / Scenario / Rule / Parameter / Action / Risk

其中 Enterprise / Tenant / User / Rule / Parameter 有专用表（独立字段需求），
Regulation / TaxType / Scenario / Risk 通过 KgNode.node_type 统一存储。

理由：
1. MVP 阶段这 4 种实体无特殊字段，通用 (label, definition, domain_id) 足够
2. KgNode + FTS5 全文索引覆盖全部查询场景
3. 避免过早拆分导致的 JOIN 复杂度和表爆炸
4. 当某实体需要 ≥3 个专属字段时，再拆分为独立表（向后兼容：node_type 作为路由键）
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.db import Base
from app.models.base import TimestampMixin


class KgNode(Base, TimestampMixin):
    __tablename__ = "kg_nodes"
    __table_args__ = (
        CheckConstraint(
            "node_type IN ('axiom', 'theorem', 'entity_type', 'regulation', 'tax_type', 'scenario', 'risk')",
            name="ck_kg_nodes_node_type",
        ),
        CheckConstraint(
            "authority_level IS NULL OR authority_level IN ('L1', 'L2', 'L3', 'L4')",
            name="ck_kg_nodes_authority_level",
        ),
        CheckConstraint(
            "decay_status IN ('active', 'watch', 'superseded')",
            name="ck_kg_nodes_decay_status",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    label = Column(String(200), nullable=False, index=True)
    node_type = Column(String(20), nullable=False, index=True)  # axiom / theorem
    definition = Column(Text, nullable=False)
    domain_id = Column(String(50), nullable=False, index=True)  # 所属域
    cluster_id = Column(String(50), nullable=True)  # 所属簇
    block_id = Column(String(50), nullable=True)  # 所属块

    # axiom 专属
    legal_ref = Column(String(500), nullable=True)  # 法规文号+条款，axiom 必填
    authority_level = Column(String(5), nullable=True)  # L1/L2/L3/L4

    # theorem 专属
    expression = Column(Text, nullable=True)  # 计算公式/规则表达式

    # ── 子分类体系（18 类要素 + 11 种延伸类型）──
    # element_type: 财税法规条款主题分类（18 类），公理/定理共用
    element_type = Column(String(50), nullable=True)
    # extension_type: 定理延伸类型（11 种），仅 theorem 使用
    extension_type = Column(String(50), nullable=True)

    # 证据追溯 (REQ-S4)
    evidence_id = Column(Integer, ForeignKey("raw_materials.id"), nullable=True)

    # 溯源
    source_batch_id = Column(String(36), nullable=True, index=True)

    # 废止标记
    decay_status = Column(String(20), default="active")  # active / watch / superseded
    superseded_by = Column(Integer, nullable=True)  # 被哪个节点取代

    # 关系
    edges_out = relationship("KgEdge", foreign_keys="KgEdge.source_id", back_populates="source_node")
    edges_in = relationship("KgEdge", foreign_keys="KgEdge.target_id", back_populates="target_node")
