"""企业管理服务 — CRUD + 隔离"""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.enterprises import Enterprise, Tenant


class EnterpriseService:
    """企业管理 CRUD"""

    @staticmethod
    def list_enterprises(tenant_id: int, db: Session) -> list[Enterprise]:
        return db.query(Enterprise).filter(Enterprise.tenant_id == tenant_id).all()

    @staticmethod
    def get_enterprise(enterprise_id: int, tenant_id: int, db: Session) -> Optional[Enterprise]:
        return db.query(Enterprise).filter(
            Enterprise.id == enterprise_id,
            Enterprise.tenant_id == tenant_id,
        ).first()

    @staticmethod
    def create_enterprise(
        tenant_id: int,
        name: str,
        db: Session,
        tax_id: Optional[str] = None,
        taxpayer_type: str = "general",
        industry: Optional[str] = None,
        scale: str = "small",
    ) -> Enterprise:
        now = datetime.utcnow()
        enterprise = Enterprise(
            tenant_id=tenant_id,
            name=name,
            tax_id=tax_id,
            taxpayer_type=taxpayer_type,
            industry=industry,
            scale=scale,
            created_at=now,
            updated_at=now,
        )
        db.add(enterprise)
        db.flush()
        return enterprise

    @staticmethod
    def update_enterprise(
        enterprise_id: int,
        tenant_id: int,
        db: Session,
        **kwargs,
    ) -> Optional[Enterprise]:
        enterprise = EnterpriseService.get_enterprise(enterprise_id, tenant_id, db)
        if not enterprise:
            return None

        for key, value in kwargs.items():
            if hasattr(enterprise, key) and value is not None:
                setattr(enterprise, key, value)

        enterprise.updated_at = datetime.utcnow()
        db.flush()
        return enterprise

    @staticmethod
    def delete_enterprise(enterprise_id: int, tenant_id: int, db: Session) -> bool:
        enterprise = EnterpriseService.get_enterprise(enterprise_id, tenant_id, db)
        if not enterprise:
            return False
        db.delete(enterprise)
        db.flush()
        return True
