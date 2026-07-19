"""表 8: derived_params — 定理/推论参数"""

from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class DerivedParam(Base, TimestampMixin):
    __tablename__ = "derived_params"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    value = Column(Float, nullable=True)
    unit = Column(String(50), nullable=True)  # 元/%/月/人
    expression = Column(String(500), nullable=True)  # 计算表达式
    description = Column(String(500), nullable=True)
    effective_period = Column(String(100), nullable=True)  # 生效期限，如 "2024-01-01/2027-12-31"

    # 关联
    block_id = Column(Integer, ForeignKey("knowledge_blocks.id"), nullable=True, index=True)
    rule_id = Column(Integer, ForeignKey("kg_rules.id"), nullable=True)

    source_batch_id = Column(String(36), nullable=True, index=True)
