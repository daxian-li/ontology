"""健康检查与状态端点"""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """服务健康检查

    返回各依赖组件的连接状态。
    """
    # 延迟导入避免循环依赖
    from app.main import get_db_engine, get_chroma_client, get_schema_loader

    db_ok = False
    chroma_ok = False
    schema_ok = False

    try:
        engine = get_db_engine()
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        db_ok = True
    except Exception:
        pass

    try:
        get_chroma_client()
        chroma_ok = True
    except Exception:
        pass

    try:
        get_schema_loader()
        schema_ok = True
    except Exception:
        pass

    return {
        "status": "ok" if (db_ok and chroma_ok and schema_ok) else "degraded",
        "db": db_ok,
        "chroma": chroma_ok,
        "schema": schema_ok,
    }


@router.get("/status")
async def status():
    """KG 状态概览

    返回知识图谱的基本统计信息。
    """
    from app.main import get_db_engine
    from sqlalchemy import text

    engine = get_db_engine()
    stats: dict = {}

    try:
        with engine.connect() as conn:
            stats["kg_nodes"] = conn.execute(text("SELECT COUNT(*) FROM kg_nodes")).scalar() or 0
            stats["kg_edges"] = conn.execute(text("SELECT COUNT(*) FROM kg_edges")).scalar() or 0
            stats["candidates"] = conn.execute(text("SELECT COUNT(*) FROM candidates")).scalar() or 0
            stats["knowledge_blocks"] = conn.execute(text("SELECT COUNT(*) FROM knowledge_blocks")).scalar() or 0
            stats["enterprises"] = conn.execute(text("SELECT COUNT(*) FROM enterprises")).scalar() or 0
    except Exception:
        stats["error"] = "数据库表尚未初始化"

    return stats
