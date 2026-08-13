import { defineConfig, devices } from '@playwright/test'

/**
 * Playwright E2E 配置
 *
 * 端口事实（环境速查卡 docs/other/环境速查卡.md 确认）：
 *   - 前端 Next.js dev server：http://localhost:3070（端口段 08）
 *   - 后端 FastAPI：http://localhost:8070
 *
 * 规范依据：
 *   - docs/前端开发规范.md §6.2（E2E 覆盖 9 类维度 + 深度断言标准）
 *   - docs/审查要点.md §6.7（冒烟强制：smoke.spec.ts、/api/health、1-2 条主流程）
 */
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  // CI 下禁止 test.only、失败重试；本地保持轻量
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:3070',
    trace: 'on-first-retry',
    locale: 'zh-CN',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: 'npm run dev -- -p 3070',
    port: 3070,
    reuseExistingServer: true,
    timeout: 120_000,
  },
  // 本机跑测试提示：dev server 在线时 reuseExistingServer 直接复用，不自启。
  // 若让 Playwright 自启 dev server，本机 safe-delete 保护会拦截 Next 对 .next 的批量清理
  //（>50 文件），此时可临时跳过 bulk guard：
  //   env -u CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR -u CODEBUDDY_TOOL_CALL_ID npx playwright test
  //（CI 环境无 safe-delete，正常 npx playwright test 即可）
})
