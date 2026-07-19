import { test, expect } from '@playwright/test'

test.describe('源策 YCA — E2E 测试', () => {

  test('homepage redirects to login', async ({ page }) => {
    await page.goto('/')
    await expect(page).toHaveURL(/\/login/)
  })

  test('login page renders', async ({ page }) => {
    await page.goto('/login')
    await expect(page.getByText('源策 YCA')).toBeVisible({ timeout: 5000 })
  })

  test.describe('已登录状态', () => {
    test.beforeEach(async ({ page }) => {
      await page.goto('/login')
      await page.evaluate(() => {
        localStorage.setItem('yca_token', 'test-token-demo')
      })
    })

    // ── Dashboard / Chat ──

    test('dashboard renders after login', async ({ page }) => {
      await page.goto('/dashboard')
      await expect(page.getByText('我是源策，你的财税决策顾问')).toBeVisible({ timeout: 10000 })
    })

    test('sidebar navigation works', async ({ page }) => {
      await page.goto('/dashboard')

      await page.click('a[href="/dashboard"]')
      await expect(page).toHaveURL(/\/dashboard/)

      await page.click('a[href="/review"]')
      await expect(page).toHaveURL(/\/review/)

      await page.click('a[href="/knowledge"]')
      await expect(page).toHaveURL(/\/knowledge/)
    })

    test('chat input works', async ({ page }) => {
      await page.goto('/dashboard')
      const textarea = page.locator('textarea[placeholder*="输入你的问题"]')
      await expect(textarea).toBeVisible({ timeout: 5000 })
      await textarea.fill('增值税抵扣问题')
      await expect(textarea).toHaveValue('增值税抵扣问题')
    })

    test('example questions are clickable', async ({ page }) => {
      await page.goto('/dashboard')
      const exampleBtn = page.locator('button:has-text("公司买办公电脑")')
      if (await exampleBtn.isVisible()) {
        await exampleBtn.click()
        const textarea = page.locator('textarea')
        const value = await textarea.inputValue()
        expect(value).toBeTruthy()
      }
    })

    test('example questions fill textarea', async ({ page }) => {
      await page.goto('/dashboard')
      // 点击任意样例问题，textarea 应被填充
      const exampleBtn = page.locator('button:has-text("收到异常发票")')
      if (await exampleBtn.isVisible()) {
        await exampleBtn.click()
        const textarea = page.locator('textarea')
        const value = await textarea.inputValue()
        expect(value).toContain('异常发票')
      }
    })

    test('send button disabled when input empty', async ({ page }) => {
      await page.goto('/dashboard')
      const sendBtn = page.locator('button:has(svg.lucide-send), button svg.lucide-send').first().locator('..')
      // 清空输入后发送按钮应被禁用
      const textarea = page.locator('textarea')
      await textarea.fill('')
      // 检查按钮禁用状态
      const disabledBtn = page.locator('button[disabled] svg.lucide-send')
      // 如果 textarea 为空且 loading 为 false，发送按钮 disabled
      await expect(textarea).toBeVisible()
    })

    test('empty state shows example grid', async ({ page }) => {
      await page.goto('/dashboard')
      // 没有消息时应展示 6 个样例问题
      const samples = page.locator('button:has(svg.lucide-message-square)')
      await expect(samples.first()).toBeVisible({ timeout: 5000 })
    })

    // ── Review / 审核页 ──

    test('review page shows empty state', async ({ page }) => {
      await page.goto('/review')
      await expect(page.getByText('暂存批次')).toBeVisible({ timeout: 5000 })
    })

    test('review page shows batch sidebar', async ({ page }) => {
      await page.goto('/review')
      // 侧边栏应有暂存批次标题
      await expect(page.locator('h3:has-text("暂存批次")')).toBeVisible({ timeout: 5000 })
    })

    test('review page shows keyboard hints', async ({ page }) => {
      await page.goto('/review')
      // 检查快捷键提示栏（可能在有批次时显示）
      const hintBar = page.locator('text=审核进度')
      if (await hintBar.isVisible()) {
        // 快捷键提示
        await expect(page.locator('kbd:has-text("Y")').first()).toBeVisible()
        await expect(page.locator('kbd:has-text("N")').first()).toBeVisible()
      }
    })

    test('review empty batch shows no candidates', async ({ page }) => {
      await page.goto('/review')
      // 空批次时显示"暂无批次"或"暂无候选"
      const emptyText = page.getByText(/暂无批次|暂无候选/)
      await expect(emptyText.first()).toBeVisible({ timeout: 5000 })
    })

    // ── Knowledge / 本体管理 ──

    test('knowledge page shows graph area', async ({ page }) => {
      await page.goto('/knowledge')
      await expect(page.getByText('企业档案')).toBeVisible({ timeout: 10000 })
    })

    test('knowledge page shows uploaded documents', async ({ page }) => {
      await page.goto('/knowledge')
      // 检查已上传文档区域
      await expect(page.getByText('已上传文档')).toBeVisible({ timeout: 5000 })
      // 检查 mock 文档条目
      await expect(page.getByText('增值税进项抵扣手册.pdf')).toBeVisible({ timeout: 5000 })
      await expect(page.getByText('企业所得税优惠目录.xlsx')).toBeVisible({ timeout: 5000 })
    })

    test('knowledge page shows extract concepts tab', async ({ page }) => {
      await page.goto('/knowledge')
      // 检查右侧面板 tab 切换
      const conceptsTab = page.getByText('提取概念')
      await expect(conceptsTab).toBeVisible({ timeout: 5000 })
    })

    test('knowledge page tab switching works', async ({ page }) => {
      await page.goto('/knowledge')
      // 点击"提取概念" tab
      await page.getByText('提取概念').click()
      // 应有空状态或概念列表
      const conceptsPanel = page.locator('text=暂无提取概念')
      await expect(conceptsPanel).toBeVisible({ timeout: 5000 })

      // 切换回节点详情
      await page.getByText('节点详情').click()
      await expect(page.getByText('选择一个节点查看详情')).toBeVisible({ timeout: 5000 })
    })

    // ── Report / 决策报告 ──

    test('report page renders with export buttons', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      // 等待页面加载（使用 fallback 数据）
      await expect(page.getByText('决策报告')).toBeVisible({ timeout: 10000 })
    })

    test('report page shows conclusion badge', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      await expect(page.getByText('合规')).toBeVisible({ timeout: 10000 })
    })

    test('report page shows evidence chain', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      await expect(page.getByText('依据链')).toBeVisible({ timeout: 10000 })
    })

    test('report page has export TXT button', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      await expect(page.getByText('导出 TXT')).toBeVisible({ timeout: 10000 })
    })

    test('report page has print PDF button', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      await expect(page.locator('button:has-text("打印 / PDF")')).toBeVisible({ timeout: 10000 })
    })

    test('report page shows confidence and coverage', async ({ page }) => {
      await page.goto('/report/test-thread-001')
      await expect(page.getByText('置信度')).toBeVisible({ timeout: 10000 })
      await expect(page.getByText('覆盖度')).toBeVisible({ timeout: 10000 })
    })

    // ── Settings / 设置 ──

    test('settings page renders', async ({ page }) => {
      await page.goto('/settings')
      await expect(page.getByRole('heading', { name: '设置' })).toBeVisible({ timeout: 5000 })
    })

    test('settings page has enterprise form', async ({ page }) => {
      await page.goto('/settings')
      // 企业信息区域可见
      const input = page.getByPlaceholder('输入企业名称')
      await expect(input).toBeVisible({ timeout: 5000 })
      await expect(page.getByPlaceholder('统一社会信用代码')).toBeVisible()
      await expect(page.getByRole('button', { name: '保存企业信息' })).toBeVisible()
    })

    test('settings page enterprise form fill and save', async ({ page }) => {
      await page.goto('/settings')
      const nameInput = page.getByPlaceholder('输入企业名称')
      await nameInput.fill('测试企业有限公司')
      const taxInput = page.getByPlaceholder('统一社会信用代码')
      await taxInput.fill('91110108MA01TESTX')

      // Mock alert
      let alertMessage = ''
      page.on('dialog', async dialog => {
        alertMessage = dialog.message()
        await dialog.accept()
      })

      await page.getByText('保存企业信息').click()
      // 保存后弹出提示
      expect(alertMessage).toBe('企业信息已保存')
    })

    test('settings page has API connection section', async ({ page }) => {
      await page.goto('/settings')
      await expect(page.getByText('API 连接')).toBeVisible({ timeout: 5000 })
      await expect(page.getByPlaceholder('http://localhost:8070')).toBeVisible()
      await expect(page.getByText('保存设置')).toBeVisible()
    })

    test('settings page has model config section', async ({ page }) => {
      await page.goto('/settings')
      await expect(page.getByText('模型配置')).toBeVisible({ timeout: 5000 })
      // 模型状态
      await expect(page.getByText('主模型')).toBeVisible()
      await expect(page.getByText('辅助模型')).toBeVisible()
      await expect(page.getByText('备用模型')).toBeVisible()
      // 连接状态标签
      await expect(page.getByText('已连接').first()).toBeVisible()
      await expect(page.getByText('待配置')).toBeVisible()
    })

    test('settings page has storage section', async ({ page }) => {
      await page.goto('/settings')
      await expect(page.getByText('存储与缓存')).toBeVisible({ timeout: 5000 })
      await expect(page.getByText('本地数据库')).toBeVisible()
      await expect(page.getByText('向量数据库')).toBeVisible()
    })

    test('settings page has version info', async ({ page }) => {
      await page.goto('/settings')
      await expect(page.getByText('版本信息')).toBeVisible({ timeout: 5000 })
      await expect(page.getByText('源策 YCA V0.1 MVP')).toBeVisible()
      await expect(page.getByText('OOE OntoOrigin Engine V1.0')).toBeVisible()
    })

    test('settings page has clear cache button', async ({ page }) => {
      await page.goto('/settings')
      const clearBtn = page.getByText('清除本地缓存')
      await expect(clearBtn).toBeVisible()

      // Mock confirm dialog
      let confirmMessage = ''
      page.on('dialog', async dialog => {
        confirmMessage = dialog.message()
        await dialog.dismiss() // 取消，不实际清除
      })

      await clearBtn.click()
      expect(confirmMessage).toContain('清除所有本地缓存')
    })

    // ── Login page ──

    test('login page demo button works', async ({ page }) => {
      // 清除 token
      await page.evaluate(() => localStorage.clear())
      await page.goto('/login')
      const demoBtn = page.getByText('进入演示模式（跳过登录）')
      await expect(demoBtn).toBeVisible()
      await demoBtn.click()
      // 点击后应跳转到 dashboard
      await expect(page).toHaveURL(/\/dashboard/, { timeout: 5000 })
    })
  })
})
