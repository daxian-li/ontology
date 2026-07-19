"""SQLAlchemy 数据库引擎和会话管理"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

Base = declarative_base()
SessionLocal = None


def init_db(db_url: str, echo: bool = False):
    """初始化数据库引擎和会话工厂"""
    global SessionLocal

    engine = create_engine(
        db_url,
        echo=echo,
        connect_args={"check_same_thread": False},
    )
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return engine


def get_db():
    """FastAPI 依赖注入：获取数据库会话"""
    if SessionLocal is None:
        raise RuntimeError("DB 尚未初始化")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
