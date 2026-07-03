"""从 docs/审查要点.md 提取指定 Step 的审查清单。"""

import re
from pathlib import Path


def _load_review_doc(project_root: Path) -> str:
    path = project_root / "docs" / "审查要点.md"
    if not path.exists():
        raise FileNotFoundError(f"审查要点文件不存在: {path}")
    return path.read_text(encoding="utf-8")


def _extract_step_section(doc: str, step: int) -> str:
    if step == 0:
        pattern = r"## Step 0 — 项目定义层.*?(?=## Step [1-7] —)"
    else:
        pattern = rf"## Step {step} —.*?(?=## (?:Step [0-9] —|文档间交叉审核))"

    match = re.search(pattern, doc, re.DOTALL)
    if not match:
        raise ValueError(f"未找到 Step {step} 的审查清单")
    return match.group(0)


def _is_p0(text: str) -> bool:
    return any(kw in text for kw in ["无幻觉", "安全加固 Always", "Never Do", "P0", "关键"])


def _is_p2(text: str) -> bool:
    return any(kw in text for kw in ["日志", "注释", "风格"])


def build_checklist(
    step: int,
    project_root: Path,
    project_type: str = "FULLSTACK",
) -> list[dict]:
    """从 审查要点.md 提取 Step N 的审查清单，返回结构化列表。"""
    doc = _load_review_doc(project_root)
    section = _extract_step_section(doc, step)

    items = []
    category = "通用"

    for line in section.split("\n"):
        stripped = line.strip()

        if stripped.startswith("### "):
            category = stripped[4:].strip()
            continue

        m = re.match(r"^- \[ \] (.+)$", stripped)
        if not m:
            continue
        text = m.group(1).strip()

        if _is_p0(text):
            priority = "P0"
        elif _is_p2(text):
            priority = "P2"
        else:
            priority = "P1"

        items.append({
            "category": category,
            "item": text,
            "priority": priority,
        })

    return items


def format_checklist(items: list[dict]) -> str:
    """将清单格式化为 User Prompt 中的文本。"""
    p0 = sum(1 for it in items if it["priority"] == "P0")
    p1 = sum(1 for it in items if it["priority"] == "P1")
    p2 = sum(1 for it in items if it["priority"] == "P2")

    lines = [f"## 审查清单（共 {len(items)} 项：P0={p0}, P1={p1}, P2={p2}）\n"]
    for i, it in enumerate(items, 1):
        lines.append(f"{i}. [{it['priority']}] [{it['category']}] {it['item']}")

    return "\n".join(lines)
