"""candidate_reviewer 单元测试 — A1-A7/T1-T7/E1-E4 审核规则引擎

覆盖：
- A1-A7 公理候选审核（双模型一致/分歧/单模型/仅Kimi/仅DeepSeek）
- T1-T7 定理候选审核（计算公式/条件判断/稀有类型/免税减税/程序义务）
- E1-E4 边候选审核（applies_to/sourced_from/constrains/depends_on/relates_to）
- batch_review 批量审核
- 边界条件（空类型、未识别模型）
"""

import pytest
from app.services.candidate_reviewer import (
    review_axiom_candidate,
    review_theorem_candidate,
    review_edge,
    batch_review,
    MODEL_DUAL_CONSENSUS,
    MODEL_DUAL_DIVERGENT,
    MODEL_SINGLE,
    MODEL_KIMI_ONLY,
    MODEL_DEEPSEEK_ONLY,
)


class TestAxiomReview:
    """A1-A7 公理候选审核"""

    # ── A1: 双模型一致 + element_type 非空 → 自动通过 ──

    def test_a1_dual_consensus_with_element_type(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_DUAL_CONSENSUS,
            element_type="计税依据",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A1"
        assert "双模型一致" in result["reason"]

    # ── A2: 双模型分歧 → 必须人工审核 ──

    def test_a2_dual_divergent(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_DUAL_DIVERGENT,
            element_type="税率",
        )
        assert result["status"] == "pending_arbitration"
        assert result["rule"] == "A2"
        assert "仲裁" in result["reason"]

    # ── A3: 单模型 + L1/L2 → 自动通过 ──

    def test_a3_single_model_l1(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_SINGLE,
            element_type="纳税义务人",
            law_level="L1",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A3"

    def test_a3_single_model_l2(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_SINGLE,
            element_type="课税对象",
            law_level="L2",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A3"

    # ── A4: 单模型 + L3/L4 → 自动通过（放宽处理）──

    def test_a4_single_model_l3(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_SINGLE,
            element_type="税款征收",
            law_level="L3",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A4"

    def test_a4_single_model_l4(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_SINGLE,
            element_type="税收优惠",
            law_level="L4",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A4"

    # ── A5: Kimi only → 自动通过 ──

    def test_a5_kimi_only(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_KIMI_ONLY,
            element_type="纳税期限",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A5"

    # ── A6: DeepSeek only → 自动通过 ──

    def test_a6_deepseek_only(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_DEEPSEEK_ONLY,
            element_type="税务登记",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "A6"

    # ── A7: element_type 为空 → 人工审核 ──

    def test_a7_empty_element_type(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_DUAL_CONSENSUS,
            element_type=None,
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "A7"
        assert "element_type 为空" in result["reason"]

    def test_a7_empty_element_type_empty_string(self):
        result = review_axiom_candidate(
            extraction_model=MODEL_SINGLE,
            element_type="",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "A7"

    # ── 兜底: 未识别模型 ──

    def test_unknown_model_fallback(self):
        result = review_axiom_candidate(
            extraction_model="unknown_model",
            element_type="计税依据",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "A0"


class TestTheoremReview:
    """T1-T7 定理候选审核"""

    # ── T1/T4/T6: 自动通过类型 ──

    def test_t1_procedure_auto_approve(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="程序义务",
        )
        assert result["status"] == "auto_approved"

    def test_t4_tax_rate_auto_approve(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_DUAL_CONSENSUS,
            extension_type="税率适用",
        )
        assert result["status"] == "auto_approved"

    def test_t6_limitation_auto_approve(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_KIMI_ONLY,
            extension_type="时效规则",
        )
        assert result["status"] == "auto_approved"

    # ── T2: 计算公式 → 必须人工审核 ──

    def test_t2_calc_formula_manual_review(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_DUAL_CONSENSUS,
            extension_type="计算公式",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T2"
        assert "人工审核" in result["reason"]

    # ── T3: 条件判断 — 单模型 → 自动通过 ──

    def test_t3_condition_single_model_auto(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="条件判断",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "T3"

    def test_t3_condition_kimi_only_auto(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_KIMI_ONLY,
            extension_type="条件判断",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "T3"

    # ── T3: 条件判断 — 双模型分歧 → 人工审核 ──

    def test_t3_condition_divergent_manual(self):
        """条件判断 + 双模型分歧时走兜底规则（非 T2/T7/自动通过/条件判断单模型/免税减税）→ T0 兜底"""
        result = review_theorem_candidate(
            extraction_model=MODEL_DUAL_DIVERGENT,
            extension_type="条件判断",
        )
        # 双模型分歧时，不满足 '条件判断 + 非双模型分歧' 条件
        # 也不在自动通过集合中，也不在稀有类型中 → 兜底 T0
        assert result["rule"] == "T0"
        assert result["status"] == "pending_review"

    # ── T5: 免税/减税 → 自动通过 ──

    def test_t5_tax_exemption_auto(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="免税/减税",
        )
        assert result["status"] == "auto_approved"
        assert result["rule"] == "T5"

    # ── T7: 稀有类型 → 人工审核 ──

    def test_t7_rare_bude_kouchu(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_DUAL_CONSENSUS,
            extension_type="不得扣除",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T7"

    def test_t7_rare_shenfen_rending(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="身份认定",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T7"

    def test_t7_rare_shitong(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_KIMI_ONLY,
            extension_type="视同/推定",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T7"

    def test_t7_rare_jiuji(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="救济程序",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T7"

    def test_t7_rare_fanwei_xihua(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="范围细化",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T7"

    # ── 边界 ──

    def test_empty_extension_type(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type=None,
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T0"

    def test_unknown_extension_type(self):
        result = review_theorem_candidate(
            extraction_model=MODEL_SINGLE,
            extension_type="不存在的类型",
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "T0"


class TestEdgeReview:
    """E1-E4 边候选审核"""

    # ── E0: 端点不可解析 ──

    def test_source_unresolvable(self):
        result = review_edge(
            edge_type="applies_to",
            source_resolvable=False,
            target_resolvable=True,
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "E0"

    def test_target_unresolvable(self):
        result = review_edge(
            edge_type="sourced_from",
            source_resolvable=True,
            target_resolvable=False,
        )
        assert result["status"] == "pending_review"
        assert result["rule"] == "E0"

    # ── E1: applies_to → 自动通过 ──

    def test_e1_applies_to_auto(self):
        result = review_edge(edge_type="applies_to")
        assert result["status"] == "auto_approved"
        assert result["rule"] == "E1"

    # ── E2: sourced_from → 自动通过 ──

    def test_e2_sourced_from_auto(self):
        result = review_edge(edge_type="sourced_from")
        assert result["status"] == "auto_approved"
        assert result["rule"] == "E2"

    # ── E3: constrains → 人工审核 ──

    def test_e3_constrains_manual(self):
        result = review_edge(edge_type="constrains")
        assert result["status"] == "pending_review"
        assert result["rule"] == "E3"

    # ── E4: depends_on / relates_to → 人工审核 ──

    def test_e4_depends_on_manual(self):
        result = review_edge(edge_type="depends_on")
        assert result["status"] == "pending_review"
        assert result["rule"] == "E4"

    def test_e4_relates_to_manual(self):
        result = review_edge(edge_type="relates_to")
        assert result["status"] == "pending_review"
        assert result["rule"] == "E4"

    # ── 其他边类型 → 自动通过 ──

    def test_derives_from_auto(self):
        result = review_edge(edge_type="derives_from")
        assert result["status"] == "auto_approved"

    def test_contradicts_auto(self):
        result = review_edge(edge_type="contradicts")
        assert result["status"] == "auto_approved"

    def test_supersedes_auto(self):
        result = review_edge(edge_type="supersedes")
        assert result["status"] == "auto_approved"


class TestBatchReview:
    """批量审核"""

    def test_batch_axiom_review(self):
        candidates = [
            {"extraction_model": MODEL_DUAL_CONSENSUS, "element_type": "计税依据", "law_level": "L1"},
            {"extraction_model": MODEL_DUAL_DIVERGENT, "element_type": "税率", "law_level": "L2"},
            {"extraction_model": MODEL_SINGLE, "element_type": None, "law_level": "L3"},
        ]
        results = batch_review(candidates, "axiom")
        assert len(results) == 3
        assert results[0]["review_status"] == "auto_approved"
        assert results[0]["review_rule"] == "A1"
        assert results[1]["review_status"] == "pending_arbitration"
        assert results[1]["review_rule"] == "A2"
        assert results[2]["review_status"] == "pending_review"
        assert results[2]["review_rule"] == "A7"

    def test_batch_theorem_review(self):
        candidates = [
            {"extraction_model": MODEL_DUAL_CONSENSUS, "extension_type": "程序义务"},
            {"extraction_model": MODEL_SINGLE, "extension_type": "计算公式"},
            {"extraction_model": MODEL_DUAL_CONSENSUS, "extension_type": "不得扣除"},
        ]
        results = batch_review(candidates, "theorem")
        assert len(results) == 3
        assert results[0]["review_status"] == "auto_approved"
        assert results[1]["review_status"] == "pending_review"  # T2
        assert results[2]["review_status"] == "pending_review"  # T7

    def test_batch_edge_review(self):
        candidates = [
            {"edge_type": "applies_to"},
            {"edge_type": "constrains"},
            {"edge_type": "relates_to", "source_resolvable": False},
        ]
        results = batch_review(candidates, "edge")
        assert len(results) == 3
        assert results[0]["review_status"] == "auto_approved"   # E1
        assert results[1]["review_status"] == "pending_review"   # E3
        assert results[2]["review_status"] == "pending_review"   # E0 (unresolvable)

    def test_batch_unknown_type(self):
        results = batch_review([{}], "unknown")
        assert results[0]["review_status"] == "pending_review"
        assert results[0]["review_rule"] == "UNKNOWN"

    def test_batch_result_includes_all_fields(self):
        """批量审核结果包含必要字段"""
        candidates = [
            {"extraction_model": MODEL_DUAL_CONSENSUS, "element_type": "税款征收", "law_level": "L1"},
        ]
        results = batch_review(candidates, "axiom")
        r = results[0]
        assert "review_status" in r
        assert "review_rule" in r
        assert "review_reason" in r
        # 原始字段保留
        assert r["element_type"] == "税款征收"
