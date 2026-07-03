# V1_MCP_需求文档

> 版本：V1.0 | 日期：2026-06-04 | 状态：定稿
> 对应 Step 0 交付物：整体方案 V2.0 + 总体规划 V1.0

---

## 1. 项目概述

本迭代（V1_MCP）为 `_project-template` 新增交叉审查 MCP 服务，用 Kimi 作为固定审查者，按 8 步流程的 Step 编号自动构建审查清单并输出标准化审查报告。

## 2. 功能需求

### R1 — 审查清单构建（build_checklist）

**优先级**：P0

**描述**：根据 Step 编号（0-7）+ 交付物列表 + 项目 TYPE，从 `docs/审查要点.md` 中提取对应章节的结构化审查清单。

**业务规则**：
- 按 Step 编号匹配 `docs/审查要点.md` 中的 `## Step N —` 章节
- 根据 project_type 裁剪：`MULTI_SERVICE` 跳过前端检查项，`DOCS` 跳过代码检查项
- 每个检查项附优先级（P0/P1/P2），判定规则见 `docs/审查要点.md` 问题分级标准
- 返回结构化 JSON（含 step_label / review_type / checklist / p0_count / p1_count / p2_count）

### R2 — 项目上下文生成（build_context）

**优先级**：P0

**描述**：在送审前自动生成项目摘要+阶段说明+上游文档摘要，让 Kimi 理解项目和当前阶段。

**业务规则**：
- 读取 `项目定位声明.md` 提取核心定位（前 500 字）
- 读取 `CLAUDE.md` 提取 TYPE 声明
- 根据 step 编号返回对应阶段的上下文（step_name / position / what_this_step_produces / what_next_step_needs）
- 自动查找上游文档并生成 300 字摘要
- Step 0 无上游依赖，返回"本步骤为项目起点"

### R3 — 交叉审查流水线（cross_check）

**优先级**：P0

**描述**：编排完整审查流水线：构建上下文→构建清单→读取文件→选角色→调 Kimi→解析报告→归档。

**业务规则**：
- 按 7 步流水线执行：build_context → build_checklist → 读取交付物 → 读取上游 → 选角色 System Prompt → 调 Kimi → 解析报告 → 归档
- Step 0 使用双视角审查（产品专家+项目总监），Step 1-7 使用对应单一角色
- Kimi 调用失败时返回错误报告（不抛异常中断流程）
- 审查报告输出标准 6 段式结构（修复确认→验证详情→新增问题→质量评估→收敛判定→下一步）
- 报告自动归档到 `docs/审核报告/`

### R4 — 模式提炼（extract_patterns）

**优先级**：P1

**描述**：分析多份历史审查报告，提炼可复用的审查要点模式。

**业务规则**：
- 读取指定路径的审查报告 Markdown 文件
- 发送给 Kimi，要求按"问题类型"聚类分析
- `min_occurrence` 参数：最小出现次数阈值（默认 2），**只输出出现次数 ≥ 阈值的模式**。阈值为 1 时输出所有问题，阈值越大越精炼
- 识别出的模式含：问题描述、出现次数、根因分析、防范建议、通用性标记（跨项目通用/技术栈相关/项目特有）
- 建议更新 `docs/审查要点.md` 的历史教训索引（标注 Step 编号 + 审查清单增加建议）
- Kimi 返回无法解析为 JSON 时，在 `new_historical_lessons` 中保留原始响应文本，不丢数据
- 数据来源：`docs/审核报告/` 目录下的历史审查报告，无外部 API 依赖
- 权限：只读操作，不修改任何文件，仅输出建议

**正常流程**：
1. 读取指定报告文件 → 2. 组装 System Prompt（聚类分析指令） + User Prompt（报告全文） → 3. 发送 Kimi → 4. 解析 JSON 响应 → 5. 返回结构化模式列表

**异常流程**：
- 文件不存在 → 返回 `[文件不存在: {path}]` 标记，继续处理其他文件
- Kimi 调用失败 → 返回 error 信息 + 空 patterns
- JSON 解析失败 → 保留原始响应到 `new_historical_lessons`，不中断流程

**极限情况**：
- 单份报告超 8000 字符 → 截断至 8000 字符后发送
- 0 份报告 → 返回空 patterns 列表

## 3. 非功能需求

### 3.1 安全

- Kimi API Key 通过 macOS Keychain 读取（L3 级别），不写入代码或 .env
- API Key 读取失败时给出明确的 Keychain 存入指令

### 3.2 性能

- 单文件审查清单构建 < 100ms
- Kimi 调用超时由底层 OpenAI SDK 处理

### 3.3 可维护性

- 审查角色 System Prompt 集中在 `cross_check.py` 中管理
- 阶段上下文定义集中在 `context.py` 中管理
- 审查清单解析逻辑不依赖外部服务

## 4. 排除项

| 排除项 | 原因 | 何时做 |
|--------|------|--------|
| 支持 Kimi 以外的 LLM 审查者 | 先用单一审查者验证流程 | V1.1 |
| 审查报告自动修复建议执行 | 保持审查与修复分离 | V1.2 |
| Streamable HTTP 传输模式 | stdio 已满足本地使用 | 按需 |
| Web UI 审查面板 | 命令行+IDE 已覆盖使用场景 | 按需 |

## 5. 优先级汇总

| 编号 | 名称 | 优先级 |
|------|------|--------|
| R1 | build_checklist | P0 |
| R2 | build_context | P0 |
| R3 | cross_check | P0 |
| R4 | extract_patterns | P1 |
