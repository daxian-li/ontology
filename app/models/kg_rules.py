"""表 9: kg_rules — IF-THEN 确定性规则
表 10: kg_rule_conflicts — 规则冲突记录
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, CheckConstraint
from app.db import Base
from app.models.base import TimestampMixin


class KgRule(Base, TimestampMixin):
    __tablename__ = "kg_rules"
    __table_args__ = (
        CheckConstraint(
            "rule_type IN ('limit', 'condition', 'calculation', 'time_limit')",
            name="ck_kg_rules_rule_type",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    if_condition = Column(Text, nullable=False)  # JSON: 触发条件描述
    then_conclusion = Column(Text, nullable=False)  # JSON: 结论描述
    rule_type = Column(String(20), nullable=False, index=True)  # limit / condition / calculation / time_limit
    domain_id = Column(String(50), nullable=False, index=True)
    source_axiom_id = Column(Integer, ForeignKey("kg_nodes.id"), nullable=True)  # 派生公理
    priority = Column(Integer, default=0)  # 冲突仲裁优先级

    source_batch_id = Column(String(36), nullable=True, index=True)


class KgRuleConflict(Base, TimestampMixin):
    __tablename__ = "kg_rule_conflicts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id_a = Column(Integer, ForeignKey("kg_rules.id"), nullable=False)
    rule_id_b = Column(Integer, ForeignKey("kg_rules.id"), nullable=False)
    conflict_type = Column(String(30), nullable=False)  # if_overlap_then_contradict / same_axiom_contradict / cross_axiom_contradict
    description = Column(Text, nullable=True)
    resolution = Column(String(20), default="pending")  # pending / resolved_a / resolved_b / merged / documented
    detected_at = Column(DateTime, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
