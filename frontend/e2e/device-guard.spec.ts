import { expect, test } from '@playwright/test'

test('new practice requires device completion while existing session is recoverable', async ({ page }) => {
  await page.goto('/#/login')
  await page.getByRole('button', { name: '使用本地演示账号' }).click()
  await expect(page).toHaveURL(/#\/questions/)
  await page.goto('/#/practice/new')
  await expect(page).toHaveURL(/#\/device-check/)
  await page.goto('/#/practice/00000000-0000-0000-0000-000000000000')
  await expect(page).not.toHaveURL(/#\/device-check/)
  await expect(page.getByText(/Session not found|UNAUTHENTICATED|无法创建练习会话/)).toBeVisible()
})
