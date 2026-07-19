"""建设 API — 节点/边创建 + 分层判断 + Schema 校验"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.building import NodeCreator, EdgeCreator, TierClassifier, SchemaValidator

router = APIRouter(prefix="/api/build", tags=["build"])


@router.post("/layer-judgment/{candidate_id}")
async def judge_layer(candidate_id: int, db: Session = Depends(get_db)):
    """判断候选分层 (axiom/theorem/corollary)"""
    try:
        return TierClassifier.judge(candidate_id, db)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/nodes")
async def create_nodes(
    candidate_ids: list[int],
    db: Session = Depends(get_db),
):
    """批量创建 KG 节点（从候选）"""
    results = NodeCreator.batch_create(candidate_ids, db)
    db.commit()
    return {"created": len([r for r in results if "error" not in r]), "results": results}


@router.post("/nodes/{candidate_id}")
async def create_single_node(
    candidate_id: int,
    legal_ref: str | None = None,
    db: Session = Depends(get_db),
):
    """从单个候选创建节点"""
    try:
        result = NodeCreator.create_node(candidate_id, db, legal_ref=legal_ref)
        db.commit()
        return result
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/edges")
async def create_edge(
    source_id: int,
    target_id: int,
    edge_type: str,
    db: Session = Depends(get_db),
):
    """创建 KG 边"""
    try:
        result = EdgeCreator.create_edge(source_id, target_id, edge_type, db)
        db.commit()
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/edges/derives-from")
async def create_derives_from(
    theorem_id: int,
    axiom_id: int,
    db: Session = Depends(get_db),
):
    """为 theorem 创建 derives_from 边指向 axiom"""
    try:
        result = EdgeCreator.create_derives_from(theorem_id, axiom_id, db)
        db.commit()
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/schema/validate")
async def validate_schema(db: Session = Depends(get_db)):
    """手动触发 Schema 校验"""
    result = SchemaValidator.validate(db)
    if not result["valid"]:
        raise HTTPException(422, detail=result)
    return result
