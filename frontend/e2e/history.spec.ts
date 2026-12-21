import { expect, test } from '@playwright/test'
import { readFileSync } from 'node:fs'

test('real history uses reports while demo history stays clearly separated', async ({ page }) => {
  const credentials = JSON.parse(readFileSync('C:/Users/45441/AppData/Local/Temp/aispeak-m2-login.json', 'utf8'))
  await page.goto('/#/login')
  await page.getByLabel('邮箱地址').fill(credentials.email)
  await page.getByLabel('密码', { exact: true }).fill(credentials.password)
  await page.getByRole('button', { name: '进入 AISpeak爱说' }).click()
  await expect(page).toHaveURL(/#\/questions/)
  await page.goto('/#/history')
  await expect(page.getByText('真实记录 · Supabase')).toBeVisible()
  await expect(page.locator('tbody tr')).toHaveCount(2)
  await expect(page.getByText('Hometown and daily routine').first()).toBeVisible()
  await expect(page.getByText('Describe a skill you learned from someone')).toHaveCount(0)
  await expect(page.locator('.open-compare')).toHaveCount(0)

  await page.evaluate(() => localStorage.clear())
  await page.route('**/auth/v1/**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: '{"message":"offline"}' }))
  await page.addInitScript(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.goto('/#/history')
  await page.reload()
  await expect(page).toHaveURL(/#\/history/)
  await expect(page.getByText('演示记录 · 本地数据')).toBeVisible()
  await expect(page.getByText('Describe a skill you learned from someone').first()).toBeVisible()
})
