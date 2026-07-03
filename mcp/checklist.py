"""build_checklist — 根据 Step 编号 + 项目类型从审查要点.md 提取审查清单。"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_review_doc() -> str:
    path = PROJECT_ROOT / "docs" / "审查要点.md"
    if not path.exists():
        raise FileNotFoundError(f"审查要点文件不存在: {path}")
    return path.read_text(encoding="utf-8")


def _extract_step_section(doc: str, step: int) -> str:
    """从审查要点.md中提取指定Step的审查章节。"""
    if step == 0:
        pattern = r"## Step 0 — 项目定义层.*?(?=## Step [1-7] —)"
    else:
        pattern = rf"## Step {step} —.*?(?=## (?:Step [0-9] —|文档间交叉审核))"

    match = re.search(pattern, doc, re.DOTALL)
    if not match:
        raise ValueError(f"未找到 Step {step} 的审查清单")
    return match.group(0)


def _parse_checklist(section: str, project_type: str) -> list[dict]:
    """将markdown章节解析为结构化检查项列表。"""
    items = []
    category = ""

    for line in section.split("\n"):
        line = line.strip()
        # 跟踪子章节标题
        if line.startswith("### "):
            category = line[4:].strip()
            continue
        # 检查项行: "- [ ] ..."
        m = re.match(r"^- \[ \] (.+)$", line)
        if not m:
            continue
        text = m.group(1).strip()

        # 按 project_type 裁剪
        if project_type == "DOCS" and _is_code_item(text):
            continue
        if project_type == "MULTI_SERVICE" and _is_frontend_item(text):
            continue

        # 确定优先级（P0/P1/P2）
        if _is_p0(text):
            priority = "P0"
        elif _is_p2(text):
            priority = "P2"
        else:
            priority = "P1"

        items.append({
            "item": text,
            "category": category or "通用",
            "priority": priority,
        })

    return items


def _is_p0(text: str) -> bool:
    p0_keywords = ["无幻觉", "安全加固 Always", "Never Do", "P0", "关键"]
    return any(kw in text for kw in p0_keywords)


def _is_p2(text: str) -> bool:
    p2_keywords = ["日志", "注释", "风格"]
    return any(kw in text for kw in p2_keywords)


def _is_code_item(text: str) -> bool:
    return any(kw in text for kw in ["代码", "import", "函数签名", "接口签名"])


def _is_frontend_item(text: str) -> bool:
    return any(kw in text for kw in ["前端", "frontend", "CORS", "CSP"])


def build_checklist(
    step: int,
    deliverables: list[str],
    project_type: str = "FULLSTACK",
) -> dict:
    """
    根据 Step 编号 + 交付物列表 + TYPE，从 docs/审查要点.md 提取对应审查清单。

    Args:
        step: Step 编号 (0-7)
        deliverables: 交付物文件路径列表
        project_type: FULLSTACK / MULTI_SERVICE / DOCS

    Returns:
        结构化审查清单
    """
    doc = _load_review_doc()
    section = _extract_step_section(doc, step)
    items = _parse_checklist(section, project_type)

    step_labels = {
        0: "项目定义层",
        1: "需求固化层",
        2: "架构定楼层",
        3: "规则约束层",
        4: "拆分任务层",
        5: "AI 编码层",
        6: "标准化测试层",
        7: "上线维护层",
    }

    p0_count = sum(1 for it in items if it["priority"] == "P0")
    p1_count = sum(1 for it in items if it["priority"] == "P1")
    p2_count = sum(1 for it in items if it["priority"] == "P2")

    review_type = "代码审查" if step in (5, 6) else "文档审查"

    return {
        "step": step,
        "step_label": step_labels.get(step, f"Step {step}"),
        "review_type": review_type,
        "checklist": [
            {
                "id": f"{step}.{i + 1}",
                "category": it["category"],
                "item": it["item"],
                "weight": it["priority"],
            }
            for i, it in enumerate(items)
        ],
        "deliverables": deliverables,
        "total_items": len(items),
        "p0_count": p0_count,
        "p1_count": p1_count,
        "p2_count": p2_count,
    }
