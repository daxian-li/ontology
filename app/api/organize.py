"""梳理 API — 去重 + 消歧 + 分类 + 层级推断"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.organization import Deduplicator, Disambiguator, Classifier, HierarchyInferrer
from app.models.candidates import Candidate

router = APIRouter(prefix="/api/organize", tags=["organize"])


@router.post("/dedup/run")
async def run_dedup(db: Session = Depends(get_db)):
    """执行去重流程（精确 + 语义）"""
    exact = Deduplicator.exact_dedup(db)
    semantic = Deduplicator.semantic_dedup(db)
    db.commit()
    return {"exact": exact, "semantic": semantic}


@router.post("/disambiguate")
async def run_disambiguate(db: Session = Depends(get_db)):
    """批量消歧"""
    result = Disambiguator.batch_disambiguate(db)
    db.commit()
    return result


@router.post("/disambiguate/{id_a}/{id_b}")
async def disambiguate_pair(id_a: int, id_b: int, db: Session = Depends(get_db)):
    """两个候选之间的消歧评分"""
    c1 = db.query(Candidate).filter(Candidate.id == id_a).first()
    c2 = db.query(Candidate).filter(Candidate.id == id_b).first()
    if not c1 or not c2:
        raise HTTPException(404, "候选不存在")
    return Disambiguator.disambiguate(c1, c2)


@router.post("/classify/batch")
async def batch_classify(db: Session = Depends(get_db)):
    """批量分类"""
    result = Classifier.batch_classify(db)
    db.commit()
    return result


@router.post("/classify/{candidate_id}")
async def classify_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """对单个候选推荐分类"""
    try:
        result = Classifier.classify(candidate_id, db)
        db.commit()
        return result
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/hierarchy/infer")
async def infer_hierarchy(
    status: str = Query("pending_review"),
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
):
    """推断候选实体间的 is_a 层级关系"""
    candidates = db.query(Candidate).filter(
        Candidate.status == status
    ).limit(limit).all()

    if not candidates:
        return {"relations": [], "message": "没有符合条件的候选实体"}

    relations = HierarchyInferrer.infer(candidates, db)
    return {"relations": relations, "candidate_count": len(candidates)}
