"""模型基类和共享 Mixin"""

from datetime import datetime
from sqlalchemy import Column, Integer, DateTime
from app.db import Base


class TimestampMixin:
    """自动时间戳 Mixin"""
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
