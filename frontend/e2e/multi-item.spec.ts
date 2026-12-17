import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

const credentialPath = 'C:/Users/45441/AppData/Local/Temp/aispeak-m2-login.json'

async function realLogin(page: Page) {
  const credentials = JSON.parse(readFileSync(credentialPath, 'utf8'))
  await page.goto('/#/login')
  await page.getByLabel('邮箱地址').fill(credentials.email)
  await page.getByLabel('密码', { exact: true }).fill(credentials.password)
  await page.getByRole('button', { name: '进入 AISpeak爱说' }).click()
  await expect(page).toHaveURL(/#\/questions/)
}

async function completeItems(page: Page, taskName: string, count: number) {
  await realLogin(page)
  await page.route('**/api/v1/sessions/*/realtime-ticket', (route) => route.abort())
  await page.locator('.question-card').filter({ hasText: taskName }).first().locator('.round-action').click()
  await page.getByRole('button', { name: '检查设备并开始' }).click()
  await page.getByRole('button', { name: '开始检测' }).click()
  await page.getByRole('button', { name: '进入练习' }).click()
  for (let index = 1; index <= count; index += 1) {
    const start = page.getByRole('button', { name: '我准备好了，开始作答' })
    await expect(start).toBeVisible({ timeout: 45_000 })
    await start.click()
    const playing = page.getByText('正在播放题目音频')
    if (await playing.isVisible().catch(() => false)) {
      await expect(playing).toHaveCount(0, { timeout: 30_000 })
      await start.click()
    }
    const finish = page.getByRole('button', { name: '结束作答并提交' })
    await expect(finish).toBeVisible({ timeout: 20_000 })
    await page.waitForTimeout(1200)
    await finish.click()
    const confirm = page.getByRole('button', { name: '确认并上传本项' })
    if (taskName === 'Take an Interview') {
      await expect(confirm).toBeVisible({ timeout: 45_000 })
      await confirm.click()
    }
    if (index < count) await expect(start).toBeVisible({ timeout: 90_000 })
  }
  await expect(page.getByText('这次录音暂时无法可靠分析')).toBeVisible({ timeout: 240_000 })
}

test('Listen and Repeat uploads all seven responses without paid analysis', async ({ page }) => {
  test.setTimeout(420_000)
  await completeItems(page, 'Listen and Repeat', 7)
})

test('Take an Interview uploads all four responses without paid analysis', async ({ page }) => {
  test.setTimeout(240_000)
  await completeItems(page, 'Take an Interview', 4)
})
