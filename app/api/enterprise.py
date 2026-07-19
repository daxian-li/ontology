"""企业管理 API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.enterprise import EnterpriseService

router = APIRouter(prefix="/api/enterprises", tags=["enterprises"])


@router.get("")
async def list_enterprises(tenant_id: int = 1, db: Session = Depends(get_db)):
    """获取租户下所有企业"""
    enterprises = EnterpriseService.list_enterprises(tenant_id, db)
    return {
        "total": len(enterprises),
        "enterprises": [
            {
                "id": e.id, "name": e.name, "tax_id": e.tax_id,
                "taxpayer_type": e.taxpayer_type, "industry": e.industry,
                "scale": e.scale,
            }
            for e in enterprises
        ],
    }


@router.get("/{enterprise_id}")
async def get_enterprise(enterprise_id: int, tenant_id: int = 1, db: Session = Depends(get_db)):
    """获取单个企业"""
    enterprise = EnterpriseService.get_enterprise(enterprise_id, tenant_id, db)
    if not enterprise:
        raise HTTPException(404, "企业不存在")
    return {
        "id": enterprise.id, "name": enterprise.name,
        "tax_id": enterprise.tax_id, "taxpayer_type": enterprise.taxpayer_type,
        "industry": enterprise.industry, "scale": enterprise.scale,
    }


@router.post("")
async def create_enterprise(
    name: str,
    tenant_id: int = 1,
    tax_id: str | None = None,
    taxpayer_type: str = "general",
    industry: str | None = None,
    scale: str = "small",
    db: Session = Depends(get_db),
):
    """创建企业"""
    enterprise = EnterpriseService.create_enterprise(
        tenant_id=tenant_id, name=name, db=db,
        tax_id=tax_id, taxpayer_type=taxpayer_type,
        industry=industry, scale=scale,
    )
    db.commit()
    return {"id": enterprise.id, "name": enterprise.name}


@router.put("/{enterprise_id}")
async def update_enterprise(
    enterprise_id: int,
    name: str | None = None,
    tax_id: str | None = None,
    taxpayer_type: str | None = None,
    industry: str | None = None,
    scale: str | None = None,
    tenant_id: int = 1,
    db: Session = Depends(get_db),
):
    """更新企业"""
    kwargs = {k: v for k, v in {
        "name": name, "tax_id": tax_id,
        "taxpayer_type": taxpayer_type, "industry": industry, "scale": scale,
    }.items() if v is not None}

    enterprise = EnterpriseService.update_enterprise(enterprise_id, tenant_id, db, **kwargs)
    if not enterprise:
        raise HTTPException(404, "企业不存在")
    db.commit()
    return {"id": enterprise.id, "name": enterprise.name}


@router.delete("/{enterprise_id}")
async def delete_enterprise(enterprise_id: int, tenant_id: int = 1, db: Session = Depends(get_db)):
    """删除企业"""
    ok = EnterpriseService.delete_enterprise(enterprise_id, tenant_id, db)
    if not ok:
        raise HTTPException(404, "企业不存在")
    db.commit()
    return {"deleted": True}
