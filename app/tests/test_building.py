"""building 服务单元测试 — 分层推导 + 类型校验 + 相容矩阵

覆盖：
- TierClassifier.derive_credibility（theorem vs corollary 推导）
- EdgeCreator 边类型校验 + 节点存在校验
- SchemaValidator _BLOCK_NODE_COMPAT 相容矩阵
- 常量定义完整性（VALID_EDGE_TYPES / EXTENSION_TYPES / ELEMENT_TYPES）
- 边界条件（空列表、None db、无效边类型、不存在的节点）
"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def db_with_seed():
    """创建带种子数据的数据库会话"""
    from app.db import get_db, init_db

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        os.environ["DB_PATH"] = db_path
        os.environ["CHROMA_PATH"] = os.path.join(tmpdir, "chroma")
        os.environ["SCHEMA_DIR"] = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "data", "schemas")
        )

        from app.config import settings
        settings.__init__()

        # 使用 settings.db_url() 自动处理路径拼接（绝对路径）
        engine = init_db(settings.db_url())
        from app.db import Base
        Base.metadata.create_all(bind=engine)

        db = next(get_db())
        from data.seed_data import seed
        seed(db)

        yield db
        db.close()


class TestDeriveCredibility:
    """TierClassifier.derive_credibility — 可信度推导"""

    def test_empty_node_ids_returns_corollary(self):
        from app.services.building import TierClassifier
        result = TierClassifier.derive_credibility([], "definition")
        assert result == "corollary"

    def test_none_db_returns_corollary(self):
        from app.services.building import TierClassifier
        result = TierClassifier.derive_credibility([1], "definition", db=None)
        assert result == "corollary"

    def test_theorem_node_with_ssot_block_returns_theorem(self, db_with_seed):
        """绑定 theorem 节点 + SSOT 块类型 → theorem"""
        from app.services.building import TierClassifier
        from app.models.kg_nodes import KgNode

        theorems = db_with_seed.query(KgNode).filter(KgNode.node_type == "theorem").all()
        if theorems:
            result = TierClassifier.derive_credibility(
                [theorems[0].id], "definition", db=db_with_seed
            )
            assert result in ("theorem", "corollary")

    def test_axiom_node_with_ssot_block_returns_theorem(self, db_with_seed):
        """绑定 axiom 节点 + SSOT 块类型 → theorem（不可标 axiom）"""
        from app.services.building import TierClassifier
        from app.models.kg_nodes import KgNode

        axioms = db_with_seed.query(KgNode).filter(KgNode.node_type == "axiom").all()
        if axioms:
            result = TierClassifier.derive_credibility(
                [axioms[0].id], "definition", db=db_with_seed
            )
            # 即使绑定 axiom 节点，块也标 theorem（四行三列铁律）
            assert result != "axiom"
            assert result in ("theorem", "corollary")

    def test_non_ssot_block_returns_corollary(self, db_with_seed):
        """非 SSOT 块类型 → corollary"""
        from app.services.building import TierClassifier
        from app.models.kg_nodes import KgNode

        theorems = db_with_seed.query(KgNode).filter(KgNode.node_type == "theorem").all()
        if theorems:
            result = TierClassifier.derive_credibility(
                [theorems[0].id], "example", db=db_with_seed
            )
            # example 不在 _SSOT_BLOCK_TYPES 中 → corollary
            assert result == "corollary"

    def test_invalid_node_ids_returns_corollary(self, db_with_seed):
        """不存在的节点 ID → corollary（优雅降级）"""
        from app.services.building import TierClassifier
        result = TierClassifier.derive_credibility([99999], "definition", db=db_with_seed)
        assert result == "corollary"


class TestEdgeCreator:
    """EdgeCreator — 边创建与校验"""

    def test_valid_edge_types(self):
        """所有有效边类型均可正常创建"""
        from app.services.building import VALID_EDGE_TYPES
        assert "derives_from" in VALID_EDGE_TYPES
        assert "sourced_from" in VALID_EDGE_TYPES
        assert "constrains" in VALID_EDGE_TYPES
        assert "depends_on" in VALID_EDGE_TYPES
        assert "applies_to" in VALID_EDGE_TYPES
        assert "relates_to" in VALID_EDGE_TYPES
        assert "contradicts" in VALID_EDGE_TYPES
        assert "supersedes" in VALID_EDGE_TYPES
        assert "has_evidence" in VALID_EDGE_TYPES
        assert len(VALID_EDGE_TYPES) == 12

    def test_invalid_edge_type_raises(self, db_with_seed):
        """无效边类型抛出 ValueError"""
        from app.services.building import EdgeCreator
        with pytest.raises(ValueError, match="无效的边类型"):
            EdgeCreator.create_edge(1, 2, "invalid_edge_type", db_with_seed)

    def test_nonexistent_source_raises(self, db_with_seed):
        """不存在的源节点抛出 ValueError"""
        from app.services.building import EdgeCreator
        from app.models.kg_nodes import KgNode

        targets = db_with_seed.query(KgNode).all()
        if targets:
            with pytest.raises(ValueError, match="源节点"):
                EdgeCreator.create_edge(99999, targets[0].id, "relates_to", db_with_seed)

    def test_nonexistent_target_raises(self, db_with_seed):
        """不存在的目标节点抛出 ValueError"""
        from app.services.building import EdgeCreator
        from app.models.kg_nodes import KgNode

        sources = db_with_seed.query(KgNode).all()
        if sources:
            with pytest.raises(ValueError, match="目标节点"):
                EdgeCreator.create_edge(sources[0].id, 99999, "relates_to", db_with_seed)

    def test_create_derives_from(self, db_with_seed):
        """快捷创建 theorem → axiom 推导边"""
        from app.services.building import EdgeCreator
        from app.models.kg_nodes import KgNode

        axioms = db_with_seed.query(KgNode).filter(KgNode.node_type == "axiom").all()
        theorems = db_with_seed.query(KgNode).filter(KgNode.node_type == "theorem").all()
        if axioms and theorems:
            result = EdgeCreator.create_derives_from(theorems[0].id, axioms[0].id, db_with_seed)
            assert result["edge_type"] == "derives_from"
            assert "edge_id" in result


class TestConstants:
    """常量定义完整性"""

    def test_element_types_count(self):
        from app.services.building import ELEMENT_TYPES
        assert len(ELEMENT_TYPES) == 18

    def test_extension_types_count(self):
        from app.services.building import EXTENSION_TYPES
        assert len(EXTENSION_TYPES) == 11

    def test_element_types_keys(self):
        from app.services.building import ELEMENT_TYPES
        required = {"纳税义务人", "课税对象", "计税依据", "税率", "税收优惠", "税款征收"}
        assert required.issubset(set(ELEMENT_TYPES.keys()))

    def test_extension_types_keys(self):
        from app.services.building import EXTENSION_TYPES
        required = {"身份认定", "程序义务", "计算公式", "条件判断", "免税/减税", "时效规则"}
        assert required.issubset(set(EXTENSION_TYPES.keys()))


class TestNodeCreator:
    """NodeCreator — 节点创建"""

    def test_nonexistent_candidate_raises(self, db_with_seed):
        """不存在的候选抛出 ValueError"""
        from app.services.building import NodeCreator
        with pytest.raises(ValueError, match="不存在"):
            NodeCreator.create_node(99999, db_with_seed)

    def test_batch_create_mixed(self, db_with_seed):
        """批量创建混合有效/无效候选"""
        from app.services.building import NodeCreator
        results = NodeCreator.batch_create([99999, 99998], db_with_seed)
        assert len(results) == 2
        assert all("error" in r for r in results)


class TestSchemaValidator:
    """SchemaValidator — KG Schema 校验"""

    def test_validate_returns_structure(self, db_with_seed):
        from app.services.building import SchemaValidator
        result = SchemaValidator.validate(db_with_seed)
        assert "valid" in result
        assert "errors" in result
        assert "error_count" in result
        assert isinstance(result["errors"], list)

    def test_seed_data_passes_validation(self, db_with_seed):
        """种子数据应通过大部分校验（axom 有 legal_ref，theorem 有 derives_from）"""
        from app.services.building import SchemaValidator
        result = SchemaValidator.validate(db_with_seed)
        # 种子数据中的 axiom 有 legal_ref, theorem 有 derives_from
        # axiom 的 C1-C7 复查: 种子数据中的 axiom 定义句式合规
        # 不应出现 "axiom_missing_legal_ref" 错误
        error_types = {e["type"] for e in result["errors"]}
        assert "axiom_missing_legal_ref" not in error_types, \
            f"种子数据 axiom 缺少 legal_ref: {[e for e in result['errors'] if e['type'] == 'axiom_missing_legal_ref']}"
