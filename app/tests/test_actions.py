"""Actions API 测试 — 覆盖 CRUD + 按规则查询 + 按类型分组"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client_with_data():
    """创建含种子数据的 TestClient"""
    from app.main import app
    from app.config import settings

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
            # Run seed data first
            from app.db import SessionLocal
            from data.seed_data import seed
            db = SessionLocal()
            try:
                seed(db)
            finally:
                db.close()
            yield client


class TestActionsCreate:
    """创建 Action"""

    def test_create_action_ok(self, client_with_data):
        r = client_with_data.post("/api/actions", json={
            "action_type": "filing",
            "steps": [
                {"step_number": 1, "description": "整理申报材料", "auto_or_manual": "manual"},
                {"step_number": 2, "description": "登录电子税务局", "auto_or_manual": "manual"},
            ],
            "deadline": "次年5月31日前",
            "authority": "accountant_confirm",
        })
        assert r.status_code == 200
        assert r.json()["success"] is True
        assert r.json()["data"]["action_type"] == "filing"

    def test_create_action_missing_steps(self, client_with_data):
        r = client_with_data.post("/api/actions", json={
            "action_type": "filing",
            "deadline": "次年5月31日前",
            "authority": "accountant_confirm",
        })
        assert r.status_code == 422

    def test_create_action_invalid_type(self, client_with_data):
        r = client_with_data.post("/api/actions", json={
            "action_type": "invalid_type",
            "steps": [{"step_number": 1, "description": "test", "auto_or_manual": "manual"}],
            "authority": "accountant_confirm",
        })
        assert r.status_code == 422


class TestActionsList:
    """查询 Action 列表"""

    def test_list_empty_db(self, client_with_data):
        """空库场景：种子数据尚未插入 actions 时应返回空列表"""
        # 使用未初始化的新 DB
        import os, tempfile
        from fastapi.testclient import TestClient
        from app.main import app

        with tempfile.TemporaryDirectory() as tmpdir:
            os.environ["DB_PATH"] = f"{tmpdir}/test2.db"
            os.environ["CHROMA_PATH"] = f"{tmpdir}/chroma2"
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

            with TestClient(app) as c:
                r = c.get("/api/actions")
                assert r.status_code == 200
                assert r.json()["data"] == []

    def test_list_all_actions(self, client_with_data):
        """种子数据后应有 15 条 actions"""
        r = client_with_data.get("/api/actions")
        assert r.status_code == 200
        assert r.json()["success"] is True
        assert len(r.json()["data"]) == 15

    def test_filter_by_action_type(self, client_with_data):
        r = client_with_data.get("/api/actions?action_type=filing")
        assert r.status_code == 200
        data = r.json()["data"]
        for a in data:
            assert a["action_type"] == "filing"

    def test_filter_by_rule_id(self, client_with_data):
        # 先获取所有 actions 中第一条的 trigger_rule_id
        r = client_with_data.get("/api/actions")
        actions = r.json()["data"]
        has_rule = [a for a in actions if a["trigger_rule_id"] is not None]
        if has_rule:
            rule_id = has_rule[0]["trigger_rule_id"]
            r2 = client_with_data.get(f"/api/actions?rule_id={rule_id}")
            assert r2.status_code == 200

    def test_pagination(self, client_with_data):
        r = client_with_data.get("/api/actions?limit=5&offset=0")
        assert r.status_code == 200
        assert len(r.json()["data"]) <= 5


class TestActionsDetail:
    """查询 Action 详情"""

    def test_get_action_found(self, client_with_data):
        r = client_with_data.get("/api/actions/1")
        assert r.status_code == 200
        assert r.json()["data"]["id"] == 1

    def test_get_action_not_found(self, client_with_data):
        r = client_with_data.get("/api/actions/99999")
        assert r.status_code == 404


class TestActionsForRule:
    """按规则查询 Action"""

    def test_actions_for_rule(self, client_with_data):
        r = client_with_data.get("/api/actions")
        actions = r.json()["data"]
        has_rule = [a for a in actions if a["trigger_rule_id"] is not None]
        if has_rule:
            rule_id = has_rule[0]["trigger_rule_id"]
            r2 = client_with_data.get(f"/api/actions/for-rule/{rule_id}")
            assert r2.status_code == 200
            for a in r2.json()["data"]:
                assert a["trigger_rule_id"] == rule_id

    def test_actions_for_rule_empty(self, client_with_data):
        r = client_with_data.get("/api/actions/for-rule/99999")
        assert r.status_code == 200
        assert r.json()["data"] == []


class TestActionsByType:
    """按类型分组"""

    def test_by_type(self, client_with_data):
        r = client_with_data.get("/api/actions/by-type")
        assert r.status_code == 200
        data = r.json()["data"]
        # 6 种 action_type 的 key 都存在
        expected_types = [
            "declaration_adjustment", "tax_payment", "filing",
            "notification", "account_adjustment", "compliance_fix",
        ]
        for t in expected_types:
            assert t in data


class TestActionsUpdate:
    """更新 Action"""

    def test_update_action_ok(self, client_with_data):
        r = client_with_data.put("/api/actions/1", json={"deadline": "2027-06-30"})
        assert r.status_code == 200
        assert r.json()["data"]["deadline"] == "2027-06-30"

    def test_update_action_not_found(self, client_with_data):
        r = client_with_data.put("/api/actions/99999", json={"deadline": "2027-06-30"})
        assert r.status_code == 404


class TestActionsDelete:
    """删除 Action"""

    def test_delete_action_ok(self, client_with_data):
        r = client_with_data.delete("/api/actions/15")
        assert r.status_code == 200
        # 确认已删除
        r2 = client_with_data.get("/api/actions/15")
        assert r2.status_code == 404

    def test_delete_action_not_found(self, client_with_data):
        r = client_with_data.delete("/api/actions/99999")
        assert r.status_code == 404
