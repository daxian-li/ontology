# 会话状态

> L1 会话书签，每次会话结束时更新。

## 当前进度

- 当前 Step: 跨项目资源管理规范化 / 踩坑记录机制修复
- 最后完成: CLAUDE.md 五条铁律体系建立，"先查坑再动手"机制落地到模版和 tax-coach-eval

## 待办列表

### 跨项目资源管理（本次会话）
1. ✅ 跨项目合规审计：所有项目凭证/资源管理现状扫描
2. ✅ P0：5 个正式项目 CLAUDE.md 添加安全约束板块（SSH + L0-L3 凭证分级）
3. ✅ P1：tax-coach-eval 标准化（.env.example + 非标项目标注）
4. ✅ P1：Claw/StableQuant 确认为未开项状态（空目录，无需 CLAUDE.md）
5. ✅ API Key 安全管理：创建 `scripts/load-env.sh`，从 Keychain 统一加载 L2 凭证
6. ✅ 清理 solution-management/tax-coach-eval .env 中的明文 DEEPSEEK_API_KEY
7. ✅ 更新所有项目 CLAUDE.md 启动命令（加 `source ../scripts/load-env.sh`）
8. ⏸️ P2：33 个会话目录清理（用户选择暂不处理）

### 跨模型审查体系（上次会话）
1. ✅ 决定审查模型：Builder = Qwen 3.7 Max，Reviewer = **DeepSeek V4**
2. ✅ DeepSeek API Key 已存入 Keychain（`deepseek-api-key / mcp-review`），连通性验证通过
3. **端到端审查测试**：`python3.10 ~/.claude/review-engine/review.py --step 0 --deliverables "docs/整体方案_一键开项包_V2.0.md" "docs/总体规划_一键开项包_V1.0.md" --project-root .`
4. 集成到 8 步流程（各 Step 完成后自动触发审查）
5. **MemPalace project_template 重新 mining**：4162 条记录被误删，需执行 `mempalace mine ~/.claude/projects/-Users-huage-WorkBuddy-_project-template/ --mode convos --wing project_template`

## 最近修改

### 本次会话（2026-06-14）
- **踩坑记录机制修复**（核心改进）：
  - `_project-template/CLAUDE.md`：四条铁律→五条，新增"先查坑再动手"；踩坑规则加入"编码前查"义务
  - `_project-template/docs/常见踩坑记录.md`：格式模板新增"触发条件"必填字段，4条存量记录补填
  - `tax-coach-eval/CLAUDE.md`：518→167行瘦身（砍掉68%），详细红线/命令/端口/页面表格全部迁出
  - `tax-coach-eval/docs/模块红线速查.md`：新建，收纳8组模块级红线+数据库表结构+七步法规范
  - `tax-coach-eval/docs/other/环境速查卡.md`：补入全部命令、端口管理表、前端页面表
  - `tax-coach-eval/docs/other/踩坑记录.md`：从空骨架→4条实际记录（ChromaDB崩溃/方案偏差/API网关/审查8轮），每条带触发条件

### 上次会话（2026-06-12）
- 新增 `WorkBuddy/scripts/load-env.sh`：从 Keychain 加载 L2 凭证到环境变量
- 修改 `solution-management/.env`：删除明文 DEEPSEEK_API_KEY，加注释指向 Keychain
- 修改 `tax-coach-eval/.env`：删除明文 DEEPSEEK_API_KEY，加注释指向 Keychain
- 新增 `tax-coach-eval/.env.example`：占位符模板
- 修改 5 个项目 CLAUDE.md：添加安全约束板块（SSH + L0-L3 凭证分级表）
- 修改 3 个项目 + 模版 CLAUDE.md：L2 行改为 Keychain，启动命令前加 `source ../scripts/load-env.sh`
- 修改 `_project-template/CLAUDE.md`：添加 Keychain 操作命令（add/find/delete）

### 上次会话
- 全局审查引擎（`~/.claude/review-engine/`）全部 GLM→DeepSeek 引用修正
- SKILL.md 全面更新
- Builder 模型标注更新为 Qwen 3.7 Max

## 注意事项

### API Key 管理（本次会话新增）
- L2 凭证（API Key）统一存 macOS Keychain，禁止明文 `.env`
- 各项目启动前执行 `source ../scripts/load-env.sh` 从 Keychain 加载
- Keychain 操作：`security add/find/delete-generic-password -s "deepseek-api-key"`

### 全局审查引擎（上次会话）
- 位于 `~/.claude/review-engine/`，所有项目共用
- 客户端用 Anthropic 协议（urllib 直连，零外部依赖）
- `glm_client.py` / `glm_review` 为历史遗留的模块名/函数名，内部实现已切换为 DeepSeek
- 飞书 L1 暂停中，Loop 未注册
