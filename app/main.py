"""OOE 本源本体引擎 — FastAPI 应用入口

构建时（Ontology Factory）和运行时（OAG Pipeline）共用此入口。
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.common.error_codes import AppException

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# ── 模块级单例（lifespan 初始化后可用） ──

_db_engine = None
_chroma_client = None
_schema_loader = None


def get_db_engine():
    """获取 SQLAlchemy Engine 单例"""
    global _db_engine
    if _db_engine is None:
        raise RuntimeError("DB Engine 尚未初始化")
    return _db_engine


def get_chroma_client():
    """获取 ChromaDB 客户端单例"""
    global _chroma_client
    if _chroma_client is None:
        raise RuntimeError("ChromaDB 客户端尚未初始化")
    return _chroma_client


def get_schema_loader():
    """获取 YAML Schema 加载器单例"""
    global _schema_loader
    if _schema_loader is None:
        raise RuntimeError("Schema Loader 尚未初始化")
    return _schema_loader


# ── Lifespan ──────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _db_engine, _chroma_client, _schema_loader

    logger.info("OOE 引擎启动中...")

    # 1. SQLite Engine + 建表
    from app.db import init_db, Base
    import app.models  # noqa: F401 — 确保所有模型注册到 Base

    db_url = settings.db_url()
    _db_engine = init_db(db_url, echo=False)
    Base.metadata.create_all(bind=_db_engine)

    # 数据库迁移（启动时自动执行）
    from app.db_migrations import run_migrations
    run_migrations(_db_engine)

    logger.info("SQLite 连接就绪 + 表结构已同步: %s", db_url)

    # 2. ChromaDB
    import chromadb

    persist_dir = settings.chroma_persist_dir()
    Path(persist_dir).mkdir(parents=True, exist_ok=True)
    _chroma_client = chromadb.PersistentClient(path=persist_dir)
    logger.info("ChromaDB 就绪: %s", persist_dir)

    # 3. YAML Schema 加载
    from app.services.schema_loader import SchemaLoader

    schema_dir = settings.schema_dir_abs()
    _schema_loader = SchemaLoader(schema_dir)
    _schema_loader.load()
    logger.info("Schema 加载完成: %d 实体类型, %d 关系类型", len(_schema_loader.entity_types), len(_schema_loader.relation_types))

    logger.info("OOE 引擎启动完成")

    yield

    # Shutdown
    if _db_engine:
        _db_engine.dispose()
    logger.info("OOE 引擎已关闭")


# ── App ───────────────────────────────────

app = FastAPI(
    title="OOE OntoOrigin Engine",
    description="本源本体引擎 — 知识采集/梳理/建设/存储/推理全链路",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=_http_status(exc.category),
        content={
            "error": {
                "category": exc.category.value,
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail,
            }
        },
    )


def _http_status(category) -> int:
    from app.common.error_codes import ErrorCategory

    mapping = {
        ErrorCategory.AUTH: 401,
        ErrorCategory.USER: 404,
        ErrorCategory.ENTITY: 404,
        ErrorCategory.RELATION: 422,
        ErrorCategory.STAGING: 422,
        ErrorCategory.REASONING: 422,
        ErrorCategory.CALCULATOR: 422,
        ErrorCategory.LLM: 502,
        ErrorCategory.SYSTEM: 500,
    }
    return mapping.get(category, 500)


# ── 路由注册 ──

from app.api.health import router as health_router
from app.api.collect import router as collect_router
from app.api.organize import router as organize_router
from app.api.build import router as build_router
from app.api.staging import router as staging_router
from app.api.ask import router as ask_router
from app.api.enterprise import router as enterprise_router
from app.api.search import router as search_router
from app.api.reasoning import router as reasoning_router
from app.api.actions import router as actions_router
from app.api.inbox import router as inbox_router

app.include_router(health_router)
app.include_router(collect_router)
app.include_router(organize_router)
app.include_router(build_router)
app.include_router(staging_router)
app.include_router(ask_router)
app.include_router(enterprise_router)
app.include_router(search_router)
app.include_router(reasoning_router)
app.include_router(actions_router)
app.include_router(inbox_router)


@app.get("/")
async def root():
    return {"engine": "OOE OntoOrigin Engine", "version": "0.1.0", "docs": "/docs"}
