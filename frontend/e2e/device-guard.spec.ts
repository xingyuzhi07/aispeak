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
