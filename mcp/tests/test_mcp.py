"""MCP 纯内存单元测试 — 无外部依赖（不调用 Kimi API）。"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from mcp.checklist import build_checklist, _extract_step_section, _parse_checklist, _load_review_doc
from mcp.context import build_context, _get_step_context, _extract_type
from mcp.cross_check import _get_system_prompt, _build_user_prompt, _parse_report
from mcp.patterns import _read_reports


class TestChecklist:
    """R1: build_checklist — 审查清单构建"""

    def test_load_review_doc(self):
        doc = _load_review_doc()
        assert "Step 0" in doc
        assert "Step 7" in doc
        assert "五维模型" in doc

    def test_extract_step_0(self):
        doc = _load_review_doc()
        section = _extract_step_section(doc, 0)
        assert "产品专家视角" in section
        assert "项目总监视角" in section
        assert "刚性约束" in section

    def test_extract_step_4(self):
        doc = _load_review_doc()
        section = _extract_step_section(doc, 4)
        assert "验收标准" in section
        assert "import依赖" in section

    def test_build_checklist_step0_fullstack(self):
        result = build_checklist(0, ["整体方案.md", "总体规划.md"])
        assert result["step"] == 0
        assert result["step_label"] == "项目定义层"
        assert result["review_type"] == "文档审查"
        assert result["total_items"] == 33
        assert result["p0_count"] >= 2
        assert len(result["checklist"]) == 33

    def test_build_checklist_step4(self):
        result = build_checklist(4, ["任务拆解.md"])
        assert result["step"] == 4
        assert result["total_items"] >= 20

    def test_build_checklist_step5_is_code_review(self):
        result = build_checklist(5, ["app/main.py"])
        assert result["review_type"] == "代码审查"

    def test_build_checklist_step6_is_code_review(self):
        result = build_checklist(6, ["tests/test_x.py"])
        assert result["review_type"] == "代码审查"

    def test_checklist_ids_unique(self):
        result = build_checklist(1, ["需求文档.md"])
        ids = [item["id"] for item in result["checklist"]]
        assert len(ids) == len(set(ids)), f"重复 ID: {ids}"

    def test_checklist_weights_valid(self):
        for step in range(0, 8):
            result = build_checklist(step, ["dummy.md"])
            for item in result["checklist"]:
                assert item["weight"] in ("P0", "P1", "P2"), f"无效权重: {item['weight']}"


class TestContext:
    """R2: build_context — 项目上下文生成"""

    def test_get_step_context(self):
        ctx = _get_step_context(0)
        assert ctx["step_name"] == "项目定义层"
        assert "第 0" in ctx["position"]

        ctx4 = _get_step_context(4)
        assert ctx4["step_name"] == "拆分任务层"

    def test_extract_type(self):
        assert "FULLSTACK" in _extract_type("> TYPE=FULLSTACK\n")
        assert "DOCS" in _extract_type("> TYPE=DOCS\n")
        assert _extract_type("no type") == "FULLSTACK"

    def test_build_context_returns_keys(self):
        result = build_context(0, ".")
        assert "project_summary" in result
        assert "step_context" in result
        assert "upstream_summary" in result
        assert "project_type" in result
        assert "key_documents" in result
        assert result["project_type"] == "FULLSTACK"

    def test_build_context_step0_no_upstream(self):
        result = build_context(0, ".")
        assert "项目起点" in result["upstream_summary"]

    def test_build_context_has_key_docs(self):
        result = build_context(1, ".")
        assert len(result["key_documents"]) >= 1
        roles = [d["role"] for d in result["key_documents"]]
        assert "项目宪法" in roles


class TestCrossCheck:
    """R3: cross_check — 审查流水线（本地逻辑，不调 Kimi）"""

    def test_get_system_prompt_step0_dual_perspective(self):
        ctx = build_context(0, ".")
        prompt = _get_system_prompt(0, ctx, "FULLSTACK")
        assert "产品专家" in prompt
        assert "项目总监" in prompt

    def test_get_system_prompt_step1_analyst(self):
        ctx = build_context(1, ".")
        prompt = _get_system_prompt(1, ctx, "FULLSTACK")
        assert "需求分析师" in prompt

    def test_get_system_prompt_step5_coder(self):
        ctx = build_context(5, ".")
        prompt = _get_system_prompt(5, ctx, "FULLSTACK")
        assert "代码审查员" in prompt

    def test_get_system_prompt_step7_sre(self):
        ctx = build_context(7, ".")
        prompt = _get_system_prompt(7, ctx, "FULLSTACK")
        assert "SRE" in prompt

    def test_build_user_prompt_includes_checklist(self):
        checklist = build_checklist(4, ["任务拆解.md"])
        user_prompt = _build_user_prompt(
            4, checklist,
            {"任务拆解.md": "# 任务拆解\n\n- 任务1\n- 任务2"},
            {"需求文档.md": "# 需求\n\nR1-R4"}
        )
        assert "任务拆解.md" in user_prompt
        assert "R1-R4" in user_prompt
        assert "审查清单" in user_prompt

    def test_parse_report_extracts_counts(self):
        raw = """
        三、新增问题清单
        [P0] 关键问题1
        [P1] 一般问题1
        [P1] 一般问题2
        [P2] 建议1
        """
        sections = _parse_report(raw)
        verdict = sections["5_收敛判定"]
        assert verdict["p0_count"] >= 1
        assert verdict["p1_count"] >= 2
        assert verdict["p2_count"] >= 1


class TestPatterns:
    """R4: extract_patterns — 模式提炼（本地逻辑，不调 Kimi）"""

    def test_read_reports_nonexistent(self):
        result = _read_reports(["nonexistent.md"])
        assert "文件不存在" in result["nonexistent.md"]

    def test_read_reports_empty(self):
        result = _read_reports([])
        assert len(result) == 0
