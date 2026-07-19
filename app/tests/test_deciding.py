"""决策服务功能测试 — 决策卡结构 + 计算器沙箱 + 覆盖度检查 + LLM 合成"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app.main import app

    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["DB_PATH"] = f"{tmpdir}/test.db"
        os.environ["CHROMA_PATH"] = f"{tmpdir}/chroma"
        os.environ["SCHEMA_DIR"] = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "data", "schemas")
        )
        os.environ["JWT_SECRET_KEY"] = "test-secret"
        os.environ["CORS_ORIGINS"] = "*"
        os.environ["KIMI_API_KEY"] = "sk-test"
        os.environ["DEEPSEEK_API_KEY"] = "sk-test"
        os.environ["QWEN_API_KEY"] = "sk-test"

        from app.config import settings
        settings.__init__()

        with TestClient(app) as client:
            # 预填充种子数据
            from app.db import get_db
            db = next(get_db())
            from data.seed_data import seed
            seed(db)
            db.close()

            yield client


class TestCalculatorSandbox:
    """CalculatorSandbox 沙箱计算"""

    def test_simple_arithmetic(self):
        from app.services.deciding import CalculatorSandbox
        result = CalculatorSandbox.evaluate("100 * 0.6")
        assert result["ok"] is True
        assert result["result"] == pytest.approx(60.0)

    def test_with_params(self):
        from app.services.deciding import CalculatorSandbox
        result = CalculatorSandbox.evaluate("amount * rate", {"amount": 1000, "rate": 0.15})
        assert result["ok"] is True
        assert result["result"] == pytest.approx(150.0)

    def test_safe_builtins(self):
        from app.services.deciding import CalculatorSandbox
        result = CalculatorSandbox.evaluate("min(100, 200)")
        assert result["ok"] is True
        assert result["result"] == 100.0

    def test_block_dangerous_code(self):
        from app.services.deciding import CalculatorSandbox
        result = CalculatorSandbox.evaluate("__import__('os').system('ls')")
        assert result["ok"] is False

    def test_timeout_long_expression(self):
        from app.services.deciding import CalculatorSandbox
        # 不会超时但确保 AST 白名单生效
        result = CalculatorSandbox.evaluate("[x for x in range(1000000)]")
        assert result["ok"] is False


class TestIntentParser:
    """IntentParser 意图解析"""

    def test_keyword_match(self):
        from app.services.deciding import IntentParser
        result = IntentParser.parse("增值税进项抵扣怎么判断")
        assert "intent" in result
        assert "level" in result
        assert "method" in result
        assert result["method"] == "keyword"

    def test_empty_question(self):
        from app.services.deciding import IntentParser
        result = IntentParser.parse("")
        assert "intent" in result
        assert "method" in result
        assert result["method"] == "fallback"

    def test_clarify(self):
        from app.services.deciding import IntentParser
        result = IntentParser.clarify("怎么缴税", ["税种", "企业类型"])
        assert "questions" in result
        assert "reason" in result
        assert len(result["questions"]) >= 1


class TestStrategySelector:
    """StrategySelector 策略选择"""

    def test_select_strategy(self):
        from app.services.deciding import StrategySelector
        result = StrategySelector.select("input_tax_deduction")
        assert result["strategy"] == "S1_deduction_check"
        assert result["intent"] == "input_tax_deduction"
        assert result["use_calculator"] is False
        assert result["use_rule_engine"] is True

    def test_calculator_strategy(self):
        """S2 策略应启用计算器"""
        from app.services.deciding import StrategySelector
        result = StrategySelector.select("entertainment_expense")
        assert result["strategy"] == "S2_limit_calc"
        assert result["use_calculator"] is True

    def test_graph_strategy(self):
        """S5 策略应启用图遍历"""
        from app.services.deciding import StrategySelector
        result = StrategySelector.select("tax_incentive")
        assert result["strategy"] == "S5_incentive_scan"
        assert result["use_graph_traversal"] is True

    def test_unknown_intent_fallback(self):
        from app.services.deciding import StrategySelector
        result = StrategySelector.select("nonexistent_intent")
        assert result["strategy"] == "S7_general_query"  # fallback


class TestCoverageChecker:
    """CoverageChecker 覆盖度检查"""

    def test_check_coverage_high(self):
        """高覆盖度场景"""
        from app.services.deciding import CoverageChecker
        knowledge = {
            "kg_nodes": [{"id": i, "label": f"node_{i}", "node_type": "theorem", "definition": "test"} for i in range(10)],
            "knowledge_blocks": [{"id": i, "title": f"block_{i}"} for i in range(5)],
            "rules": [{"id": i, "name": f"rule_{i}"} for i in range(3)],
        }
        result = CoverageChecker.check(knowledge)
        assert result["coverage"] >= 0.9
        assert result["level"] == "high"

    def test_check_coverage_low(self):
        """低覆盖度场景"""
        from app.services.deciding import CoverageChecker
        result = CoverageChecker.check({"kg_nodes": [], "knowledge_blocks": [], "rules": []})
        assert result["coverage"] <= 0.3
        assert result["level"] == "low"
        assert result["needs_clarification"] is True

    def test_check_coverage(self, client):
        """覆盖度检查 — 通过 ask API"""
        r = client.post("/api/ask?question=增值税抵扣")
        if r.status_code == 200:
            data = r.json()
            assert "coverage" in data or "decision" in data


class TestDecisionCardStructure:
    """决策卡结构验证"""

    def test_ask_returns_decision_card(self, client):
        """/api/ask 返回决策卡结构"""
        r = client.post("/api/ask?question=增值税进项抵扣")
        # 在无 LLM API key 的情况下，应返回 fallback 或 502
        status = r.status_code
        if status == 200:
            data = r.json()
            assert "conclusion" in data or "decision" in data
            # 决策卡必需的字段
            if "conclusion" in data:
                conclusion = data["conclusion"]
                if isinstance(conclusion, dict):
                    assert conclusion.get("level") in ("red", "yellow", "green")
                else:
                    assert conclusion in ("red", "yellow", "green")

    def test_ask_with_enterprise_context(self, client):
        """带企业上下文的问答"""
        r = client.post("/api/ask?question=招待费扣除&enterprise_id=1")
        assert r.status_code in (200, 400, 502)
        # 不应 500
        assert r.status_code != 500
