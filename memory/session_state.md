# 会话状态

> L1 会话书签，每次会话结束时更新。

## 当前进度

- 当前 Step: Step 0 — 项目定义层（自审通过，等待人工确认闸门）
- 最后完成: 项目开项全流程 — 定位声明、整体方案、总体规划、CLAUDE.md、闸门、端口注册、记忆系统

## 待办列表

1. ✅ 项目定位声明填写
2. ✅ 整体方案_ontology_V1.0.md
3. ✅ 总体规划_ontology_V1.0.md
4. ✅ CLAUDE.md 项目信息更新
5. ✅ .iteration-gates.json 初始化
6. ✅ .port-segment 注册（段号 08）
7. ✅ 端口注册表更新
8. ✅ 活跃项目列表更新
9. ✅ Step 0 自审（8/8 ✅，P0=0）
10. ⏳ Step 0 闸门确认（人工）← 下一步

## 下一步操作

1. 人工确认 Step 0 闸门，更新 `.iteration-gates.json` Step 0 `confirmed_by`
2. 进入 Step 1 — 需求固化层，输出 `docs/结构化需求文档.md`
3. Step 1 前读 `docs/审查要点.md` Step 1 章节

## 最近修改

### 开项会话（2026-07-03）
- 从 _project-template 复制模版到 ontology/
- 填写项目定位声明：本体论管理引擎，五大功能域，SaaS+本地化双部署
- 创建整体方案_ontology_V1.0.md：业务架构、技术选型（FastAPI+Next.js+图DB+向量DB）、7项关键决策、6项不做什么
- 创建总体规划_ontology_V1.0.md：V1.0 MVP 范围（本体建设+存储+推理+管理后台，2-3月）、迭代路线图
- 更新 CLAUDE.md header：项目名 + 技术栈
- 端口段号 08：前端3070 / 后端8070 / Nginx 8150
- 清理 10 个模版专有文档 → docs/archive/
- Step 0 自审 8/8 ✅

## 注意事项

- 审查模式：标准审查（每步过渡均审查）
- Step 0/1/2/7 的方向性决策必须人工确认，不得自动推进
- L2 凭证（API Key）统一存 macOS Keychain
