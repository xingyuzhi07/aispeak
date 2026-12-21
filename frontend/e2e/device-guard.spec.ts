import { expect, test } from '@playwright/test'

test('new practice requires device completion while existing session is recoverable', async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.route('**/auth/v1/**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: '{"message":"offline"}' }))
  await page.goto('/#/login')
  await expect(page).toHaveURL(/#\/questions/)
  await page.goto('/#/practice/new')
  await expect(page).toHaveURL(/#\/device-check/)
  await page.goto('/#/practice/00000000-0000-0000-0000-000000000000')
  await expect(page).not.toHaveURL(/#\/device-check/)
  await expect(page.getByText(/Session not found|UNAUTHENTICATED|无法创建练习会话/)).toBeVisible()
})

test('passed device check is remembered for the next question without repeating authorization', async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.route('**/auth/v1/**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: '{"message":"offline"}' }))
  await page.goto('/#/login')
  await expect(page).toHaveURL(/#\/questions/)

  await page.locator('button[aria-label^="选择题目"]').first().click()
  await page.getByRole('button', { name: '检查设备并开始' }).click()
  await expect(page).toHaveURL(/#\/device-check/)
  await page.getByRole('button', { name: '开始检测' }).click()
  await expect(page.getByText('全部通过')).toBeVisible()
  await expect(page.getByRole('button', { name: '进入练习' })).toBeEnabled()
  const saved = await page.evaluate(() => localStorage.getItem('aispeak-device-readiness-v1'))
  expect(saved).toContain('demo@aispeak.cn')

  await page.getByRole('link', { name: '返回学习空间' }).click()
  await expect(page).toHaveURL(/#\/questions/)
  await page.locator('button[aria-label^="选择题目"]').first().click()
  await page.getByRole('button', { name: '检查设备并开始' }).click()
  await expect(page).toHaveURL(/#\/practice\/new/)
  await expect(page).not.toHaveURL(/#\/device-check/)
  await expect(page.getByText(/当前为本地演示模式，未连接真实练习服务/)).toBeVisible()
})
