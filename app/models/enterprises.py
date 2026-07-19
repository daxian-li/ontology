"""表 12: enterprises — 企业画像
表 13: tenants — 多租户组织
表 14: users — 租户用户
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey, CheckConstraint
from app.db import Base
from app.models.base import TimestampMixin


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"
    __table_args__ = (
        CheckConstraint(
            "plan IN ('free', 'pro', 'enterprise')",
            name="ck_tenants_plan",
        ),
        CheckConstraint(
            "is_active IN ('Y', 'N')",
            name="ck_tenants_is_active",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    plan = Column(String(20), default="free")  # free / pro / enterprise
    data_isolation_key = Column(String(50), nullable=False, unique=True)  # Phase 1 常量, Phase 2 行级隔离
    is_active = Column(String(1), default="Y")


class User(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'accountant', 'owner', 'viewer')",
            name="ck_users_role",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    username = Column(String(100), nullable=False, unique=True)
    hashed_password = Column(String(200), nullable=True)  # MVP 演示模式可空
    role = Column(String(20), default="viewer")  # admin / accountant / owner / viewer


class Enterprise(Base, TimestampMixin):
    __tablename__ = "enterprises"
    __table_args__ = (
        CheckConstraint(
            "taxpayer_type IS NULL OR taxpayer_type IN ('general', 'small_scale')",
            name="ck_enterprises_taxpayer_type",
        ),
        CheckConstraint(
            "scale IS NULL OR scale IN ('small', 'medium', 'large')",
            name="ck_enterprises_scale",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    tax_id = Column(String(50), nullable=True)  # 纳税人识别号
    taxpayer_type = Column(String(20), nullable=True)  # general / small_scale
    industry = Column(String(100), nullable=True)
    scale = Column(String(20), nullable=True)  # small / medium / large
    registered_capital = Column(String(50), nullable=True)
    employee_count = Column(Integer, nullable=True)
    annual_revenue = Column(String(50), nullable=True)  # 年收入区间
    profile_json = Column(Text, nullable=True)  # 扩展企业画像 JSON
