# 循环配方库

> 项目循环配方库 | 版本：V1.0
> 使用方法：复制对应配方的命令到 Claude Code 中执行

---

## 配方索引

| # | 配方名 | 层级 | 用途 |
|---|--------|------|------|
| 1 | 会话衔接 | Basic Loop | 确保进度不丢 |
| 2 | 周期审查 | Basic Loop | 闸门检查不遗漏 |
| 3 | 记忆维护 | Basic Loop | 对话归档+索引更新 |
| 4 | 飞书通知 | Basic Loop | 关键事件推送到手机 |
| 5 | 编码自迭代 | Ralph Loop | Step 4→5→6 闭环 |
| 6 | 对抗验证 | Ralph + Dynamic | Builder+reviewer 独立审查 |

---

## 配方 1: 会话衔接（Basic Loop）

**目标**：确保 session_state.md 始终反映最新进度

**注册命令**：
```
/loop 在会话结束时: 检查 memory/session_state.md 中的进度/待办/最近修改文件是否与实际一致。如有未记录的变更，更新 session_state.md
```

**cron**: 无法表达"会话结束时"，建议在 .claude/settings.json 中配置 `afterQuery` hook：
```json
{
  "hooks": {
    "afterQuery": [
      {
        "matcher": "",
        "command": "python -c \"print('session_state check')\""
      }
    ]
  }
}
```

---

## 配方 2: 周期审查（Basic Loop）

**目标**：每 3 小时检查闸门和任务状态

**注册命令**：
```
/loop 3h "读取 .iteration-gates.json，检查每个 Step 的状态。
对 deliverable 已产出但 confirmed_by 为 null 的 Step，记录提醒。
对超过 24 小时未审查的 Step，推送到飞书通知。
更新 memory/session_state.md 中的待办列表。"
```

**cron**: `0 */3 * * *` → 改为 `7 */3 * * *`（避开整点）

---

## 配方 3: 记忆维护（Basic Loop）

**目标**：每日归档对话、保持 MemPalace 索引最新

**注册命令**：
```
/loop 7h "检查 memory/conversations/ 是否有昨天日期的 .md 文件。
如果没有，从最近 Claude Code 会话中提取对话要点，按格式写入。
运行 mempalace mine . --mode convos 更新 MemPalace 索引。"
```

**cron**: `7 7 * * *`

---

## 配方 4: 飞书通知（Basic Loop）

**目标**：关键事件推送到手机飞书

**前置条件**：配置 `.env` 中的 `FEISHU_WEBHOOK`，见 `.claude/feishu/README.md`

**注册命令**：
```
/loop 33m "读取 .claude/feishu/event_queue.json。
如果有 pushed=false 的事件:
  1. 按 severity 排序（alert > warning > info）
  2. 通过 curl POST FEISHU_WEBHOOK 发送
  3. 标记 pushed: true
如果队列为空，跳过。"
```

**cron**: `33 * * * *`

---

## 配方 5: 编码自迭代（Ralph Loop）

**目标**：Step 4→5→6 闭环，AI 编码完成后不停止，直到测试+审查全部通过

**前提**：
```bash
/plugin install ralph-loop@claude-plugins-official
```

**prompt.md**：
```markdown
# Ralph Agent Instructions

## Your Task
完成从任务拆解到测试通过的全流程。

范围: Step 4 拆解 → Step 5 编码 → Step 6 测试

## Workflow
1. 读取 任务看板.md，找到所有未完成的 Step 5 编码任务
2. 按优先级逐个完成编码，每个完成后自测并标记 ✅
3. 全部编码完成 → 运行全量测试（pytest）
4. 测试失败 → 修复代码 → 回到 3
5. 全部通过 → 调用 review-guard Agent 做对抗验证
6. 审查不通过（P0>0）→ 修复 P0 → 回到 5
7. 审查通过 → 更新闸门 confirmed_by
8. 检查 Step 5 和 Step 6 闸门是否全部 confirmed
   - 未全部 → 回到 1（可能有遗漏任务）
   - 全部 → 继续

## Completion Criteria
- 任务看板所有 Step 5 任务 = ✅
- pytest 全部通过
- Step 5 闸门 confirmed
- Step 6 闸门 confirmed

## Stop Condition
所有完成标准满足时，回复:
ALL_GATES_CONFIRMED
```

**启动命令**：
```
/ralph-loop --file .claude/loops/prompts/code-iterate.md \
  --completion-promise "ALL_GATES_CONFIRMED" \
  --max-iterations 50
```

---

## 配方 6: 对抗验证（Ralph + Dynamic Workflows）

**目标**：Builder 编码 → review-guard 独立审查 → 自动决策

**触发方式**：嵌在配方 5 的 Step 5 中，编码完成后自动调用

**Dynamic Workflows 脚本**：`.claude/workflows/adversarial-review.js`

**手动触发**：
```
使用 .claude/workflows/adversarial-review.js 创建一个 workflow，
审查 Step 5 的交付物
```

---

## 如何添加自定义配方

1. 确定配方层级（Basic / Ralph / Dynamic）
2. 在本文件追加配方条目
3. 测试（先用 `recurring: false` 测试一次）
4. 确认无误后注册为 `durable: true`

**配方模板**：
```markdown
## 配方 N: {名称}（{层级}）

**目标**：{一句话描述}

**注册命令**：
/loop {interval} "{prompt}"

**完成标准**（Ralph Loop 专属）：
- {标准1}
- {标准2}

**注意事项**：
- {注意点}
```
