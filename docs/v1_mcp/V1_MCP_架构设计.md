# V1_MCP_架构设计

> 版本：V1.0 | 日期：2026-06-04 | 状态：定稿
> 上游：V1_MCP_需求文档.md

---

## 1. 目录结构

```
_project-template/mcp/
├── __init__.py          # 包初始化（空文件）
├── server.py            # FastMCP 入口，注册 4 个 MCP 工具
├── checklist.py         # R1 — build_checklist 实现
├── context.py           # R2 — build_context 实现
├── cross_check.py       # R3 — cross_check 编排流水线
├── patterns.py          # R4 — extract_patterns 实现
├── kimi_client.py       # Kimi API 客户端（OpenAI 兼容接口）
├── pyproject.toml       # Python 项目配置
└── requirements.txt     # mcp, openai
```

## 2. 技术选型

| 组件 | 选择 | 理由 |
|------|------|------|
| MCP 框架 | FastMCP (mcp.server.fastmcp) | 最简 Python MCP 实现，装饰器注册工具 |
| LLM SDK | openai (AsyncOpenAI) | Kimi 提供 OpenAI 兼容接口 |
| 传输模式 | stdio | Claude Code 本地启动，无需端口管理 |
| API Key 管理 | macOS Keychain | L3 级别凭证，进程级别安全 |
| Kimi 模型 | moonshot-v1-32k | 32K 上下文，适合长文档审查 |

## 3. 系统架构

```
┌──────────────────────────────────────────────────────────┐
│                    Claude Code IDE                        │
│  用户: "审查 Step 4"                                       │
│       → 调用 review.cross_check(step=4, deliverables=...) │
└───────────────────────┬──────────────────────────────────┘
                        │ stdio (JSON-RPC)
┌───────────────────────▼──────────────────────────────────┐
│                    MCP Server (server.py)                  │
│  ┌──────────────┐ ┌──────────────┐ ┌───────────────┐     │
│  │ build_       │ │ build_       │ │ cross_check   │     │
│  │ checklist()  │ │ context()    │ │ ()            │     │
│  └──────┬───────┘ └──────┬───────┘ └───────┬───────┘     │
│         │                │                  │              │
│  ┌──────▼───────┐ ┌──────▼───────┐ ┌───────▼───────┐     │
│  │ checklist.py │ │ context.py   │ │ cross_check   │     │
│  │ 解析审查要点  │ │ 读定位+CLAUDE│ │ .py           │     │
│  │ .md          │ │ +上游文档     │ │ 编排流水线     │     │
│  └──────────────┘ └──────────────┘ └───────┬───────┘     │
│                                            │              │
│  ┌──────────────────────────┐   ┌─────────▼─────────┐    │
│  │ patterns.py              │   │ kimi_client.py    │    │
│  │ 历史报告模式提炼          │   │ AsyncOpenAI       │    │
│  └──────────────────────────┘   │ → moonshot.cn/v1  │    │
│                                  └───────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

## 4. 后端设计

### 4.1 kimi_client.py

```python
# 函数签名
def get_client() -> AsyncOpenAI
async def review(system_prompt: str, user_prompt: str) -> str
```

**模块职责**：封装 Kimi API 调用，从 Keychain 读取 API Key。

### 4.2 checklist.py

```python
# 函数签名
def build_checklist(step: int, deliverables: list[str], project_type: str = "FULLSTACK") -> dict
```

**模块职责**：解析 `docs/审查要点.md`，提取指定 Step 的审查清单。

**内部函数**：
- `_load_review_doc() -> str` — 读取审查要点文件
- `_extract_step_section(doc, step) -> str` — 正则匹配章节
- `_parse_checklist(section, project_type) -> list[dict]` — Markdown→结构化清单
- `_is_p0(text) / _is_p2(text)` — 优先级判定
- `_is_code_item(text) / _is_frontend_item(text)` — TYPE 裁剪

### 4.3 context.py

```python
# 函数签名
def build_context(step: int, project_root: str = ".") -> dict
```

**模块职责**：生成项目摘要+阶段说明+上游文档摘要。

### 4.4 cross_check.py

```python
# 函数签名
async def cross_check(step: int, deliverable_paths: list[str], project_root: str = ".", upstream_paths: list[str] | None = None) -> dict
```

**模块职责**：编排 7 步审查流水线，是核心编排函数。

**内部函数**：
- `_read_file_content(path, project_root) -> str`
- `_get_system_prompt(step, context, project_type) -> str` — 按 Step 选角色
- `_build_user_prompt(step, checklist, deliverables, upstream) -> str` — 组装 Prompt
- `_parse_report(raw_report) -> dict` — 解析 Kimi 返回
- `_save_report(report, step, paths) -> str` — 归档报告

### 4.5 patterns.py

```python
# 函数签名
async def extract_patterns(report_paths: list[str], min_occurrence: int = 2) -> dict
```

**模块职责**：发送多份审查报告给 Kimi，提炼问题模式。

### 4.6 server.py

```python
# 注册 4 个 MCP 工具
@mcp.tool() review_build_checklist(step, deliverables, project_type) -> str
@mcp.tool() review_build_context(step, project_root) -> str
@mcp.tool() async review_cross_check(step, deliverable_paths, project_root, upstream_paths) -> str
@mcp.tool() async review_extract_patterns(report_paths, min_occurrence) -> str
```

## 5. 前端设计

不涉及。本迭代为纯后端 CLI/IDE 工具。

## 6. 前后端契约

### 6.1 MCP Tool 接口契约

| 工具名 | 输入 | 输出 |
|--------|------|------|
| `review.build_checklist` | `step: int, deliverables: list[str], project_type: str` | `str` (JSON) |
| `review.build_context` | `step: int, project_root: str` | `str` (JSON) |
| `review.cross_check` | `step: int, deliverable_paths: list[str], project_root: str, upstream_paths: list[str]?` | `str` (JSON) |
| `review.extract_patterns` | `report_paths: list[str], min_occurrence: int` | `str` (JSON) |

### 6.2 cross_check 返回结构

```json
{
  "report_title": "审核报告_Step{N}",
  "sections": {
    "1_修复确认": [],
    "2_验证详情": [],
    "3_新增问题": [{"id": "N1", "level": "P1", "location": "文件:行号", ...}],
    "4_质量评估": {"overall": "...", "files": [...]},
    "5_收敛判定": {"p0_count": 0, "p1_count": 2, "verdict": "可推进"},
    "6_下一步": ["处理 P1-1"]
  },
  "raw_report": "Kimi 返回完整 Markdown",
  "report_path": "docs/审核报告/审核报告_Step{N}_{文件}_{时间戳}.md",
  "kimi_model": "moonshot-v1-32k"
}
```

### 6.3 build_checklist 返回结构

```json
{
  "step": 4,
  "step_label": "拆分任务层",
  "review_type": "文档审查",
  "checklist": [{"id": "4.1", "category": "...", "item": "...", "weight": "P0"}],
  "deliverables": ["docs/v1_xxx/任务拆解.md"],
  "total_items": 25,
  "p0_count": 1,
  "p1_count": 22,
  "p2_count": 2
}
```

## 7. 部署架构

MCP 服务通过 stdio 传输，由 Claude Code 按需启动：

```
Claude Code 启动
  → 读取 .claude/mcp.json
    → python -m mcp.run mcp.server
      → stdio JSON-RPC
        → 工具就绪
```

- 无需独立进程管理
- 随 Claude Code 生命周期自动启动/停止
- Kimi API Key 在首次调用时从 Keychain 按需读取
