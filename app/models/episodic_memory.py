"""表 16: episodic_memory — 反馈纠正记忆"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class EpisodicMemory(Base, TimestampMixin):
    __tablename__ = "episodic_memory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_question = Column(Text, nullable=False)
    original_answer = Column(Text, nullable=True)  # JSON
    correction = Column(Text, nullable=True)
    scenario = Column(String(100), nullable=True)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=True)
