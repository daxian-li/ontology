"""表 11: staging_facts — 暂存门禁"""

from sqlalchemy import Column, Integer, String, Text, Float, DateTime
from app.db import Base
from app.models.base import TimestampMixin


class StagingFact(Base, TimestampMixin):
    __tablename__ = "staging_facts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), nullable=False, index=True)  # UUID
    graph_version = Column(String(20), nullable=True)  # 图谱版本号
    pre_hash = Column(String(64), nullable=True)  # 发布前 KG 哈希
    post_hash = Column(String(64), nullable=True)  # 发布后 KG 哈希
    fact_count = Column(Integer, default=0)
    risk_tier = Column(String(10), nullable=True)  # low / medium / high / critical
    review_rule = Column(String(50), nullable=True)  # 命中的审查规则
    reviewer = Column(String(100), nullable=True)

    # 门禁结果
    gate_v1 = Column(String(10), default="pending")  # 引用完整性: pass / fail / pending
    gate_v2 = Column(String(10), default="pending")  # 废止一致性
    gate_v3 = Column(String(10), default="pending")  # 类型相容性
    gate_v4 = Column(String(10), default="pending")  # 域一致性
    status = Column(String(20), default="pending", index=True)  # pending / passed / published / rolled_back
    rollback_group = Column(String(36), nullable=True)  # 关联批次一起回滚

    # 候选事实 JSON
    facts_json = Column(Text, nullable=True)  # JSON: [{type, data, ...}]
    violations_json = Column(Text, nullable=True)  # JSON: [{gate, reason, ...}]
