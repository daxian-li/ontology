"""FastMCP 服务入口 — 注册 review.build_checklist / review.build_context / review.cross_check / review.extract_patterns 四个工具。

启动方式:
    python -m mcp.run mcp.server
"""

import json
from mcp.server.fastmcp import FastMCP

from .checklist import build_checklist
from .context import build_context
from .cross_check import cross_check
from .patterns import extract_patterns

mcp = FastMCP(
    "Review MCP",
    description="交叉审核 MCP 服务 — 用 Kimi 按 Step 审查项目交付物",
)


@mcp.tool()
def review_build_checklist(
    step: int,
    deliverables: list[str],
    project_type: str = "FULLSTACK",
) -> str:
    """根据 Step 编号 + 交付物列表 + TYPE，从 docs/审查要点.md 提取对应审查清单。

    Args:
        step: Step 编号 (0-7)
        deliverables: 交付物文件路径列表
        project_type: FULLSTACK / MULTI_SERVICE / DOCS
    """
    result = build_checklist(step, deliverables, project_type)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def review_build_context(step: int, project_root: str = ".") -> str:
    """生成项目摘要+阶段说明+上游文档摘要，让审查者理解项目和当前阶段。

    Args:
        step: Step 编号 (0-7)
        project_root: 项目根目录路径
    """
    result = build_context(step, project_root)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def review_cross_check(
    step: int,
    deliverable_paths: list[str],
    project_root: str = ".",
    upstream_paths: list[str] | None = None,
) -> str:
    """自动构建上下文+审查清单，将完整审查包发送给 Kimi，获取独立审查报告。

    Args:
        step: Step 编号 (0-7)
        deliverable_paths: 待审查文件路径列表
        project_root: 项目根目录
        upstream_paths: 上游文件路径列表（不指定则自动推断）
    """
    result = await cross_check(step, deliverable_paths, project_root, upstream_paths)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def review_extract_patterns(
    report_paths: list[str],
    min_occurrence: int = 2,
) -> str:
    """分析多份历史审查报告，提炼可复用的审查要点。

    Args:
        report_paths: 历史审查报告路径列表
        min_occurrence: 最小出现次数阈值
    """
    result = await extract_patterns(report_paths, min_occurrence)
    return json.dumps(result, ensure_ascii=False, indent=2)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
