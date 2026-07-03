# 飞书衔接配置指南

> 版本：V1.0 | 日期：2026-06-07
> 手机侧协作入口，对标 Boris Cherny 的"手机 + Claude Code App"工作流

---

## 1. 架构

```
手机飞书 ←→ 飞书 Bot (Webhook) ←→ Claude Code Loop
```

三级能力：

| 级别 | 能力 | 状态 |
|------|------|------|
| L1 | 通知推送（闸门/审查/Loop/告警） | V2.1 首批 |
| L2 | 指令接收（飞书消息触发操作） | 后续迭代 |
| L3 | 移动审批（飞书卡片交互） | 后续迭代 |

---

## 2. L1 通知推送配置

### 2.1 创建飞书 Bot

1. 打开飞书 → 工作台 → 飞书机器人助手
2. 创建自定义机器人 → 获取 Webhook URL
3. 将 URL 写入项目 `.env`：
   ```
   FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/xxx
   ```

### 2.2 注册推送 Loop

```
/loop 33m "读取 .claude/feishu/event_queue.json，
如果有未推送事件且超过1条，通过飞书 Webhook 批量发送"
```

### 2.3 推送事件类型

| 事件 | 触发条件 | 消息内容 |
|------|---------|---------|
| 闸门确认 | `confirmed_by` 字段变更 | "Step N {名称} 审查通过 ✅ → 下一步: Step N+1" |
| 审查报告 | P0>0 立即推；P0=0 汇总推 | "P0:{n} P1:{n} P2:{n} 收敛:✅/❌" |
| Ralph 完成 | completion-promise 触发 | "Ralph Loop 完成: {任务名}，共 {n} 轮" |
| Ralph 超时 | max-iterations 达到 | "Ralph Loop 超时: {任务名}，最后状态: ..." |
| 版本发布 | Step 7 confirmed | "V{N} 发布上线 🚀" |
| 记忆异常 | MemPalace 索引异常 | "MemPalace 索引异常，需手动 repair" |
| 对话未归档 | 最后归档 > 24h | "对话已 {n} 小时未归档到 conversations/" |

### 2.4 事件队列格式

`.claude/feishu/event_queue.json`：
```json
{
  "events": [
    {
      "id": "evt_001",
      "type": "gate_confirmed",
      "severity": "info",
      "timestamp": "2026-06-07T14:30:00+08:00",
      "message": "Step 5 编码审查通过 ✅",
      "detail": "P0:0 P1:1 P2:2 | 收敛:✅ | 下一步: Step 6",
      "pushed": false
    }
  ]
}
```

### 2.5 飞书消息格式

```bash
curl -X POST "$FEISHU_WEBHOOK" \
  -H "Content-Type: application/json" \
  -d '{
    "msg_type": "text",
    "content": {
      "text": "📢 闸门变更\nStep 5 编码审查通过 ✅\nP0:0 P1:1 P2:2\n下一步: Step 6 标准化测试"
    }
  }'
```

---

## 3. L2 指令接收（规划中）

飞书消息 → Bot Webhook → Loop 解析 → Claude Code 执行

计划支持指令：
```
/status     → 项目进度摘要
/review N   → 触发 Step N 审查
/gates      → 闸门状态表
/todo       → 待办 TOP 5
/health     → 系统健康检查
```

---

## 4. L3 移动审批（规划中）

飞书消息卡片 → 点击按钮 → 飞书回调 → 更新闸门

```
┌─────────────────────────────┐
│ Step 5 编码审查报告          │
│ P0: 0  P1: 1  P2: 2        │
│ 收敛判定: ✅ 可推进           │
│ [确认推进] [查看详情] [驳回]  │
└─────────────────────────────┘
```

---

## 5. 安全注意事项

- Webhook URL 属于 L1 低敏凭证，存储在项目 `.env` 中（已 gitignored）
- 飞书 Bot 不要加入公开群组，仅个人使用
- 消息内容不含 L2/L3 敏感信息（密钥、密码等）
- 事件队列文件定期清理（保留最近 7 天）
