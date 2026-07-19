"""暂存 API — 批次创建 + 发布 + 回滚 + 审批"""

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.staging import StagingGate
from app.models.staging_facts import StagingFact
from app.models.candidates import Candidate

router = APIRouter(prefix="/api/build/staging", tags=["staging"])


@router.post("/batch")
async def create_staging_batch(
    candidate_ids: list[int],
    db: Session = Depends(get_db),
):
    """创建暂存批次，执行四道门禁"""
    try:
        batch = StagingGate.create_batch(candidate_ids, db)
        db.commit()
        return {
            "batch_id": batch.batch_id,
            "fact_count": batch.fact_count,
            "risk_tier": batch.risk_tier,
            "gates": {"V1": batch.gate_v1, "V2": batch.gate_v2, "V3": batch.gate_v3, "V4": batch.gate_v4},
            "status": batch.status,
            "violations_count": len(batch.violations_json or "[]") if batch.violations_json else 0,
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/batch/{batch_id}")
async def get_batch_detail(batch_id: str, db: Session = Depends(get_db)):
    """获取批次详情（含候选列表）"""
    batch = db.query(StagingFact).filter(StagingFact.batch_id == batch_id).first()
    if not batch:
        raise HTTPException(404, f"批次 {batch_id} 不存在")

    candidates = []
    if batch.facts_json:
        facts = json.loads(batch.facts_json)
        fact_ids = [f["id"] for f in facts]
        candidates = db.query(Candidate).filter(Candidate.id.in_(fact_ids)).all()

    return {
        "batch_id": batch.batch_id,
        "status": batch.status,
        "risk_tier": batch.risk_tier,
        "gates": {"V1": batch.gate_v1, "V2": batch.gate_v2, "V3": batch.gate_v3, "V4": batch.gate_v4},
        "candidates": [
            {
                "id": c.id,
                "name": c.name,
                "entity_type": c.entity_type,
                "confidence": c.confidence,
                "dual_status": c.dual_status,
                "status": c.status,
                "source_span": c.source_span,
                "source_file": getattr(c, "source_file", None),
                "chunk_id": c.source_chunk_id,
                "model_a_output": getattr(c, "model_a_output", None),
                "model_b_output": getattr(c, "model_b_output", None),
            }
            for c in candidates
        ],
    }


@router.post("/batch/{batch_id}/approve")
async def approve_candidate(batch_id: str, body: dict, db: Session = Depends(get_db)):
    """审核通过单个候选"""
    candidate_id = body.get("candidate_id")
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(404, f"候选 {candidate_id} 不存在")
    candidate.status = "approved"
    db.commit()
    return {"candidate_id": candidate_id, "status": "approved"}


@router.post("/batch/{batch_id}/reject")
async def reject_candidate(batch_id: str, body: dict, db: Session = Depends(get_db)):
    """审核拒绝单个候选"""
    candidate_id = body.get("candidate_id")
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(404, f"候选 {candidate_id} 不存在")
    candidate.status = "rejected"
    db.commit()
    return {"candidate_id": candidate_id, "status": "rejected"}


@router.get("/batches")
async def list_batches(
    status: str | None = None,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """查询暂存批次列表"""
    query = db.query(StagingFact)
    if status:
        query = query.filter(StagingFact.status == status)
    batches = query.order_by(StagingFact.created_at.desc()).limit(limit).all()

    return {
        "total": len(batches),
        "batches": [
            {
                "batch_id": b.batch_id,
                "fact_count": b.fact_count,
                "risk_tier": b.risk_tier,
                "status": b.status,
                "gates": {"V1": b.gate_v1, "V2": b.gate_v2, "V3": b.gate_v3, "V4": b.gate_v4},
            }
            for b in batches
        ],
    }
