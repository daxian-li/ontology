"""OOE 测试基础配置"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    """自动 Mock 环境变量"""
    monkeypatch.setenv("DB_PATH", "data/test_oo.db")
    monkeypatch.setenv("CHROMA_PATH", "data/test_chroma")
    monkeypatch.setenv("SCHEMA_DIR", "data/schemas")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("CORS_ORIGINS", "*")
    monkeypatch.setenv("KIMI_API_KEY", "sk-test-kimi")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test-deepseek")
    monkeypatch.setenv("QWEN_API_KEY", "sk-test-qwen")


@pytest.fixture(autouse=True)
def mock_llm(monkeypatch):
    """自动 Mock LLM 调用，确保测试纯内存运行，无外部网络依赖"""
    def mock_call_llm(
        prompt: str,
        system: str = "",
        response_format=None,
        provider: str = "kimi",
        use_cache: bool = False,
    ) -> dict:
        """返回标准化的 mock 响应，包含足够字段让上层代码正常解析"""
        return {
            "intent": "deduction_check",
            "domain": "B1",
            "strategy": "S1",
            "confidence": 0.9,
            "entity_type": "deduction",
            "entities": [],
            "missing_info": [],
            "status": "ok",
            "answer": "根据相关法规，该事项属于可抵扣范围。",
            "summary": "Mock LLM 响应 — 测试模式",
            "conclusion": "green",
            "coverage": 0.85,
            "evidence_chain": [
                {"level": "conclusion", "text": "Mock 结论"},
                {"level": "rule", "text": "Mock 规则依据"},
            ],
            "risks": [],
            "uncertainties": [],
            "actions": [],
            "suggestion": "Mock 建议",
        }

    import app.common.llm_client as llm_module
    monkeypatch.setattr(llm_module, "call_llm", mock_call_llm)


@pytest.fixture
def mock_db_session():
    """Mock SQLAlchemy Session"""
    from unittest.mock import MagicMock

    session = MagicMock()
    session.execute = MagicMock()
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.close = MagicMock()

    result = MagicMock()
    result.fetchone = MagicMock()
    result.fetchall = MagicMock()
    result.scalar_one_or_none = MagicMock()
    result.all = MagicMock()
    result.scalar = MagicMock(return_value=0)
    session.execute.return_value = result

    return session
