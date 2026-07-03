"""
基础测试配置。
用法：新项目在此扩展 fixture，所有测试无需外部依赖。
"""
import os
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    """自动 Mock 环境变量，避免缺 .env 报错"""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("AI_API_KEY", "sk-test")
    monkeypatch.setenv("CORS_ORIGINS", "*")


@pytest.fixture
def mock_session():
    """Mock SQLAlchemy AsyncSession"""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()

    # Mock 查询结果
    result = MagicMock()
    result.fetchone = MagicMock()
    result.fetchall = MagicMock()
    result.scalar_one_or_none = MagicMock()
    result.all = MagicMock()
    session.execute.return_value = result

    return session


@pytest.fixture
def mock_db_session(mock_session):
    """Mock get_db 依赖注入"""
    # 用法：在 FastAPI 依赖中替换
    # app.dependency_overrides[get_db] = lambda: mock_session
    return mock_session
