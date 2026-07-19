"""ABox 管线端到端测试 — 验证完整证据链可追溯"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client_with_seed():
    """创建含种子数据（含 V1.1）的 TestClient"""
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
            from app.db import SessionLocal
            from data.seed_data import seed
            db = SessionLocal()
            try:
                seed(db)
            finally:
                db.close()
            yield client


class TestAboxPipeline:
    """ABox 管线端到端验证"""

    def test_regulation_nodes_exist(self, client_with_seed):
        """TBox regulation 节点已创建"""
        r = client_with_seed.get("/status")
        assert r.status_code == 200
        # 验证 regulation 类型节点存在（通过搜索或遍历）
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        db = SessionLocal()
        try:
            count = db.query(KgNode).filter(KgNode.node_type == "regulation").count()
            assert count >= 6, f"Expected >= 6 regulations, got {count}"
        finally:
            db.close()

    def test_tax_type_nodes_exist(self, client_with_seed):
        """TBox tax_type 节点已创建"""
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        db = SessionLocal()
        try:
            count = db.query(KgNode).filter(KgNode.node_type == "tax_type").count()
            assert count >= 5, f"Expected >= 5 tax_types, got {count}"
        finally:
            db.close()

    def test_scenario_nodes_exist(self, client_with_seed):
        """TBox scenario 节点已创建"""
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        db = SessionLocal()
        try:
            count = db.query(KgNode).filter(KgNode.node_type == "scenario").count()
            assert count >= 6, f"Expected >= 6 scenarios, got {count}"
        finally:
            db.close()

    def test_risk_nodes_exist(self, client_with_seed):
        """TBox risk 节点已创建"""
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        db = SessionLocal()
        try:
            count = db.query(KgNode).filter(KgNode.node_type == "risk").count()
            assert count >= 6, f"Expected >= 6 risks, got {count}"
        finally:
            db.close()

    def test_sourced_from_edges_exist(self, client_with_seed):
        """Graph sourced_from 边已创建"""
        from app.db import SessionLocal
        from app.models.kg_edges import KgEdge
        db = SessionLocal()
        try:
            count = db.query(KgEdge).filter(KgEdge.edge_type == "sourced_from").count()
            assert count >= 6, f"Expected >= 6 sourced_from edges, got {count}"
        finally:
            db.close()

    def test_actions_exist_and_linked(self, client_with_seed):
        """Actions 已创建且与规则关联"""
        from app.db import SessionLocal
        from app.models.actions import Action
        db = SessionLocal()
        try:
            actions = db.query(Action).all()
            assert len(actions) == 15, f"Expected 15 actions, got {len(actions)}"

            # 验证 6 种 action_type 全覆盖
            types = set(a.action_type for a in actions)
            expected = {
                "declaration_adjustment", "tax_payment", "filing",
                "notification", "account_adjustment", "compliance_fix",
            }
            missing = expected - types
            assert not missing, f"Missing action types: {missing}"

            # 验证至少 60% 的 actions 有 trigger_rule_id
            with_rule = [a for a in actions if a.trigger_rule_id is not None]
            assert len(with_rule) >= 9, f"Expected >= 9 actions with rule link, got {len(with_rule)}"

            # 验证所有 actions 都有 steps
            for a in actions:
                assert a.steps is not None, f"Action {a.id} missing steps"
                assert a.authority is not None, f"Action {a.id} missing authority"
        finally:
            db.close()

    def test_node_type_distribution(self, client_with_seed):
        """验证所有 6 种 node_type 都有实例"""
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        from sqlalchemy import func
        db = SessionLocal()
        try:
            result = db.query(KgNode.node_type, func.count(KgNode.id)).group_by(KgNode.node_type).all()
            type_counts = {t: c for t, c in result}
            expected_types = ["axiom", "theorem", "regulation", "tax_type", "scenario", "risk"]
            for t in expected_types:
                assert t in type_counts, f"node_type '{t}' not found in kg_nodes"
                assert type_counts[t] > 0, f"node_type '{t}' has 0 instances"
        finally:
            db.close()

    def test_evidence_chain_traceable(self, client_with_seed):
        """证据链可追溯：axiom → regulation via sourced_from"""
        from app.db import SessionLocal
        from app.models.kg_nodes import KgNode
        from app.models.kg_edges import KgEdge
        db = SessionLocal()
        try:
            # 找一条 sourced_from 边: axiom → regulation
            edge = db.query(KgEdge).filter(KgEdge.edge_type == "sourced_from").first()
            assert edge is not None, "No sourced_from edge found"

            src = db.query(KgNode).filter(KgNode.id == edge.source_id).first()
            tgt = db.query(KgNode).filter(KgNode.id == edge.target_id).first()
            assert src is not None
            assert tgt is not None
            # sourced_from 从 axiom 指向 regulation
            assert src.node_type in ("axiom", "theorem"), f"Source should be axiom/theorem, got {src.node_type}"
        finally:
            db.close()
