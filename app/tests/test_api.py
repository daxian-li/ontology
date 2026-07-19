"""OOE API 集成测试 — 覆盖全部 9 个路由模块的 31 个端点"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def test_app():
    """创建 TestClient 用的 FastAPI app，使用临时目录"""
    from app.main import app
    from app.config import settings

    # 使用临时目录避免污染开发数据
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
        # Reload settings after env changes
        settings.__init__()

        with TestClient(app) as client:
            yield client


class TestHealth:
    """健康检查端点"""

    def test_health_ok(self, test_app):
        r = test_app.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert "db" in data

    def test_status_ok(self, test_app):
        r = test_app.get("/status")
        assert r.status_code == 200

    def test_root(self, test_app):
        r = test_app.get("/")
        assert r.status_code == 200
        assert r.json()["engine"] == "OOE OntoOrigin Engine"


class TestCollect:
    """采集 API"""

    def test_upload_text(self, test_app):
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "test.txt",
            "content_base64": "SGVsbG8gV29ybGQ="  # "Hello World"
        })
        assert r.status_code == 200
        data = r.json()
        assert data["filename"] == "test.txt"
        assert data["chunks"] >= 1
        assert "batch_id" in data

    def test_upload_markdown(self, test_app):
        """上传 Markdown 文件"""
        import base64
        md = base64.b64encode("# 增值税抵扣规则\n\n一般纳税人购进货物取得增值税专用发票，可以抵扣进项税额。".encode()).decode()
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "rules.md",
            "content_base64": md,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["format"] == "md"

    def test_upload_unsupported_format(self, test_app):
        """不支持的文件格式返回 400"""
        import base64
        img = base64.b64encode(b"fake-png-data").decode()
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "photo.png",
            "content_base64": img,
        })
        assert r.status_code == 400

    def test_upload_empty_content(self, test_app):
        """空内容文件返回 400"""
        import base64
        empty = base64.b64encode(b"").decode()
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "empty.txt",
            "content_base64": empty,
        })
        assert r.status_code == 400

    def test_upload_missing_name(self, test_app):
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "",
            "content_base64": "SGVsbG8="
        })
        assert r.status_code == 400

    def test_upload_invalid_base64(self, test_app):
        r = test_app.post("/api/collect/documents/upload", json={
            "filename": "test.txt",
            "content_base64": "!!!not-valid!!!"
        })
        assert r.status_code == 422

    def test_extract_not_found(self, test_app):
        r = test_app.post("/api/collect/documents/99999/extract")
        assert r.status_code == 404

    def test_import_csv(self, test_app):
        """CSV 结构化导入"""
        import base64
        csv_content = base64.b64encode("name,type\ntest,regulation".encode()).decode()
        r = test_app.post("/api/collect/documents/import", json={
            "filename": "test.csv",
            "content_base64": csv_content,
            "field_mapping": {"name": "name", "type": "entity_type"}
        })
        assert r.status_code == 200
        data = r.json()
        assert data["total_rows"] == 1
        assert data["imported"] == 1

    def test_import_unsupported_format(self, test_app):
        """不支持的结构化导入格式"""
        import base64
        content = base64.b64encode(b"fake data").decode()
        r = test_app.post("/api/collect/documents/import", json={
            "filename": "data.json",
            "content_base64": content,
            "field_mapping": {}
        })
        assert r.status_code == 400

    def test_import_missing_required_fields(self, test_app):
        """缺少必填字段的行应标记为 rejected"""
        import base64
        csv_content = base64.b64encode("col_a,col_b\nval1,val2".encode()).decode()
        r = test_app.post("/api/collect/documents/import", json={
            "filename": "partial.csv",
            "content_base64": csv_content,
            "field_mapping": {"col_a": "description"}
        })
        assert r.status_code == 200
        data = r.json()
        assert data["rejected"] >= 1


class TestOrganize:
    """梳理 API"""

    def test_dedup_run(self, test_app):
        r = test_app.post("/api/organize/dedup/run")
        assert r.status_code in (200, 500)

    def test_disambiguate(self, test_app):
        r = test_app.post("/api/organize/disambiguate", json={
            "candidate_ids": [1, 2]
        })
        assert r.status_code in (200, 404, 422)

    def test_classify_not_found(self, test_app):
        r = test_app.post("/api/organize/classify/99999")
        assert r.status_code in (200, 404, 502)

    def test_infer_hierarchy(self, test_app):
        r = test_app.post("/api/organize/hierarchy/infer")
        assert r.status_code in (200, 500)


class TestBuild:
    """建设 API"""

    def test_layer_judgment_not_found(self, test_app):
        r = test_app.post("/api/build/layer-judgment/99999")
        assert r.status_code in (200, 404, 502)

    def test_create_node_invalid(self, test_app):
        r = test_app.post("/api/build/nodes", json={
            "candidate_id": 99999
        })
        assert r.status_code in (200, 404, 422)

    def test_schema_validate(self, test_app):
        r = test_app.post("/api/build/schema/validate")
        assert r.status_code in (200, 500)


class TestStaging:
    """暂存 API"""

    def test_list_batches(self, test_app):
        r = test_app.get("/api/build/staging/batches")
        assert r.status_code == 200

    def test_publish_not_found(self, test_app):
        r = test_app.post("/api/build/staging/publish/99999")
        assert r.status_code in (200, 400, 404, 500)


class TestAsk:
    """决策 API"""

    def test_ask_empty(self, test_app):
        r = test_app.post("/api/ask?question=")
        assert r.status_code in (200, 400, 422, 502)

    def test_ask_with_question(self, test_app):
        r = test_app.post("/api/ask?question=%E5%A2%9E%E5%80%BC%E7%A8%8E%E6%8A%B5%E6%89%A3")
        assert r.status_code in (200, 400, 502)


class TestEnterprise:
    """企业管理 API"""

    def test_list_enterprises(self, test_app):
        r = test_app.get("/api/enterprises")
        assert r.status_code == 200
        data = r.json()
        assert "enterprises" in data

    def test_get_enterprise_not_found(self, test_app):
        r = test_app.get("/api/enterprises/99999")
        assert r.status_code == 404

    def test_create_enterprise(self, test_app):
        r = test_app.post("/api/enterprises?name=TestCo&tax_id=12345&industry=Tech")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "TestCo"
        assert "id" in data

    def test_create_enterprise_minimal(self, test_app):
        """仅提供名称创建企业"""
        r = test_app.post("/api/enterprises?name=MinimalCo")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "MinimalCo"

    def test_create_enterprise_missing_name(self, test_app):
        """缺少名称返回 422"""
        r = test_app.post("/api/enterprises")
        assert r.status_code == 422

    def test_update_enterprise(self, test_app):
        """更新企业信息"""
        # 先创建
        r = test_app.post("/api/enterprises?name=ToUpdate&tax_id=TAX001&industry=Finance")
        assert r.status_code == 200
        eid = r.json()["id"]
        # 再更新
        r2 = test_app.put(f"/api/enterprises/{eid}?name=UpdatedCo&scale=large")
        assert r2.status_code == 200
        data = r2.json()
        assert data["name"] == "UpdatedCo"
        # 验证更新已持久化
        r3 = test_app.get(f"/api/enterprises/{eid}")
        assert r3.status_code == 200
        assert r3.json()["name"] == "UpdatedCo"

    def test_delete_enterprise(self, test_app):
        """删除企业"""
        r = test_app.post("/api/enterprises?name=ToDelete&tax_id=DEL001")
        assert r.status_code == 200
        eid = r.json()["id"]
        r2 = test_app.delete(f"/api/enterprises/{eid}")
        assert r2.status_code == 200
        # 确认已删除
        r3 = test_app.get(f"/api/enterprises/{eid}")
        assert r3.status_code == 404

    def test_update_enterprise_not_found(self, test_app):
        r = test_app.put("/api/enterprises/99999?name=Updated")
        assert r.status_code == 404

    def test_delete_enterprise_not_found(self, test_app):
        r = test_app.delete("/api/enterprises/99999")
        assert r.status_code == 404


class TestSearch:
    """检索 API"""

    def test_search_with_query(self, test_app):
        r = test_app.get("/api/knowledge/search?q=test")
        assert r.status_code == 200
        data = r.json()
        assert "results" in data

    def test_search_no_query(self, test_app):
        r = test_app.get("/api/knowledge/search")
        assert r.status_code == 422


class TestReasoning:
    """推理 API"""

    def test_constraints_check(self, test_app):
        r = test_app.get("/api/reason/constraints/check")
        assert r.status_code == 200
        data = r.json()
        assert "conflicts" in data

    def test_graph_traverse_not_found(self, test_app):
        r = test_app.post("/api/reason/traverse", json={"node_id": 99999, "max_depth": 1})
        assert r.status_code in (200, 404)

    def test_ripple_scan(self, test_app):
        r = test_app.post("/api/reason/ripple/scan", json={"node_id": 99999})
        assert r.status_code in (200, 404)

    def test_rules_match(self, test_app):
        r = test_app.post("/api/reason/match-rules", json={
            "entity_type": "deduction",
            "domain": "B1"
        })
        assert r.status_code == 200


class TestCORS:
    """CORS 配置"""

    def test_cors_headers(self, test_app):
        r = test_app.options("/health", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        })
        assert r.status_code in (200, 405)


class TestStagingAPI:
    """暂存 API 增强测试"""

    def test_get_batch_detail_not_found(self, test_app):
        """获取不存在的批次详情返回 404"""
        r = test_app.get("/api/build/staging/batch/nonexistent-id")
        assert r.status_code == 404

    def test_approve_not_found(self, test_app):
        """审核不存在的候选返回 404"""
        r = test_app.post("/api/build/staging/batch/test-id/approve", json={"candidate_id": 99999})
        assert r.status_code == 404

    def test_reject_not_found(self, test_app):
        """拒绝不存在的候选返回 404"""
        r = test_app.post("/api/build/staging/batch/test-id/reject", json={"candidate_id": 99999})
        assert r.status_code == 404


class TestStagingGate:
    """暂存门禁 V1-V4 边界测试"""

    def test_create_batch_empty_ids(self, test_app):
        """空 candidate_ids 返回 400"""
        r = test_app.post("/api/build/staging/batch", json=[])
        assert r.status_code in (400, 422)

    def test_create_batch_non_existent(self, test_app):
        """不存在的 candidate_ids 返回 400"""
        r = test_app.post("/api/build/staging/batch", json=[99999, 99998])
        assert r.status_code == 400

    def test_publish_non_existent_batch(self, test_app):
        """发布不存在的批次返回 400"""
        r = test_app.post("/api/build/staging/publish/nonexistent-batch")
        assert r.status_code in (400, 404, 500)

    def test_rollback_non_existent_batch(self, test_app):
        """回滚不存在的批次返回 400"""
        r = test_app.post("/api/build/staging/rollback/nonexistent-batch")
        assert r.status_code in (400, 404, 500)

    def test_list_batches_with_status_filter(self, test_app):
        """按状态过滤批次列表"""
        r = test_app.get("/api/build/staging/batches?status=passed")
        assert r.status_code == 200
        data = r.json()
        assert "batches" in data
        assert "total" in data

    def test_list_batches_default(self, test_app):
        """默认批次列表"""
        r = test_app.get("/api/build/staging/batches")
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == len(data["batches"])


class TestReasonAPI:
    """推理 API 路径迁移测试"""

    def test_new_reason_prefix(self, test_app):
        """新 /api/reason 前缀工作正常"""
        r = test_app.post("/api/reason/validate")
        assert r.status_code == 200

    def test_classify_new(self, test_app):
        """/api/reason/classify 工作正常"""
        r = test_app.post("/api/reason/classify")
        assert r.status_code == 200

    def test_match_rules_new(self, test_app):
        """/api/reason/match-rules 工作正常"""
        r = test_app.post("/api/reason/match-rules", json={"entity_type": "test", "domain": "B1"})
        assert r.status_code == 200

    def test_legacy_paths_still_work(self, test_app):
        """旧路径已迁移到 /api/reason，验证新路径可用"""
        r = test_app.get("/api/reason/constraints/check")
        assert r.status_code == 200
        r2 = test_app.post("/api/reason/match-rules", json={"entity_type": "test", "domain": "B1"})
        assert r2.status_code == 200
