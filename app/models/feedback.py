"""用户反馈模型 — 👍/👎 反馈驱动知识块质量评分"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class Feedback(Base, TimestampMixin):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    thread_id = Column(String(36), nullable=False, index=True)
    rating = Column(String(1), nullable=False)  # '+' = 👍 / '-' = 👎

    target_type = Column(String(20), nullable=True)  # answer / block / action / rule
    target_id = Column(Integer, nullable=True)  # 关联目标 ID

    correction = Column(Text, nullable=True)  # 👎 时的纠正内容
    comment = Column(Text, nullable=True)
