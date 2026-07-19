# 会话状态

> L1 会话书签，每次会话结束时更新。

## 当前进度

- 当前 Step: Step 6 — 标准化测试层（V1.1 编码完成，221 tests 全部通过）
- 最后完成: V1.1.1 DecisionCard 连线 actions 表（原型→后端→前端→验证完整闭环）

## V1.1 迭代完成状态

### 已完成的 6 个 Phase

| Phase | 内容 | 状态 |
|-------|------|:----:|
| Phase 0 | 原料勘探 — action_sources.json 15篇文章 | ✅ |
| Phase 1 | Schema 修复 — db_migrations.py + knowledge_blocks.credibility | ✅ |
| Phase 2 | TBox 补充 — regulation/tax_type/scenario/risk 种子数据 | ✅ |
| Phase 3 | Graph 补充 — 8 种边类型种子数据 | ✅ |
| Phase 4 | Actions 提取落地 — ActionService + API + 15条种子 | ✅ |
| Phase 5 | ABox 管线端到端 — test_abox_pipeline.py 8 tests | ✅ |
| Phase 6 | 前端 Actions 页面 — page.tsx + ActionsLayout + ActionCard | ✅ |

### V1.1.1 DecisionCard 连线 actions 表

| 文件 | 操作 | 内容 |
|------|------|------|
| `docs/.../前端视觉原型_ontology_V1.0.html` | 修改 | Screen 3+4 的 Action 区域升级为富 Action 卡片 |
| `app/services/deciding.py` | 修改 | 新增 `_enrich_actions()` + `_action_to_dict()`，build() 中连线 |
| `frontend/src/components/chat/DecisionCard.tsx` | 修改 | 新增 RichActionCard + SimpleActionItem 组件，isRichAction 类型守卫 |
| `frontend/src/types/api.ts` | 修改 | DecisionCardData 新增 actions 字段 |
| `docs/.../技术架构设计方案_ontology_V1.0.md` | 修改 | 追加 V1.1.1 原型变更章节 |

### 验证结果

- 221 tests passed, 0 failures
- TypeScript type check: 0 errors
- Frontend build: 成功

## 待办列表

- ⏳ Step 7: 迭代上线+维护层（安全加固 → Git Tag → 发版说明 → 部署）— **需人工确认**
- ⏳ 追读知北 3 篇（ERP Agent / SAP Joule / Palantir技术底座）
- ⏳ 复现正正AI杂说 GitHub Demo（Owlready2 + HermiT）

## 最近修改

### 改进面板重建 + md2html 修复（2026-07-19）

- `tools/improvement-dashboard/` 文件从 parallel session 恢复（server.py + static/index.html 未 commit 丢失，仅 data.json 幸存）
- server.py 第三次重写：左栏文章列表 → 点击进入左右分屏（原文 | 建议），sug-mini 卡片含状态下拉框可直接操作
- data.json 扩充至 25 条建议，对齐 `docs/improvements/INDEX.md`
- md2html() 修复：表格优先提取（`|...|` → `<table>`）、有序/无序列表分离包裹（`<ol>` vs `<ul>`）
- 用户自行迁移至 `_project-template`

### V1.1.1 DecisionCard 连线（2026-07-17）

**数据流**: `/api/ask` → `DecisionCardBuilder.build()` → `_enrich_actions()` → `Action` 表查询 → DecisionCard JSON → 前端 RichActionCard 渲染

**向后兼容**: 无匹配 Action 时降级为 LLM suggestions → SimpleActionItem 渲染

**富 Action 卡片结构**: action_type 彩色标签 + 编号步骤（自动/人工标注）+ 留存材料 chips + 前置条件标签（必填/可选）+ 执行影响 + 截止时间 + 权限 + 法规依据

### V1.1 6 Phase 编码（2026-07-16）

- 新建文件: `app/db_migrations.py`, `app/services/actions.py`, `app/api/actions.py`, `app/tests/test_actions.py`, `app/tests/test_abox_pipeline.py`, `data/seed_v11_data.py`, `data/action_sources.json`
- 新建前端: `frontend/src/app/(app)/actions/page.tsx`, `frontend/src/components/actions/ActionsLayout.tsx`, `frontend/src/components/actions/ActionCard.tsx`
- 修改: `app/main.py`（migration + actions router）, `data/seed_data.py`（v11 加载）, `frontend/src/components/layout/Sidebar.tsx`（+行动指引导航）, `frontend/src/types/api.ts`（+Action 类型）

## 注意事项

- 审查模式：标准审查（每步过渡均审查）
- Step 0/1/2/7 的方向性决策必须人工确认，不得自动推进
- 品牌：对外「源策 YCA」，对内「OOE 本源本体引擎」
- 策略：全部闭源 + 免费额度获客 + MCP 接口开放生态
- 周报：每周一 9:27 自动执行，cron 7天过期后需重新注册
- 飞书：WEBHOOK 未配置，事件缓存于 `.claude/feishu/event_queue.json`
- 改进建议库：`docs/improvements/INDEX.md` 11条建议
