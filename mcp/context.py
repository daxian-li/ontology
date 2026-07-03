"""build_context — 生成项目摘要+阶段说明+上游文档摘要，让 Kimi 理解项目和当前阶段。"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read_file(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _extract_type(claude_md: str) -> str:
    for line in claude_md.split("\n"):
        if line.strip().startswith("> TYPE="):
            return line.strip().split("=", 1)[1].strip()
    return "FULLSTACK"


def _extract_positioning(positioning_md: str) -> str:
    """从项目定位声明.md提取核心定位摘要。"""
    if not positioning_md:
        return "（未填写项目定位声明）"
    # 取前500字
    return positioning_md[:500]


def _get_step_context(step: int) -> dict:
    steps = {
        0: {
            "step_name": "项目定义层",
            "position": "第 0/7 步，项目刚性前置步骤，输出整体方案+总体规划",
            "what_this_step_produces": "整体方案（项目顶层设计）+ 总体规划（蓝图+路线图）",
            "what_next_step_needs": "清晰的业务边界、可衡量的目标、务实的迭代路线",
        },
        1: {
            "step_name": "需求固化层",
            "position": "第 1/7 步，上游 Step 0 已完成",
            "what_this_step_produces": "本轮迭代的结构化需求文档",
            "what_next_step_needs": "完整的功能需求、明确的 P0/P1 优先级",
        },
        2: {
            "step_name": "架构定楼层",
            "position": "第 2/7 步，上游 Step 1 已完成",
            "what_this_step_produces": "技术架构设计方案（含前端架构+前后端契约）",
            "what_next_step_needs": "完整的技术选型、目录结构、前后端契约",
        },
        3: {
            "step_name": "规则约束层",
            "position": "第 3/7 步，上游 Step 2 已完成",
            "what_this_step_produces": "CLAUDE.md 完善 + 编码规范 + 目录骨架落地",
            "what_next_step_needs": "可执行的编码规范、就绪的目录结构",
        },
        4: {
            "step_name": "拆分任务层",
            "position": "第 4/7 步，上游 Step 3 已完成",
            "what_this_step_produces": "任务看板中的结构化任务列表，每个任务含验收标准",
            "what_next_step_needs": "清晰可判定的任务描述和依赖关系",
        },
        5: {
            "step_name": "AI 编码层",
            "position": "第 5/7 步，上游 Step 4 已完成",
            "what_this_step_produces": "全部代码文件，测试全部通过",
            "what_next_step_needs": "正确、安全、可维护的代码",
        },
        6: {
            "step_name": "标准化测试层",
            "position": "第 6/7 步，上游 Step 5 已完成",
            "what_this_step_produces": "全部测试通过 + 审查报告",
            "what_next_step_needs": "核心链路+边界条件全覆盖的测试",
        },
        7: {
            "step_name": "上线维护层",
            "position": "第 7/7 步，上游 Step 6 已完成",
            "what_this_step_produces": "安全加固确认 + Git Tag + 发版说明 + 部署验证",
            "what_next_step_needs": "安全合规、回滚方案、监控就绪",
        },
    }
    return steps.get(step, steps[1])


def _get_upstream_summary(step: int, project_root: Path) -> str:
    """根据当前step，总结上游文档的关键内容。"""
    # (dir_hint, filename_pattern) — dir_hint 为搜索目录，filename_pattern 为关键词
    upstream_map = {
        0: None,
        1: ("docs/", "整体方案"),
        2: ("docs/", "需求文档"),
        3: ("docs/", "架构设计"),
        4: ("docs/", "编码规范"),
        5: ("", "任务看板"),
        6: None,
        7: None,
    }

    if step == 0:
        return "无上游依赖，本步骤为项目起点。"

    hint = upstream_map.get(step)
    if not hint:
        return "上游信息待自动推断。"

    dir_hint, name_hint = hint
    search_dir = project_root / dir_hint if dir_hint else project_root

    if search_dir.is_dir():
        for f in sorted(search_dir.iterdir(), reverse=True):
            if f.is_file() and name_hint in f.name:
                content = _read_file(f)[:300]
                return f"上游文档 {f.name} 摘要：{content}"

    # fallback: 递归搜索 v1_* 目录
    docs_dir = project_root / "docs"
    if docs_dir.is_dir():
        for f in sorted(docs_dir.rglob("*.md"), reverse=True):
            if f.is_file() and name_hint in f.name:
                content = _read_file(f)[:300]
                return f"上游文档 {f.relative_to(project_root)} 摘要：{content}"

    return "上游信息未能自动获取，请手动提供。"


def build_context(step: int, project_root: str = ".") -> dict:
    """
    生成项目摘要+阶段说明+上游文档摘要。

    Args:
        step: Step 编号 (0-7)
        project_root: 项目根目录路径

    Returns:
        包含 project_summary, step_context, upstream_summary 等的字典
    """
    root = Path(project_root).resolve()

    # 读取关键文档
    claude_md = _read_file(root / "CLAUDE.md")
    positioning_md = _read_file(root / "项目定位声明.md")
    project_type = _extract_type(claude_md)

    # 生成项目摘要（300字内）
    positioning = _extract_positioning(positioning_md)
    project_summary = f"项目类型：{project_type}。{positioning}"

    # 阶段说明
    step_context = _get_step_context(step)

    # 上游摘要
    upstream_summary = _get_upstream_summary(step, root)

    # 关键文档列表
    key_documents = [
        {"path": "项目定位声明.md", "role": "项目宪法"}
    ]

    # 查找整体方案和总体规划
    docs_dir = root / "docs"
    if docs_dir.exists():
        for f in sorted(docs_dir.iterdir()):
            if f.is_file():
                if "整体方案" in f.name:
                    key_documents.append({"path": f"docs/{f.name}", "role": "整体方案"})
                elif "总体规划" in f.name:
                    key_documents.append({"path": f"docs/{f.name}", "role": "总体规划"})

    return {
        "project_summary": project_summary,
        "step_context": step_context,
        "upstream_summary": upstream_summary,
        "project_type": project_type,
        "key_documents": key_documents,
    }
