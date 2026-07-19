"""表 15: actions — 结构化动作"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class Action(Base, TimestampMixin):
    __tablename__ = "actions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action_type = Column(String(30), nullable=False, index=True)
    # declaration_adjustment / tax_payment / filing / notification / account_adjustment / compliance_fix

    trigger_rule_id = Column(Integer, ForeignKey("kg_rules.id"), nullable=True)
    preconditions = Column(Text, nullable=True)  # JSON: [{condition, required}]
    steps = Column(Text, nullable=False)  # JSON: [{step_number, description, auto_or_manual}]
    effects = Column(Text, nullable=True)  # JSON: [{entity_type, entity_id, field, change}]
    deadline = Column(String(100), nullable=True)
    authority = Column(String(30), nullable=False)  # auto / accountant_confirm / admin_approve
    evidence_required = Column(Text, nullable=True)  # JSON: [{document_type, description}]
    legal_basis_id = Column(Integer, ForeignKey("kg_nodes.id"), nullable=True)

    source_batch_id = Column(String(36), nullable=True, index=True)
