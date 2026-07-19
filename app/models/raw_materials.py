"""表 1: raw_materials — 源文档块
表 2: structured_data — 结构化导入
"""

from sqlalchemy import Column, Integer, String, Text, DateTime
from app.db import Base
from app.models.base import TimestampMixin


class RawMaterial(Base, TimestampMixin):
    __tablename__ = "raw_materials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_filename = Column(String(300), nullable=False)
    source_format = Column(String(10), nullable=False)  # pdf / docx / md / xlsx / html
    chunk_index = Column(Integer, nullable=False)  # 文档内顺序
    text = Column(Text, nullable=False)  # 解析后文本（FTS5 索引目标）
    metadata_json = Column(Text, nullable=True)  # JSON: 段落结构/表格/页码
    status = Column(String(20), default="active")  # active / decayed
    decay_status = Column(String(20), default="active")  # active / watch
    ingested_at = Column(DateTime, nullable=False)
    source_batch_id = Column(String(36), nullable=True, index=True)


class StructuredImport(Base, TimestampMixin):
    __tablename__ = "structured_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_filename = Column(String(300), nullable=False)
    source_format = Column(String(5), nullable=False)  # csv / xlsx
    row_index = Column(Integer, nullable=False)
    mapped_fields = Column(Text, nullable=True)  # JSON: 列名映射
    name = Column(String(200), nullable=False)
    entity_type = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), default="imported")  # imported / validated / rejected
    error_reason = Column(Text, nullable=True)
    source_batch_id = Column(String(36), nullable=True, index=True)
