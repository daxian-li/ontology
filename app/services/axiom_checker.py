"""C1-C7 公理程序化检查 — 实现 R2 "公理仅来自法律" 的确定性判断

来源：移植自 tax-coach-eval V10 web/mermaid_parser.py is_axiom()
哲学：不用 LLM 猜，用正则+关键词做确定性判断。
      7 项全通过 → 进入 LLM 分层判断
      任意不通过 → 自动降级为 theorem
"""

import re
from typing import Optional

# ── 定义句式检测 ──

_DEF_MARKER = re.compile(r'(?:，?\s*是指|，?\s*指|，?\s*为|，?\s*系|，?\s*即)')


def _split_definition(content: str) -> tuple[str, str]:
    m = _DEF_MARKER.search(content)
    if m:
        return content[:m.start()], content[m.end():]
    return content, ''


# ── 条件词（C2 用）──
# 在定义上下文中，只有真正的条件模式才算（"应当支付"在定义句中是描述性的）
_ALWAYS_CONDITIONAL = re.compile(
    r'应当依照|应当依|应当按|应当向|应当由'
    r'|按.计算|依照.{0,8}执行|由.{0,8}征收'
    r'|可以|限于|不得|允许|必须|不高于|不低于'
)
_STRICT_CONDITIONAL = re.compile(
    r'应当依照|应当依|按.计算|依照.{0,8}执行|由.{0,8}征收'
    r'|可以|应当|应于|限于|不得|允许|必须|不超过|不高于|不低于'
)

# ── 行政程序词（C3 用）──
_ALWAYS_PROCEDURE = re.compile(r'备案|留存|报送|办理|主管税务机关')
_STRICT_PROCEDURE = re.compile(r'备案|留存|提交|报送|办理|主管税务机关')

# ── 案例稽查词（C4 用）──
_CASE_WORDS = re.compile(r'违规|案例|补罚|稽查|处罚')

# ── 并列连接词（C5 用）──
_CONJUNCTION_RE = re.compile(r'(?<!共)[和及与/]|[、]{1,}')

# ── 临时性词（C6 用）──
_TEMPORARY_WORDS = re.compile(r'执行至|试点|过渡期|暂行')

# ── 非基础条款模式（C7 用）──
_NON_FUNDAMENTAL_RE = re.compile(
    r'对[^，。；]*企业|仅限.*行业|负面清单|排除项'
    r'|下列项目|以下项目|特殊行业|特定行业|特殊情形'
    r'|经.*批准|国务院.*规定|另有规定'
)


def check_axiom(
    name: str,
    content: str,
    legal_ref: str = "",
    law_level: Optional[str] = None,
) -> tuple[bool, dict]:
    """C1-C7 七项公理标准检查。

    Args:
        name: 实体名称
        content: 实体定义/原文
        legal_ref: 法规文号（可选）
        law_level: 效力层级 L1/L2/L3/L4，None 时跳过 C1

    Returns:
        (is_axiom, {C1: bool, C2: bool, ..., C7: bool})
    """
    checks = {}
    txt = content or ""
    name_txt = name or ""
    pre_def, def_part = _split_definition(txt)
    in_definition = bool(def_part)

    # C1: 效力层级 — L1/L2/L3 通过，L4 不通过
    if law_level is not None:
        checks["C1"] = law_level in ("L1", "L2", "L3")
    else:
        checks["C1"] = True  # 无 law_level 时放行（OOE 采集管线可能无此字段）

    # C2: 无条件词
    if in_definition:
        checks["C2"] = not bool(_ALWAYS_CONDITIONAL.search(def_part))
    else:
        checks["C2"] = not bool(_STRICT_CONDITIONAL.search(txt))

    # C3: 无行政程序
    if in_definition:
        checks["C3"] = not bool(_ALWAYS_PROCEDURE.search(def_part))
    else:
        checks["C3"] = not bool(_STRICT_PROCEDURE.search(txt))

    # C4: 无案例稽查
    checks["C4"] = not bool(_CASE_WORDS.search(txt))

    # C5: 实体名称无并列
    checks["C5"] = not bool(_CONJUNCTION_RE.search(name_txt))

    # C6: 无临时性
    checks["C6"] = not bool(_TEMPORARY_WORDS.search(content or ""))

    # C7: 是基础条款
    checks["C7"] = not bool(_NON_FUNDAMENTAL_RE.search(content or ""))

    is_a = all(checks.values())
    return is_a, checks


def format_check_report(checks: dict) -> str:
    """格式化 C1-C7 报告为可读字符串"""
    labels = {
        "C1": "效力层级",
        "C2": "无条件词",
        "C3": "无行政程序",
        "C4": "无案例稽查",
        "C5": "名称无并列",
        "C6": "无临时性",
        "C7": "基础条款",
    }
    failed = [labels[k] for k, v in checks.items() if not v]
    if not failed:
        return "C1-C7 全部通过"
    return f"未通过: {', '.join(failed)}"
