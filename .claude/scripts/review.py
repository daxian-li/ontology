#!/usr/bin/env python3
"""跨模型审查引擎 — 独立 Python CLI，调用千问 3.7 Max 执行深度审查。

对标 StableQuant 9 份审核报告的审查深度：
- 全量上下文注入（交付物 + 上游文档 + 代码全文）
- 千问 1M 上下文窗口，不截断
- 6 段式审查报告输出
- 文档 vs 代码交叉验证

用法:
    python .claude/scripts/review.py --step 0 \\
        --deliverables docs/整体方案_xxx.md docs/总体规划_xxx.md \\
        --project-root .

    python .claude/scripts/review.py --test-connection
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from glm_client import review as glm_review, test_connection
from review_prompts import get_system_prompt, get_step_context
from review_checklist import build_checklist, format_checklist
from review_context import (
    build_project_summary,
    build_user_prompt,
    discover_code,
    discover_upstream_docs,
)


def parse_report(raw_report: str) -> dict:
    """解析千问返回的审查报告，提取 P0/P1/P2 计数。"""
    p0 = len(re.findall(r'\[P0\]|P0[ 　]*[–—:-]|\*\*P0\*\*|### P0', raw_report))
    p1 = len(re.findall(r'\[P1\]|P1[ 　]*[–—:-]|\*\*P1\*\*|### P1', raw_report))
    p2 = len(re.findall(r'\[P2\]|P2[ 　]*[–—:-]|\*\*P2\*\*|### P2', raw_report))

    # 额外检查表格中的 P0/P1/P2 行
    table_p0 = len(re.findall(r'^\|.*\|.*P0.*\|', raw_report, re.MULTILINE))
    table_p1 = len(re.findall(r'^\|.*\|.*P1.*\|', raw_report, re.MULTILINE))

    return {
        "p0_count": max(p0, table_p0),
        "p1_count": max(p1, table_p1),
        "p2_count": p2,
    }


def save_report(report: str, step: int, deliverable_paths: list[str], project_root: Path) -> Path:
    """归档审查报告到 docs/审核报告/。"""
    reports_dir = project_root / "docs" / "审核报告"
    reports_dir.mkdir(parents=True, exist_ok=True)

    base = "_".join(Path(p).stem for p in deliverable_paths)[:80]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"审核报告_Step{step}_{base}_{ts}.md"
    filepath = reports_dir / filename

    filepath.write_text(report, encoding="utf-8")
    return filepath


def run_review(
    step: int,
    deliverable_paths: list[str],
    project_root: str = ".",
    upstream_paths: list[str] | None = None,
    code_paths: list[str] | None = None,
) -> dict:
    """执行完整的审查流水线。"""
    root = Path(project_root).resolve()
    deliverables = [root / p if not Path(p).is_absolute() else Path(p) for p in deliverable_paths]

    # 1. 构建上下文
    project_summary = build_project_summary(root)
    step_context = get_step_context(step)

    # 2. 发现上游文档
    if upstream_paths:
        upstream = [root / p if not Path(p).is_absolute() else Path(p) for p in upstream_paths]
    else:
        upstream = discover_upstream_docs(step, root)

    upstream_summary = "\n".join(
        f"- {p.relative_to(root)}" for p in upstream
    ) if upstream else "无上游依赖，本步骤为项目起点。"

    # 3. 发现代码文件
    if code_paths:
        code = [root / p if not Path(p).is_absolute() else Path(p) for p in code_paths]
    else:
        code = discover_code(step, root, deliverables)

    # 4. 构建审查清单
    checklist_items = build_checklist(step, root)
    checklist_text = format_checklist(checklist_items)

    # 5. 构建 System Prompt
    system_prompt = get_system_prompt(
        step=step,
        project_type="FULLSTACK",
        project_summary=project_summary,
        step_context=step_context,
        upstream_summary=upstream_summary,
    )

    # 6. 构建 User Prompt（交付物 + 上游 + 代码全文）
    user_prompt = build_user_prompt(
        step=step,
        checklist_text=checklist_text,
        deliverable_paths=deliverables,
        upstream_paths=upstream,
        code_paths=code,
        project_root=root,
    )

    # 7. 调用千问
    print(f"→ 正在调用千问 3.7 Max 审查 Step {step}...", file=sys.stderr)
    print(f"  交付物: {len(deliverables)} 个文件", file=sys.stderr)
    print(f"  上游文档: {len(upstream)} 个文件", file=sys.stderr)
    print(f"  代码文件: {len(code)} 个文件", file=sys.stderr)
    print(f"  User Prompt 长度: {len(user_prompt)} 字符 (~{len(user_prompt)//4} tokens)", file=sys.stderr)

    result = glm_review(system_prompt, user_prompt)
    raw_report = result["content"]

    if not raw_report or len(raw_report) < 100:
        raise RuntimeError(
            f"千问返回内容过短（{len(raw_report)} 字符），"
            f"请检查 API Key 余额是否充足，或 input 是否超出上下文窗口"
        )
    usage = result["usage"]

    # 8. 解析报告
    parsed = parse_report(raw_report)

    # 9. 归档
    report_path = save_report(raw_report, step, deliverable_paths, root)

    return {
        "step": step,
        "step_name": step_context["step_name"],
        "report_path": str(report_path),
        "raw_report": raw_report,
        "p0_count": parsed["p0_count"],
        "p1_count": parsed["p1_count"],
        "p2_count": parsed["p2_count"],
        "tokens": usage,
        "model": result.get("model", "qwen3.7-max"),
        "deliverables": deliverable_paths,
        "upstream_files": [str(p.relative_to(root)) for p in upstream],
        "code_files": [str(p.relative_to(root)) for p in code],
    }


def main():
    parser = argparse.ArgumentParser(
        description="跨模型审查引擎 — 千问 3.7 Max 独立审查",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python .claude/scripts/review.py --step 0 --deliverables docs/整体方案_xxx.md docs/总体规划_xxx.md
  python .claude/scripts/review.py --step 5 --deliverables app/services/xxx.py --code app/services/xxx.py
  python .claude/scripts/review.py --test-connection
        """,
    )
    parser.add_argument("--step", type=int, choices=range(0, 8), help="Step 编号 (0-7)")
    parser.add_argument("--deliverables", nargs="+", default=[], help="待审查的交付物文件路径")
    parser.add_argument("--project-root", default=".", help="项目根目录 (默认: .)")
    parser.add_argument("--upstream", nargs="*", help="上游文档路径 (不指定则自动发现)")
    parser.add_argument("--code", nargs="*", help="代码文件路径 (不指定则自动发现)")
    parser.add_argument("--test-connection", action="store_true", help="测试千问 API 连通性")

    args = parser.parse_args()

    if args.test_connection:
        print("→ 测试千问 API 连通性...")
        try:
            result = test_connection()
            print(f"✅ 连接成功")
            print(f"  模型: {result['model']}")
            print(f"  回复: {result['reply']}")
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            sys.exit(1)
        return

    if args.step is None:
        parser.error("必须指定 --step 或 --test-connection")

    if not args.deliverables:
        parser.error("必须指定 --deliverables")

    try:
        result = run_review(
            step=args.step,
            deliverable_paths=args.deliverables,
            project_root=args.project_root,
            upstream_paths=args.upstream,
            code_paths=args.code,
        )

        print(f"\n{'='*60}")
        print(f"审查完成 — Step {result['step']} ({result['step_name']})")
        print(f"{'='*60}")
        print(f"报告路径: {result['report_path']}")
        print(f"P0={result['p0_count']}  P1={result['p1_count']}  P2={result['p2_count']}")
        print(f"Token: {result['tokens']}")
        print(f"代码文件: {len(result['code_files'])} 个")

        if result["p0_count"] > 0:
            print(f"\n⚠️  发现 {result['p0_count']} 个 P0 阻塞问题，修复后需重新审查。")
        else:
            print(f"\n✅ P0=0，可以推进到下一步。")

    except Exception as e:
        print(f"❌ 审查失败: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
