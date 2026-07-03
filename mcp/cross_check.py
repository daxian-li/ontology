"""cross_check — 编排审查流水线：构建上下文+清单 → 读文件 → 选角色 → 调Kimi → 解析报告 → 归档。"""

import json
import re
from datetime import datetime
from pathlib import Path

from .context import build_context
from .checklist import build_checklist
from .kimi_client import review as kimi_review

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read_file_content(path: str, project_root: Path) -> str:
    full_path = project_root / path
    if not full_path.exists():
        return f"[文件不存在: {path}]"
    try:
        return full_path.read_text(encoding="utf-8")
    except Exception as e:
        return f"[读取失败: {path}, 错误: {e}]"


def _get_system_prompt(step: int, context: dict, project_type: str) -> str:
    """根据 step 选择对应的审查角色 System Prompt。"""
    step_context = context["step_context"]
    project_summary = context["project_summary"]
    upstream_summary = context["upstream_summary"]

    common_prefix = f"""你是一个严格的审查专家，正在审查一个{project_type}项目的{step_context['step_name']}交付物。

## 项目上下文
{project_summary}

## 当前阶段
- 步骤：{step_context['step_name']}
- 位置：{step_context['position']}
- 本步产出：{step_context['what_this_step_produces']}
- 下游需要：{step_context['what_next_step_needs']}

## 上游依赖
{upstream_summary}
"""

    # Step 0 需要双视角
    if step == 0:
        return common_prefix + """
## 审查视角：产品专家（审查整体方案）+ 项目总监（审查总体规划）

### 审查整体方案时，以产品专家视角关注：
- 定位是否一句话说清？能让人 30 秒理解项目做什么？
- 业务目标是否有可衡量的标准？（不能是"做好""做优"等模糊词）
- 业务架构是否完整？（正常流程 + 异常流程 + 业务边界）
- 技术选型是否有理由记录？（每个决策列了选什么+为什么+放弃了什么）
- 关键设计决策是否有权衡分析？
- "不做什么"是否明确？（防止后续需求膨胀）
- 与外部系统关系是否定义？（依赖什么？被什么依赖？）

### 审查总体规划时，以项目总监视角关注：
- 迭代路线是否合理？（MVP 先交付什么？后续迭代做什么？）
- 大版本/小版本划分是否有依据？
- 关键指标是否定义且可衡量？（基线和目标值是否明确？）
- 闸门状态是否如实反映实际情况？
- 关键资源（人力/服务器/第三方服务）是否列出？
- 外部依赖风险是否评估？是否有缓解方案？
- 与整体方案的里程碑/版本号/日期是否一致？
- 版本演进路线是否务实？（当前版→下一步→远期愿景）

### 审查规则
1. 逐项检查：对照审查清单，逐项给出 ✅/❌/⚠️
2. 证据驱动：每个 ❌ 必须附带具体位置（文件+行号+代码片段）
3. 分级准确：P0 阻塞（不修下游完全无法工作）、P1 重要（可工作但不可靠）、P2 改善（建议项）
4. 不猜测：不确定的标 ⚠️，不强行判断
5. 不自动修复：只报告问题，不给修复代码
6. 输出标准 6 段式审查报告（修复确认→验证详情→新增问题→质量评估→收敛判定→下一步）
"""

    # Step 1-7 的角色提示
    role_prompts = {
        1: """## 审查视角：需求分析师
重点关注：
- 需求是否有遗漏？（对照整体方案逐节检查覆盖度）
- 边界是否清晰？（正常流程/异常流程/极限情况/权限边界是否都定义了）
- 优先级是否合理？（P0/P1/P2 划分是否经得起推敲）
- 与项目定位是否一致？（"不做什么"有没有被突破？）
- 术语是否统一？（同一概念不用多个名词）""",
        2: """## 审查视角：系统架构师
重点关注：
- 每条需求（R编号）是否在架构中有对应设计？
- 前端架构+前后端契约是否定义了？
- 数据流是否完整（产生→处理→存储→消费）？
- 文件路径是否与 CLAUDE.md 目录红线一致？
- 关键接口描述是否精确（与代码签名一致）？
- 模块间有无循环依赖或跨层调用？""",
        3: """## 审查视角：工程规范专家
重点关注：
- CLAUDE.md 是否包含全部必要板块？
- 目录骨架是否与架构设计一致？
- 编码规范是否可执行（命名/目录/API格式/错误处理）？
- 测试框架/任务看板/闸门是否已初始化？""",
        4: """## 审查视角：项目规划师
重点关注：
- 每条需求在任务拆解中有无对应任务？
- 验收标准是否可直接判定"通过/不通过"？
- import依赖是否与任务执行顺序一致？
- 跨任务数据传递是否定义了接口 Schema？
- 任务粒度是否在 2-5 分钟/子步？
- 是否按垂直切片（功能路径）而非水平分层划分？""",
        5: """## 审查视角：代码审查员
重点关注：
- import/调用的模块是否真实存在？（幻觉引用检测）
- 函数签名是否与架构设计一致？
- 业务逻辑是否正确实现需求规则？
- 错误处理是否完整？
- 代码简化：深嵌套/长函数/重复逻辑/死代码/泛化命名？
- 修改点是否在所有调用方同步了？""",
        6: """## 审查视角：测试工程师
重点关注：
- 核心链路 + 边界条件是否都有测试？
- 测试是否纯内存运行（无外部依赖）？
- Mock 签名/行为是否与被 Mock 的真实接口一致？
- 断言是否有效（不写 assert True）？
- 测试能否秒级运行？""",
        7: """## 审查视角：SRE/运维工程师
重点关注：
- 安全加固 Always Do 7 项是否全部通过？
- Ask First 4 项是否需要人工确认？
- Never Do 8 项是否全部合规？
- 回滚方案是否可执行（代码回滚 + 数据回滚 + 配置回滚）？
- 监控告警是否配置了健康检查？
- 环境变量在各处是否一致？""",
    }

    role_section = role_prompts.get(step, "")
    if not role_section:
        return common_prefix

    return common_prefix + role_section + """

### 通用审查规则
1. 逐项检查：对照审查清单，逐项给出 ✅/❌/⚠️
2. 证据驱动：每个 ❌ 必须附带具体位置（文件+行号+代码片段）
3. 分级准确：P0 阻塞（不修下游完全无法工作）、P1 重要（可工作但不可靠）、P2 改善（建议项）
4. 不猜测：不确定的标 ⚠️，不强行判断
5. 不自动修复：只报告问题，不给修复代码
6. 输出标准 6 段式审查报告（见下面的格式要求）

### 输出格式要求（必须严格遵守）
```
一、修复确认
（逐条验证修复状态 ✅/❌/⚠️，附证据）

二、验证详情
（仅 P0 级问题逐项展开，含修复前后对比）

三、新增问题清单
（按 P0/P1/P2 分级，含位置+影响+修复建议+工作量估算）

四、质量评估
（总体评价 + 各文件质量评分表）

五、收敛判定
（P0/P1/P2 统计，修复率，趋势，是否可推进到下一步）

六、下一步建议
（剩余待办项 + 建议处理顺序）
```"""


def _build_user_prompt(
    step: int,
    checklist: dict,
    deliverable_contents: dict[str, str],
    upstream_contents: dict[str, str],
) -> str:
    """组装发送给 Kimi 的 User Prompt。"""
    parts = []

    parts.append(f"## Step {step} 审查清单\n")
    parts.append(f"共 {checklist['total_items']} 项（P0: {checklist['p0_count']}, P1: {checklist['p1_count']}, P2: {checklist['p2_count']}）\n")
    for item in checklist["checklist"]:
        parts.append(f"- [{item['weight']}] [{item['category']}] {item['item']}")

    parts.append("\n---\n")
    parts.append("## 交付物全文\n")

    for path, content in deliverable_contents.items():
        parts.append(f"### {path}\n")
        parts.append("```\n")
        parts.append(content[:20000])  # 限制单个文件最长 20000 字符
        parts.append("\n```\n")

    if upstream_contents:
        parts.append("\n---\n")
        parts.append("## 上游参考文档\n")
        for path, content in upstream_contents.items():
            parts.append(f"### {path}\n")
            parts.append("```\n")
            parts.append(content[:5000])
            parts.append("\n```\n")

    return "\n".join(parts)


def _parse_report(raw_report: str) -> dict:
    """将 Kimi 返回的 Markdown 报告解析为结构化数据。"""
    sections = {
        "1_修复确认": [],
        "2_验证详情": [],
        "3_新增问题": [],
        "4_质量评估": {},
        "5_收敛判定": {},
        "6_下一步": [],
    }

    # 提取新增问题的 P0/P1/P2 计数
    p0_count = len(re.findall(r'\[P0\]|P0[ 　]*[–—:-]', raw_report))
    p1_count = len(re.findall(r'\[P1\]|P1[ 　]*[–—:-]', raw_report))
    p2_count = len(re.findall(r'\[P2\]|P2[ 　]*[–—:-]', raw_report))

    sections["5_收敛判定"] = {
        "p0_count": p0_count,
        "p1_count": p1_count,
        "p2_count": p2_count,
    }

    return sections


def _save_report(report: str, step: int, deliverable_paths: list[str]) -> str:
    """将审查报告保存到 docs/审核报告/ 目录。"""
    reports_dir = PROJECT_ROOT / "docs" / "审核报告"
    reports_dir.mkdir(parents=True, exist_ok=True)

    # 从交付物路径生成报告文件名
    base_name = "_".join(
        Path(p).stem for p in deliverable_paths
    )[:80]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"审核报告_Step{step}_{base_name}_{timestamp}.md"
    filepath = reports_dir / filename

    filepath.write_text(report, encoding="utf-8")
    return str(filepath)


async def cross_check(
    step: int,
    deliverable_paths: list[str],
    project_root: str = ".",
    upstream_paths: list[str] | None = None,
) -> dict:
    """
    自动构建上下文+审查清单，发送给 Kimi 获取独立审查报告。

    Args:
        step: Step 编号 (0-7)
        deliverable_paths: 待审查文件路径列表
        project_root: 项目根目录
        upstream_paths: 上游文件路径列表（不指定则自动推断）

    Returns:
        6 段式审查报告结构
    """
    root = Path(project_root).resolve()

    # Step 1: 构建上下文
    ctx = build_context(step, str(root))

    # Step 2: 构建审查清单
    checklist = build_checklist(step, deliverable_paths, ctx["project_type"])

    # Step 3: 读取交付物内容
    deliverable_contents = {
        path: _read_file_content(path, root)
        for path in deliverable_paths
    }

    # Step 4: 读取上游文件
    upstream_contents = {}
    if upstream_paths:
        for path in upstream_paths:
            upstream_contents[path] = _read_file_content(path, root)

    # Step 5: 选择审查角色 System Prompt
    system_prompt = _get_system_prompt(step, ctx, ctx["project_type"])

    # Step 6: 组装 User Prompt
    user_prompt = _build_user_prompt(
        step, checklist, deliverable_contents, upstream_contents
    )

    # Step 7: 发送给 Kimi 审查
    try:
        raw_report = await kimi_review(system_prompt, user_prompt)
    except Exception as e:
        return {
            "error": str(e),
            "report_title": f"审核报告_Step{step}",
            "sections": {
                "1_修复确认": [],
                "2_验证详情": [],
                "3_新增问题": [
                    {"id": "ERR-1", "level": "P0", "description": f"Kimi 调用失败: {e}"}
                ],
                "4_质量评估": {"overall": "审查流程异常"},
                "5_收敛判定": {"verdict": "审查失败，需检查 Kimi 连接"},
                "6_下一步": ["检查 API Key 配置", "检查网络连接", "重新发起审查"],
            },
            "raw_report": "",
            "kimi_model": "moonshot-v1-32k",
            "tokens_used": 0,
        }

    # Step 8: 解析并归档
    sections = _parse_report(raw_report)
    report_path = _save_report(raw_report, step, deliverable_paths)

    return {
        "report_title": f"审核报告_Step{step}",
        "sections": sections,
        "raw_report": raw_report,
        "report_path": report_path,
        "kimi_model": "moonshot-v1-32k",
    }
