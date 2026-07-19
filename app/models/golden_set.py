"""表 19: golden_set_questions — Golden Set 回归问题集 (R13)
表 20: golden_set_results — Golden Set 回归结果 (R13)
"""

from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class GoldenSetQuestion(Base, TimestampMixin):
    __tablename__ = "golden_set_questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(Text, nullable=False)
    expected_conclusion = Column(String(20), nullable=False)  # 绿/黄/红
    expected_domain = Column(String(50), nullable=False)
    expected_key_axioms = Column(Text, nullable=False)  # JSON: [axiom_id, ...]
    expected_key_theorems = Column(Text, nullable=True)  # JSON: [theorem_id, ...]
    acceptable_answers = Column(Text, nullable=True)  # JSON: 可接受变体
    severity = Column(String(10), nullable=False, default="normal")  # normal / critical

    last_score = Column(Float, nullable=True)
    last_tested_at = Column(DateTime, nullable=True)


class GoldenSetResult(Base, TimestampMixin):
    __tablename__ = "golden_set_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("golden_set_questions.id"), nullable=False, index=True)
    graph_version = Column(String(64), nullable=False)
    actual_conclusion = Column(String(20), nullable=True)
    actual_evidence_chain = Column(Text, nullable=True)  # JSON

    conclusion_match = Column(Boolean, nullable=False)
    axiom_coverage = Column(Float, nullable=False)
    overall_score = Column(Float, nullable=False)
    passed = Column(Boolean, nullable=False)
