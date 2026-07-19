"""表 6: kg_edges — 知识图谱边"""

from sqlalchemy import Column, Integer, String, Float, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.db import Base
from app.models.base import TimestampMixin


class KgEdge(Base, TimestampMixin):
    __tablename__ = "kg_edges"
    __table_args__ = (
        CheckConstraint(
            "edge_type IN ('derives_from', 'sourced_from', 'constrains', 'depends_on', "
            "'applies_to', 'is_a', 'relates_to', 'contradicts', 'supersedes', "
            "'triggers', 'affects', 'requires', 'has_evidence')",
            name="ck_kg_edges_edge_type",
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="ck_kg_edges_confidence",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey("kg_nodes.id"), nullable=False, index=True)
    target_id = Column(Integer, ForeignKey("kg_nodes.id"), nullable=False, index=True)
    edge_type = Column(String(30), nullable=False, index=True)  # 8 核心 + 4 应用层
    label = Column(String(200), nullable=True)
    confidence = Column(Float, default=1.0)  # 0-1

    # 证据追溯 (REQ-S4)
    evidence_id = Column(Integer, ForeignKey("raw_materials.id"), nullable=True)
    source_batch_id = Column(String(36), nullable=True, index=True)

    # 关系
    source_node = relationship("KgNode", foreign_keys=[source_id], back_populates="edges_out")
    target_node = relationship("KgNode", foreign_keys=[target_id], back_populates="edges_in")
