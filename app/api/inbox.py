"""收件箱 & 改进建议 API"""

from fastapi import APIRouter

from app.services.inbox import get_inbox, get_improvements, get_taglines, get_article_content

router = APIRouter(prefix="/api", tags=["inbox"])


@router.get("/inbox")
async def inbox():
    """采集收件箱 — 飞书采集的文章列表"""
    return get_inbox()


@router.get("/improvements")
async def improvements():
    """改进建议索引 — 行业文章分析建议列表"""
    return get_improvements()


@router.get("/inbox/article")
async def inbox_article(file: str):
    """读取单篇文章全文"""
    return get_article_content(file)


@router.get("/taglines")
async def taglines():
    """营销金句库"""
    return get_taglines()
