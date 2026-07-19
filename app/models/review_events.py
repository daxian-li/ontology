"""表 4: review_events — 审核审计追踪"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.db import Base


class ReviewEvent(Base):
    __tablename__ = "review_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    action = Column(String(20), nullable=False)  # approve / modify / reject / merge / skip / arbitrate
    original_json = Column(Text, nullable=True)  # 审核前 JSON
    modified_json = Column(Text, nullable=True)  # 审核后 JSON（修改时）
    review_comment = Column(Text, nullable=True)
    reviewer_id = Column(Integer, nullable=True)  # 审核人（MVP 单用户）
    timestamp = Column(DateTime, nullable=False)
    source_batch_id = Column(String(36), nullable=True, index=True)
