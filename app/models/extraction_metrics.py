"""表 17: few_shot_examples — Few-Shot 示例库
表 18: extraction_metrics — 提取质量仪表盘
"""

from sqlalchemy import Column, Integer, String, Text, Float, DateTime
from app.db import Base
from app.models.base import TimestampMixin


class FewShotExample(Base, TimestampMixin):
    __tablename__ = "few_shot_examples"

    id = Column(Integer, primary_key=True, autoincrement=True)
    extraction_type = Column(String(20), nullable=False, index=True)  # entity / relation / rule
    domain = Column(String(50), nullable=False, index=True)
    source_span = Column(Text, nullable=False)
    expected_output = Column(Text, nullable=False)  # JSON: 金标提取结果
    quality_score = Column(Float, default=4.0)
    usage_count = Column(Integer, default=0)
    last_used_at = Column(DateTime, nullable=True)


class ExtractionMetric(Base, TimestampMixin):
    __tablename__ = "extraction_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pipeline_id = Column(String(50), nullable=False)
    batch_id = Column(String(36), nullable=False, index=True)
    domain = Column(String(50), nullable=True)
    extraction_type = Column(String(20), nullable=False)  # entity / relation / rule
    total_candidates = Column(Integer, nullable=False)
    auto_passed = Column(Integer, nullable=False)
    sent_to_review = Column(Integer, nullable=False)
    sent_to_arbitration = Column(Integer, nullable=False)
    dead_letter = Column(Integer, nullable=False)
    human_corrected = Column(Integer, nullable=True)
    human_review_minutes = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1 = Column(Float, nullable=True)
    recorded_at = Column(DateTime, nullable=False)

    source_batch_id = Column(String(36), nullable=True, index=True)
