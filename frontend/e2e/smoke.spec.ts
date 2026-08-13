import { test, expect } from '@playwright/test'

/**
 * 冒烟测试 —— 核心链路（占位模板，新项目按真实业务替换）
 *
 * 规范依据：
 *   - docs/前端开发规范.md §6.2（E2E 覆盖：9 类维度 + 深度断言标准）
 *   - docs/审查要点.md §6.7（冒烟强制：smoke.spec.ts 存在、/api/health、1-2 条主流程）
 *
 * 运行环境（先查 docs/other/环境速查卡.md 核实真实端口后替换）：
 *   - 前端 Next.js dev server：baseURL（见 playwright.config.ts）
 *   - 后端 FastAPI：BACKEND（本文件底部常量，默认 8000）
 *   - 若 next.config 设了 basePath/trailingSlash，导航需带前缀与斜杠
 *
 * 铁律：
 *   - 先验后标：写测试前先 curl 核实真实 API 契约（字段名/值格式/状态码），
 *     用例基于事实而非假设；把核实到的事实写进本文件头注释
 *   - 写操作一律 page.route mock 后端，避免污染真实数据、保证可重复运行
 *   - 用 waitFor 真实事件等待，禁止固定 sleep
 */

const BACKEND = process.env.PW_BACKEND_BASE ?? 'http://localhost:8070'
// TODO: 替换为真实业务标识符格式，例：/^Q-[A-Z]{2}-[A-Z]{2}-\d+$/
const ID_RE = /^[A-Z]+-\d+$/

// 1. 健康基线（审查要点 §6.7 强制项：关键端点 /api/health 返回 200）
test('健康检查：后端 /api/health 返回 200', async ({ request }) => {
  const res = await request.get(`${BACKEND}/api/health`)
  expect(res.status()).toBe(200)
  const body = await res.json()
  // TODO: 按真实契约断言业务码与字段，例如 expect(body.code).toBe(0)
})

// 2. 核心主流程（happy path）—— 占位模板，替换为真实业务旅程
test('核心主流程：<业务动作> 端到端走通', async ({ page }) => {
  await page.goto('/<route>')
  // 骨架渲染（不白屏）
  await expect(page.getByRole('heading', { name: '<页面名>' })).toBeVisible()

  // TODO: 读数据 → 断言渲染出具体业务值（正则/精确文案/count，而非仅存在性），例：
  // await expect(page.getByText(ID_RE).first()).toBeVisible({ timeout: 15000 })

  // TODO: 操作 → 断言状态变迁（提交后清空/按钮恢复 enabled/列表刷新），例：
  // await expect(page.getByPlaceholder('<输入框>')).toHaveValue('', { timeout: 10000 })
  // await expect(page.getByRole('button', { name: '提交', exact: true })).toBeEnabled()
})

// 3. 错误处理 —— 后端不可用 → 前端友好提示 + 可恢复（不白屏）
test('错误处理：<数据接口> 不可用时显示错误提示与重试（不白屏）', async ({ page }) => {
  // 拦截数据接口，模拟后端 500，不污染真实数据
  await page.route('**/api/<resource>**', (route) =>
    route.fulfill({
      status: 500,
      contentType: 'application/json',
      body: JSON.stringify({ code: 1, message: 'mock 后端不可用', data: null }),
    }),
  )

  await page.goto('/<route>')
  // 页面骨架仍在（不白屏）
  await expect(page.getByRole('heading', { name: '<页面名>' })).toBeVisible()

  // 错误提示 + 重试按钮（用户可主动恢复）
  await expect(page.locator('div.text-red-600').first()).toBeVisible({ timeout: 10000 })
  await expect(page.getByRole('button', { name: '重试', exact: true })).toBeVisible()

  // 数据加载失败 → 不应渲染出任何业务数据
  await expect(page.getByText(ID_RE)).toHaveCount(0)
})
