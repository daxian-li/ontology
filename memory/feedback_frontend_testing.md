---
name: feedback-frontend-testing
description: 前端修改后必须打开浏览器验证，不能只跑 pytest
metadata:
  type: feedback
---

任何涉及前端的变更（HTML/CSS/JS 模板、前端组件、样式、交互逻辑），完成后必须：
1. 打开浏览器查看页面渲染
2. 验证所有页面/tab 切换正常
3. 检查控制台无 JS 报错
4. 交互操作按验收标准走一遍

**Why:** pytest 覆盖不了前端问题。多次出现后端全绿但前端白屏、JS 报错。

**How to apply:** 代码修改涉及前端内容，必须先启动服务并用浏览器验证，再报告完成。
