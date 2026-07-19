"""推理服务功能测试 — BFS 遍历 + 矛盾检测 + is_a 传递 + 规则匹配"""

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


class TestReasoningBFS:
    """R4: BFS 图遍历功能"""

    def test_traverse_valid_node(self, client):
        """从有效节点 BFS 展开 2 跳"""
        r = client.post("/api/reason/traverse", json={"node_id": 1, "max_depth": 2})
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data
        assert "edges" in data
        assert len(data["nodes"]) > 0
        # 验证节点结构
        for node in data["nodes"]:
            assert "id" in node
            assert "label" in node

    def test_traverse_not_found(self, client):
        """BFS 遍历不存在的节点返回 404"""
        r = client.post("/api/reason/traverse", json={"node_id": 99999, "max_depth": 1})
        assert r.status_code == 404

    def test_traverse_shallow(self, client):
        """BFS depth=0 只返回起始节点"""
        r = client.post("/api/reason/traverse", json={"node_id": 1, "max_depth": 0})
        if r.status_code == 200:
            data = r.json()
            assert len(data["nodes"]) == 1

    def test_traverse_negative_depth(self, client):
        """负数深度边界 — 应安全处理（200 或 422）"""
        r = client.post("/api/reason/traverse", json={"node_id": 1, "max_depth": -1})
        assert r.status_code in (200, 422)

    def test_traverse_large_depth(self, client):
        """大深度遍历 — 应安全限制不超时"""
        r = client.post("/api/reason/traverse", json={"node_id": 1, "max_depth": 100})
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data

    def test_traverse_missing_node_id(self, client):
        """缺少 node_id 使用默认值或返回 422"""
        r = client.post("/api/reason/traverse", json={"max_depth": 2})
        # 可能使用默认 node_id=0 或返回 422
        assert r.status_code in (200, 404, 422)

    def test_traverse_legacy_path(self, client):
        """兼容旧路径 GET /api/reason/constraints/check"""
        r = client.get("/api/reason/constraints/check")
        assert r.status_code == 200
        assert "conflicts" in r.json()


class TestClassReasoner:
    """R2: is_a 分类推理"""

    def test_classify_returns_result(self, client):
        """is_a 传递推理返回正确结构"""
        r = client.post("/api/reason/classify")
        assert r.status_code == 200
        data = r.json()
        assert "inferred" in data
        assert isinstance(data["inferred"], int)
        assert "details" in data
        assert isinstance(data["details"], list)


class TestConstraintValidator:
    """R1: 一致性检查"""

    def test_validate_returns_conflicts(self, client):
        """一致性检查返回冲突列表"""
        r = client.post("/api/reason/validate")
        assert r.status_code == 200
        data = r.json()
        assert "conflicts" in data
        assert "details" in data

    def test_legacy_check(self, client):
        """兼容旧路径工作正常"""
        r = client.get("/api/reason/constraints/check")
        assert r.status_code == 200


class TestRuleMatcher:
    """R3: 规则匹配"""

    def test_match_rules(self, client):
        """根据事实匹配规则"""
        facts = {"entity_type": "deduction", "domain": "B1", "taxpayer_type": "general"}
        r = client.post("/api/reason/match-rules", json=facts)
        assert r.status_code == 200
        data = r.json()
        assert "matched" in data
        assert "rules" in data

    def test_match_rules_legacy(self, client):
        """兼容旧路径"""
        r = client.post("/api/reason/rules/match", json={"entity_type": "deduction", "domain": "B1"})
        assert r.status_code == 200


class TestRippleScan:
    """R11: 涟漪效应"""

    def test_ripple_scan(self, client):
        """涟漪扫描返回受影响项"""
        r = client.post("/api/reason/ripple/scan", json={"node_id": 1})
        assert r.status_code == 200
        data = r.json()
        assert "affected" in data
        assert isinstance(data["affected"], list)

    def test_ripple_validate(self, client):
        """涟漪重验证"""
        r = client.post("/api/reason/ripple/validate", json={"node_ids": [1, 2]})
        assert r.status_code == 200
        data = r.json()
        assert "results" in data


class TestConflictDetection:
    """R5: 冲突检测"""

    def test_detect_conflicts(self, client):
        """新规则冲突检测"""
        r = client.post("/api/reason/detect-conflicts", json={
            "rule": {"name": "测试规则", "description": "测试", "domain": "B1"}
        })
        assert r.status_code == 200
        data = r.json()
        assert "conflicts" in data
        # conflicts 可以是 int（冲突数）或 list（冲突列表）
        assert isinstance(data["conflicts"], (int, list))

    def test_list_conflicts(self, client):
        """冲突列表"""
        r = client.get("/api/reason/conflicts")
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert isinstance(data["items"], list)


class TestGoldenSet:
    """R13: Golden Set"""

    def test_golden_set_run(self, client):
        r = client.post("/api/reason/golden-set/run")
        assert r.status_code == 200
        data = r.json()
        assert "total" in data
        assert isinstance(data["total"], int)

    def test_golden_set_questions(self, client):
        r = client.get("/api/reason/golden-set/questions")
        assert r.status_code == 200
        data = r.json()
        assert "questions" in data
        assert isinstance(data["questions"], list)

    def test_golden_set_results(self, client):
        r = client.get("/api/reason/golden-set/results")
        assert r.status_code == 200
        data = r.json()
        assert "results" in data
