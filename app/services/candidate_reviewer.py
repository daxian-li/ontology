"""候选审核规则引擎 — A1-A7（公理）+ T1-T7（定理）+ E1-E4（边）

来源：移植自 tax-coach-eval V10 review_candidates.py
对应 V3.0 设计：§4.8.1 四态判定系统，明确引用 A1-A7/T1-T7/E1-E4

关键设计原则（来自 V10.2）：
- 没有自动拒绝规则——误杀比误放代价更大
- 拒绝仅由人工操作
- 自动通过条件明确、可追溯
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ── 提取模型类型 ──
MODEL_DUAL_CONSENSUS = "dual_model_consensus"
MODEL_DUAL_DIVERGENT = "dual_model_divergent"
MODEL_SINGLE = "single_model"
MODEL_KIMI_ONLY = "kimi_only"
MODEL_DEEPSEEK_ONLY = "deepseek_only"

# ── 定理延伸类型分类 ──
_AUTO_APPROVE_EXTENSION = {
    "程序义务",      # T1
    "税率适用",      # T4
    "免税/减税",    # T5（单模型时）
    "时效规则",      # T6
}

_MANUAL_REVIEW_EXTENSION = {
    "计算公式",      # T2 — 必须人工审核
    "条件判断",      # T3（仅双模型分歧时）
}

_RARE_EXTENSION = {
    "不得扣除",      # T7
    "范围细化",      # T7
    "身份认定",      # T7
    "视同/推定",     # T7
    "救济程序",      # T7
}


def review_axiom_candidate(
    extraction_model: str,
    element_type: Optional[str],
    law_level: Optional[str] = None,
) -> dict:
    """公理候选审核（A1-A7）。

    Args:
        extraction_model: 提取模型标识
        element_type: 18 类要素类型（非空时可通过 A1/A3-A6）
        law_level: 效力层级 L1-L4

    Returns:
        {"status": "auto_approved"|"pending_review"|"pending_arbitration",
         "rule": "A1"|...|"A7", "reason": "..."}
    """
    # A7: element_type 为空 — 由自动填充处理（目前标记为待人工）
    if not element_type:
        return {
            "status": "pending_review",
            "rule": "A7",
            "reason": "element_type 为空，需人工标注或自动关键词匹配填充",
        }

    # A1: 双模型一致 + element_type 非空 → 自动通过
    if extraction_model == MODEL_DUAL_CONSENSUS:
        return {
            "status": "auto_approved",
            "rule": "A1",
            "reason": "双模型一致 + element_type 非空",
        }

    # A2: 双模型分歧 → 必须人工审核
    if extraction_model == MODEL_DUAL_DIVERGENT:
        return {
            "status": "pending_arbitration",
            "rule": "A2",
            "reason": "双模型分歧，需人工仲裁",
        }

    # A3: 单模型 + L1/L2 → 自动通过
    if extraction_model == MODEL_SINGLE and law_level in ("L1", "L2"):
        return {
            "status": "auto_approved",
            "rule": "A3",
            "reason": f"单模型 + {law_level} 效力层级 + element_type 非空",
        }

    # A4: 单模型 + L3/L4 → 自动通过（放宽处理）
    if extraction_model == MODEL_SINGLE:
        return {
            "status": "auto_approved",
            "rule": "A4",
            "reason": "单模型 + element_type 非空",
        }

    # A5: Kimi only → 自动通过
    if extraction_model == MODEL_KIMI_ONLY:
        return {
            "status": "auto_approved",
            "rule": "A5",
            "reason": "Kimi 单模型提取 + element_type 非空",
        }

    # A6: DeepSeek only → 自动通过
    if extraction_model == MODEL_DEEPSEEK_ONLY:
        return {
            "status": "auto_approved",
            "rule": "A6",
            "reason": "DeepSeek 单模型提取 + element_type 非空",
        }

    # 兜底：不识别提取模型 → 人工审核
    return {
        "status": "pending_review",
        "rule": "A0",
        "reason": f"未识别的提取模型: {extraction_model}",
    }


def review_theorem_candidate(
    extraction_model: str,
    extension_type: Optional[str],
) -> dict:
    """定理候选审核（T1-T7）。

    Args:
        extraction_model: 提取模型标识
        extension_type: 11 种延伸类型

    Returns:
        {"status": "auto_approved"|"pending_review", "rule": "T1"|...|"T7", "reason": "..."}
    """
    if not extension_type:
        return {
            "status": "pending_review",
            "rule": "T0",
            "reason": "extension_type 为空，需人工标注",
        }

    # T2: 计算公式 → 必须人工审核（计算逻辑可能出错）
    if extension_type == "计算公式":
        return {
            "status": "pending_review",
            "rule": "T2",
            "reason": "计算公式类型必须人工审核——计算逻辑可能出错",
        }

    # T7: 稀有类型 → 人工审核
    if extension_type in _RARE_EXTENSION:
        return {
            "status": "pending_review",
            "rule": "T7",
            "reason": f"稀有延伸类型 {extension_type}，需人工确认",
        }

    # T1/T4/T6: 程序义务/税率适用/时效规则 → 自动通过
    if extension_type in _AUTO_APPROVE_EXTENSION:
        return {
            "status": "auto_approved",
            "rule": f"T{'146'[list(_AUTO_APPROVE_EXTENSION).index(extension_type)]}",
            "reason": f"{extension_type} 类型自动通过",
        }

    # T3: 条件判断 + 单模型 → 自动通过
    if extension_type == "条件判断" and extraction_model != MODEL_DUAL_DIVERGENT:
        return {
            "status": "auto_approved",
            "rule": "T3",
            "reason": "条件判断 + 非双模型分歧",
        }

    # T5: 免税/减税 + 单模型 → 自动通过
    if extension_type == "免税/减税":
        return {
            "status": "auto_approved",
            "rule": "T5",
            "reason": "免税/减税类型自动通过",
        }

    # 兜底
    return {
        "status": "pending_review",
        "rule": "T0",
        "reason": f"未匹配审核规则的延伸类型: {extension_type}",
    }


def review_edge(
    edge_type: str,
    source_resolvable: bool = True,
    target_resolvable: bool = True,
) -> dict:
    """边候选审核（E1-E4）。

    Args:
        edge_type: 边类型
        source_resolvable: 源端点是否可解析
        target_resolvable: 目标端点是否可解析

    Returns:
        {"status": "auto_approved"|"pending_review", "rule": "E1"|...|"E4", "reason": "..."}
    """
    # 端点不可解析的边一律人工审核
    if not source_resolvable or not target_resolvable:
        return {
            "status": "pending_review",
            "rule": "E0",
            "reason": "端点不可解析，需人工确认",
        }

    # E1: applies_to → 自动通过
    if edge_type == "applies_to":
        return {
            "status": "auto_approved",
            "rule": "E1",
            "reason": "applies_to 边自动通过",
        }

    # E2: sourced_from + 端点可解析 → 自动通过
    if edge_type == "sourced_from":
        return {
            "status": "auto_approved",
            "rule": "E2",
            "reason": "sourced_from + 端点可解析",
        }

    # E3: constrains → 人工审核（约束关系需要领域知识确认）
    if edge_type == "constrains":
        return {
            "status": "pending_review",
            "rule": "E3",
            "reason": "constrains 约束边需人工确认",
        }

    # E4: depends_on / relates_to → 人工审核
    if edge_type in ("depends_on", "relates_to"):
        return {
            "status": "pending_review",
            "rule": "E4",
            "reason": f"{edge_type} 边需人工确认",
        }

    # derives_from / contradicts / supersedes → 自动通过（AI 辅助判断）
    return {
        "status": "auto_approved",
        "rule": "E0",
        "reason": f"{edge_type} 边自动通过",
    }


def batch_review(
    candidates: list[dict],
    candidate_type: str = "axiom",
) -> list[dict]:
    """批量审核候选。

    Args:
        candidates: 候选列表，每条含字段见具体审核函数
        candidate_type: "axiom" | "theorem" | "edge"

    Returns:
        带审核结果的候选列表
    """
    results = []
    for c in candidates:
        if candidate_type == "axiom":
            result = review_axiom_candidate(
                extraction_model=c.get("extraction_model", MODEL_SINGLE),
                element_type=c.get("element_type"),
                law_level=c.get("law_level"),
            )
        elif candidate_type == "theorem":
            result = review_theorem_candidate(
                extraction_model=c.get("extraction_model", MODEL_SINGLE),
                extension_type=c.get("extension_type"),
            )
        elif candidate_type == "edge":
            result = review_edge(
                edge_type=c.get("edge_type", "relates_to"),
                source_resolvable=c.get("source_resolvable", True),
                target_resolvable=c.get("target_resolvable", True),
            )
        else:
            result = {"status": "pending_review", "rule": "UNKNOWN", "reason": f"未知候选类型: {candidate_type}"}

        c["review_status"] = result["status"]
        c["review_rule"] = result["rule"]
        c["review_reason"] = result["reason"]
        results.append(c)

    auto_count = sum(1 for r in results if r["review_status"] == "auto_approved")
    pending_count = sum(1 for r in results if r["review_status"] in ("pending_review", "pending_arbitration"))
    logger.info(
        "Batch review %s: %d auto-approved, %d pending, %d total",
        candidate_type, auto_count, pending_count, len(results),
    )
    return results
