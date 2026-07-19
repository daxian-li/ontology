"""表 3: candidates — 候选统一状态机

候选状态枚举和流转规则见整体方案 §4.8.1。
"""

from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey
from app.db import Base
from app.models.base import TimestampMixin


class Candidate(Base, TimestampMixin):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # 基础信息
    name = Column(String(200), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False, index=True)  # 10 种实体类型之一
    definition = Column(Text, nullable=True)

    # 分类建议 (REQ-O3)
    suggested_domain = Column(String(50), nullable=True)
    suggested_cluster = Column(String(50), nullable=True)
    suggested_block = Column(String(50), nullable=True)

    # 状态机
    status = Column(String(20), nullable=False, default="candidate", index=True)
    # candidate → pending_review → approved / rejected / merged
    #          → duplicate_candidate / similar_candidate
    #          → pending_arbitration (双模型分歧)
    #          → dead_letter (解析失败)

    # LLM 提取置信度
    confidence = Column(Float, default=0.0)
    extraction_batch_id = Column(String(36), nullable=True, index=True)
    model_provider = Column(String(20), nullable=True)  # kimi / deepseek
    dual_status = Column(String(20), nullable=True)  # match / conflict / partial

    # 来源追溯
    source = Column(String(30), nullable=True)  # llm_extract / structured_import / manual
    source_chunk_id = Column(Integer, ForeignKey("raw_materials.id"), nullable=True)
    source_span = Column(Text, nullable=True)  # 原文精确引用段落

    # 去重标记
    duplicate_of = Column(Integer, nullable=True)  # 指向主候选的 id
    similarity_score = Column(Float, nullable=True)  # 消歧评分 (REQ-O2a)
    dedup_action = Column(String(20), nullable=True)  # auto_merge / human_review / keep_separate

    # 合并源 (合并后指向被合并的候选)
    merged_from = Column(Text, nullable=True)  # JSON: [candidate_id, ...]
    merge_reason = Column(String(50), nullable=True)
