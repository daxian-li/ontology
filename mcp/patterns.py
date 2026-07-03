"""extract_patterns — 分析多份历史审查报告，提炼可复用的审查要点模式。"""

from pathlib import Path
from .kimi_client import review as kimi_review

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read_reports(report_paths: list[str]) -> dict[str, str]:
    contents = {}
    for path in report_paths:
        full_path = PROJECT_ROOT / path
        if full_path.exists():
            contents[path] = full_path.read_text(encoding="utf-8")
        else:
            contents[path] = f"[文件不存在: {path}]"
    return contents


async def extract_patterns(
    report_paths: list[str],
    min_occurrence: int = 2,
) -> dict:
    """
    分析多份历史审查报告，提炼可复用的审查要点。

    Args:
        report_paths: 历史审查报告路径列表
        min_occurrence: 最小出现次数阈值

    Returns:
        提炼出的模式列表 + 建议的审查清单更新
    """
    reports = _read_reports(report_paths)

    if not reports:
        return {
            "patterns": [],
            "new_historical_lessons": [],
            "suggested_checklist_updates": [],
        }

    # 组装报告内容
    report_bodies = []
    for path, content in reports.items():
        report_bodies.append(f"### {path}\n\n{content[:8000]}")

    all_reports = "\n\n---\n\n".join(report_bodies)

    system_prompt = """你是一个审查经验分析师。你的任务是分析多份审查报告，提炼出反复出现的问题模式。

## 分析维度
1. 哪些问题在多次审查中反复出现？
2. 这些问题按性质分类可以归为哪些模式？
3. 每个模式的根因是什么？
4. 如何防范这些模式再次出现？

## 输出格式
请输出 JSON 格式（不要包含其他文字）：

```json
{
  "patterns": [
    {
      "description": "问题模式描述",
      "occurrence_count": 出现次数,
      "root_cause": "根因分析",
      "prevention": "防范建议",
      "generality": "跨项目通用 / 技术栈相关 / 项目特有"
    }
  ],
  "suggested_checklist_updates": [
    "建议在 Step X 审查清单中增加：...",
    "建议在 Step Y 审查清单中增加：..."
  ]
}
```

只输出出现次数 >= {min_occurrence} 的模式。"""

    user_prompt = f"以下是历史审查报告，请提炼反复出现的问题模式：\n\n{all_reports}".replace("{min_occurrence}", str(min_occurrence))

    try:
        raw_response = await kimi_review(system_prompt, user_prompt)
    except Exception as e:
        return {
            "patterns": [],
            "new_historical_lessons": [{"error": str(e)}],
            "suggested_checklist_updates": [],
            "raw_response": "",
        }

    # 尝试解析 JSON
    import json
    result = {
        "patterns": [],
        "new_historical_lessons": [],
        "suggested_checklist_updates": [],
        "raw_response": raw_response,
    }

    try:
        # 提取 JSON 块
        json_match = raw_response.strip()
        if "```json" in json_match:
            json_match = json_match.split("```json")[1].split("```")[0]
        elif "```" in json_match:
            json_match = json_match.split("```")[1].split("```")[0]

        parsed = json.loads(json_match)
        result["patterns"] = parsed.get("patterns", [])
        result["suggested_checklist_updates"] = parsed.get(
            "suggested_checklist_updates", []
        )
    except (json.JSONDecodeError, IndexError):
        result["new_historical_lessons"] = [
            {"description": "Kimi 返回无法解析为 JSON，见 raw_response"}
        ]

    return result
