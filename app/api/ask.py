"""决策 API — 问答 + 反馈"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.deciding import IntentParser, KnowledgeRetriever, DecisionCardBuilder, FeedbackProcessor

router = APIRouter(prefix="/api/ask", tags=["ask"])


@router.post("")
async def ask(
    question: str,
    enterprise_id: int | None = None,
    db: Session = Depends(get_db),
):
    """提交财税问题，返回 DecisionCard"""
    if not question.strip():
        raise HTTPException(400, "问题不能为空")

    # 1. 意图解析
    intent = IntentParser.parse(question)

    # 2. 知识检索
    knowledge = KnowledgeRetriever.retrieve(question, db)

    # 3. 构建决策卡片
    card = DecisionCardBuilder.build(
        question=question,
        intent=intent,
        knowledge=knowledge,
        enterprise_id=enterprise_id,
        db=db,
    )

    card["intent_detail"] = intent
    card["knowledge_sources"] = {
        "kg_nodes": len(knowledge.get("kg_nodes", [])),
        "knowledge_blocks": len(knowledge.get("knowledge_blocks", [])),
        "rules": len(knowledge.get("rules", [])),
    }

    return card


@router.post("/feedback/{thread_id}")
async def submit_feedback(
    thread_id: str,
    rating: str = Query(..., pattern=r"^[+\-]$"),
    correction: str | None = None,
    user_id: int | None = None,
    db: Session = Depends(get_db),
):
    """提交 👍/👎 反馈"""
    result = FeedbackProcessor.process(
        thread_id=thread_id,
        rating=rating,
        user_id=user_id,
        db=db,
        correction=correction,
    )
    db.commit()
    return result
