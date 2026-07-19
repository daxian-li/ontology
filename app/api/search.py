"""检索 API"""

from fastapi import APIRouter, Depends, Query as FastQuery
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.search import SearchService

router = APIRouter(prefix="/api/knowledge", tags=["search"])


@router.get("/search")
async def search(
    q: str = FastQuery(..., description="搜索关键词"),
    top_k: int = FastQuery(10, le=50),
    db: Session = Depends(get_db),
):
    """统一知识检索"""
    results = SearchService.search(q, db, top_k=top_k)
    return results
