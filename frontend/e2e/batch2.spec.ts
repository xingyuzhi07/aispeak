import { expect, test, type Page } from '@playwright/test'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'

const distFile = pathToFileURL(resolve(process.cwd(), 'dist/index.html')).href

async function demoLogin(page: Page) {
  await page.addInitScript(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.route('**/auth/v1/**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: '{"message":"offline"}' }))
  await page.goto('/#/login')
  await expect(page).toHaveURL(/#\/questions/)
}

async function expectNoPageOverflow(page: Page) {
  const sizes = await page.evaluate(() => ({ width: window.innerWidth, scroll: document.documentElement.scrollWidth }))
  expect(sizes.scroll).toBeLessThanOrEqual(sizes.width + 1)
}

test('offline dist supports deep links, demo navigation and report', async ({ page }) => {
  await page.route('**/*', async (route) => {
    const url = new URL(route.request().url())
    if (url.protocol === 'file:' || ['127.0.0.1', 'localhost'].includes(url.hostname)) return route.continue()
    return route.abort()
  })
  await page.goto(`${distFile}#/`)
  await page.getByRole('link', { name: '免费开始' }).first().click()
  await expect(page).toHaveURL(/#\/login/)
  await expect(page.getByRole('button', { name: '使用本地演示账号' })).toHaveCount(0)
  await expect(page.getByLabel('邮箱地址')).toBeVisible()
  await expect(page.getByText('当前为离线单文件页面')).toBeVisible()
  await page.getByLabel('邮箱地址').fill('offline@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()
  await expect(page.locator('.auth-error')).toContainText('离线单文件页面')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.evaluate(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.reload()
  await expect(page).toHaveURL(/#\/questions/)
  await page.goto(`${distFile}#/report/demo-report`)
  await expect(page.getByText('AI 练习反馈，非官方成绩。').first()).toBeVisible()
  await page.goto(`${distFile}#/profile`)
  await expect(page.getByText('练习热力图').first()).toBeVisible()
})

test('examiner portrait remains readable when WebGL is unavailable', async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type: string, ...args: any[]) {
      if (['webgl', 'webgl2', 'experimental-webgl'].includes(type)) return null
      return original.call(this, type, ...args)
    }
  })
  await page.goto(`${distFile}#/`)
  await expect(page.locator('.examiner__photo').first()).toBeVisible()
  await expect(page.getByRole('heading', { name: /让每一次练习/ })).toBeVisible()
})

for (const width of [1440, 1600, 1920, 375, 390]) {
  test(`landing layout is contained at ${width}px`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.setViewportSize({ width, height: width < 500 ? 844 : 1000 })
    await page.goto('/#/')
    await expectNoPageOverflow(page)
    await expect(page.getByRole('link', { name: '免费开始' }).first()).toBeVisible()
    await page.screenshot({ path: `test-results/landing-${width}.png`, fullPage: true })
  })
}

for (const width of [375, 390]) {
  test(`profile heatmap scrolls internally at ${width}px`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.setViewportSize({ width, height: 844 })
    await demoLogin(page)
    await page.goto('/#/profile')
    await expectNoPageOverflow(page)
    const heatmap = page.locator('.heatmap-scroll')
    const dimensions = await heatmap.evaluate((element) => ({ client: element.clientWidth, scroll: element.scrollWidth, left: element.scrollLeft }))
    expect(dimensions.scroll).toBeGreaterThan(dimensions.client)
    expect(dimensions.left).toBeGreaterThan(0)
    await page.screenshot({ path: `test-results/profile-${width}.png`, fullPage: true })
  })
}

test('avatar route cycles do not accumulate canvases', async ({ page }) => {
  await demoLogin(page)
  for (let index = 0; index < 20; index += 1) {
    await page.locator('.sidebar-fab').click()
    await page.locator('.sidebar__brand').click()
    await expect(page).toHaveURL(/#\/$/)
    await expect(page.locator('canvas')).toHaveCount(1)
    await page.getByRole('link', { name: '进入学习空间' }).first().click()
    await expect(page).toHaveURL(/#\/questions/)
  }
  await page.locator('.sidebar-fab').click()
  await page.locator('.sidebar__brand').click()
  await expect(page.locator('canvas')).toHaveCount(1)
})

test('microphone denial blocks timed practice', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: () => Promise.reject(new DOMException('Denied for acceptance', 'NotAllowedError')) },
    })
  })
  await demoLogin(page)
  await page.locator('button[aria-label^="选择题目"]').first().click()
  await page.getByRole('button', { name: '检查设备并开始' }).click()
  await page.getByRole('button', { name: '开始检测' }).click()
  await expect(page.getByText('麦克风未授权或不可用，请按下方方法修复')).toBeVisible()
  await expect(page.getByRole('button', { name: '进入练习' })).toBeDisabled()
})

test('question service failure is labelled as local demo', async ({ page }) => {
  await page.route('**/api/v1/questions**', (route) => route.abort())
  await demoLogin(page)
  await expect(page.getByText(/题库服务未连接/)).toBeVisible()
  await expect(page.locator('.question-card').first()).toBeVisible()
})
