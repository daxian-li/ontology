# 发版说明

> 每次发版时在 `deploy/发版流程.md` 指引下自动生成并整理。
> 最新版本置于最上方。

---

## v3.1.0 (2026-06-04)

### MCP 交叉审查服务（Phase E）

- **新增** `mcp/` 交叉审查 MCP 服务（4 个工具：build_checklist / build_context / cross_check / extract_patterns）
- **新增** Kimi API 客户端（OpenAI 兼容接口，Keychain 读取 API Key）
- **新增** Step 0 审查清单（产品专家+项目总监双视角）
- **变更** 7步→8步流程（Step 0 刚性前置）
- **变更** `.iteration-gates.json` 升级为 V2.0，含 version_mode 和完整 Step 0 闸门
- **新增** `docs/v1_mcp/` 迭代文档（需求+架构）
- **新增** `docs/审核报告/` 目录及首份 Step 0 审查报告
- **修复** `docs/开项检查清单.md` 与 Step 0 分工明确
- **修复** `使用说明.md` 更新为 8 步流程
- **新增** 22 个 MCP 单元测试（纯内存，0.28s）
- **新增** `.claude/mcp.json` MCP 服务注册配置

## v3.0.0 (2026-06-04)

### 审查体系升级
- feat: 审查要点 V3.0 — 四维→五维模型（+可追溯性）、审查类型分层（文档/代码）、5个专项审查板块、14条历史教训索引、审查报告6段式输出规范
- refactor: 自审阅→审查 全局术语统一（12+ 文件更新）
- docs: 审查要点.md 新建，自审阅要点.md 删除

### 宪法与闸门
- refactor: CLAUDE.md 宪法纯化 — 去进程化、7步细化（含Step 3审查要求）、安全约束（L0-L3+SSH密钥）、备份约束、TYPE声明
- feat: .iteration-gates.json V2 — 新增 Step 0 项目初始化、cross_checks 交叉检查、review_section 引用
- docs: 开项检查清单.md 新建（27 项 Step 0 检查）

### 资源管理
- feat: TYPE 分类机制 — FULLSTACK/MULTI_SERVICE/DOCS 三类，含裁剪策略
- feat: 密钥分级管理 L0-L3 — 凭证管理清单 + .gitignore 密钥排除
- feat: 备份方案 — Git 双远程（GitHub+Gitee）+ 百度网盘每周快照
- docs: 跨项目资源总览.md 模板

### 合规升级
- refactor: 模版合规自检清单 49→60 项，编号修复，新增 TYPE 差异化 + 安全/备份检查
- docs: 文档体系标准、整体方案、方法论、使用说明等同步更新

---

## v2.0.0 (2026-06-03)

### 流程强化
- feat: 反模式表嵌入 Step 4/5/6 自审阅 — 给 AI 堵借口的强制执行机制
- feat: 任务粒度标准 — Step 4 每个子步 2-5 分钟，禁止 TBD 占位符
- feat: code-simplification 11 项检查 — 深度嵌套/长函数/冗余/命名/三元嵌套/布尔参数/死代码/过度抽象等
- feat: 垂直切片要求 — 任务按功能路径组织，不按技术层拆分
- feat: 安全三段式 — Step 7 Always Do / Ask First / Never Do 三级安全清单

### 规则强化
- feat: 先验后标规则 — "证据在前，断言在后"，禁止空口说"完成"

### 文档
- docs: 整体方案升版 V2.0，V1.0 移入 archive/
- docs: 自审阅要点新增反模式表 + code-simplification + 垂直切片 + 安全三段式
- docs: 方法论文档补充 code-simplification 和垂直切片说明
- docs: 模版合规自检清单升级 49 项，新增 V2.0 附加项

## v1.1.0 (2026-05-28)

### 文档标准化
- docs: 文档命名规范统一（内容_项目名_V版本 / 固定名）
- docs: 新增经验汇入指南、向模版学习Prompt模板、项目体检报告
- docs: 新增常见踩坑记录增强结构

### 流程改进
- docs: 踩坑记录规则追加到 CLAUDE.md

## v1.0.0 (2026-05-17)

### 新功能
- feat: 一键开项包 MVP 发布
- feat: 7 步标准化流程定义
- feat: 完整的 CLAUDE.md 配置模版
- feat: docs/ 文档体系标准 + 目录骨架

### 文档
- docs: 初始化项目文档体系
