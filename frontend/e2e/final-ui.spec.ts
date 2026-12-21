import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

const credentialPath = 'C:/Users/45441/AppData/Local/Temp/aispeak-m2-login.json'

async function demoLogin(page: Page) {
  await page.addInitScript(() => {
    localStorage.setItem('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '林同学', email: 'demo@aispeak.cn' } }))
  })
  await page.route('**/auth/v1/**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: '{"message":"offline"}' }))
  await page.goto('/#/login')
  await expect(page).toHaveURL(/#\/questions/)
}

async function realLogin(page: Page) {
  const credentials = JSON.parse(readFileSync(credentialPath, 'utf8'))
  await page.goto('/#/login')
  await page.getByLabel('邮箱地址').fill(credentials.email)
  await page.getByLabel('密码', { exact: true }).fill(credentials.password)
  await page.getByRole('button', { name: '进入 AISpeak爱说' }).click()
  await expect(page).toHaveURL(/#\/questions/)
}

async function expectNoPageOverflow(page: Page) {
  const sizes = await page.evaluate(() => ({ width: window.innerWidth, scroll: document.documentElement.scrollWidth }))
  expect(sizes.scroll).toBeLessThanOrEqual(sizes.width + 1)
}

function reportFixture(id: string, title: string, overrides: Record<string, unknown> = {}) {
  return {
    id,
    session_id: `session-${id}`,
    question_id: 'question-1',
    schema_version: 'report.v1',
    title,
    exam: 'ielts',
    task_type: 'ielts_part_1',
    scope: 'single_response',
    raw_score_estimate: null,
    section_band_estimate: null,
    confidence: 'medium',
    metrics: { duration_ms: 46000, word_count: 100, wpm: 130 },
    dimensions: [],
    strengths: [{ text: 'Clear reason with one detail', evidence: 'quiet parks' }],
    improvements: [{
      dimension: 'fluency_coherence',
      priority: 1,
      evidence: 'I was nervous, but I kept practicing',
      issue: 'Reason repeats the same idea',
      suggestion: 'Add one concrete example',
      rewrite: 'I like it because I like it, for example the quiet parks near my home',
      next_drill: 'Retry with one example',
      citation_ids: ['12345678-1234-4234-8234-123456789012'],
    }],
    citations: [{
      id: '12345678-1234-4234-8234-123456789012',
      title: 'Speaking Guide',
      source_url: 'self-authored',
      rubric_version: 'ielts_speaking_v1',
      score: 0.5,
    }],
    unassessed_dimensions: ['pronunciation', 'phoneme_accuracy'],
    prompt_version: 'practice_v1',
    rubric_version: 'ielts_speaking_v1',
    model_id: 'deepseek-flash',
    model_version: 'deepseek-flash',
    created_at: '2026-12-19T08:00:00.000Z',
    transcript: 'I like my hometown because of the quiet parks. I was nervous, but I kept practicing every weekend.',
    disclaimer: 'AI 练习反馈，非官方成绩。',
    mode: 'guided',
    retry_of_session_id: null,
    ...overrides,
  }
}

function sessionFixture(status: string, failureCode: string | null = null) {
  return {
    id: '11111111-1111-4111-8111-111111111111',
    question_id: 'question-1',
    retry_of_session_id: null,
    mode: 'guided',
    status,
    failure_code: failureCode,
    rules_snapshot: { exam: 'ielts', task_type: 'ielts_part_1', mode: 'guided', rubric_version: 'v1', prompt_version: 'v1', items: [] },
    question: { exam: 'ielts', task_type: 'ielts_part_1', title: 'Hometown', topic: 'daily life', scoring_points: [] },
    responses: [],
    report: null,
  }
}

test('questions dialog traps focus, restores it, supports Ctrl+K and deep links', async ({ page }) => {
  await demoLogin(page)
  await expect(page.locator('.question-card').first()).toBeVisible()
  await page.keyboard.press('Control+K')
  await expect(page.getByLabel('搜索题目')).toBeFocused()
  const trigger = page.locator('.round-action').first()
  await trigger.click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('heading', { name: 'Describe a skill you learned from someone' })).toBeVisible()
  const focusInside = await page.evaluate(() => Boolean(document.querySelector('[role="dialog"]')?.contains(document.activeElement)))
  expect(focusInside).toBe(true)
  for (let index = 0; index < 8; index += 1) await page.keyboard.press('Tab')
  expect(await page.evaluate(() => Boolean(document.querySelector('[role="dialog"]')?.contains(document.activeElement)))).toBe(true)
  await page.keyboard.press('Escape')
  await expect(dialog).toHaveCount(0)
  await expect(trigger).toBeFocused()

  await page.goto('/#/questions?question=ielts-p1-hometown')
  await expect(page.getByRole('dialog').getByRole('heading', { name: /hometown/i })).toBeVisible()
})

test('history paginates with cursor, and retries after a read error', async ({ page }) => {
  await realLogin(page)
  let failedOnce = false
  await page.route('**/api/v1/reports**', async (route) => {
    const url = new URL(route.request().url())
    if (!failedOnce) {
      failedOnce = true
      return route.fulfill({ status: 503, contentType: 'application/problem+json', body: JSON.stringify({ detail: '报告列表暂时不可用', code: 'UPSTREAM_UNAVAILABLE', retryable: true }) })
    }
    if (url.searchParams.get('cursor') === 'page-2') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ reports: [reportFixture('report-three', 'Third report')], next_cursor: null }) })
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ reports: [reportFixture('report-one', 'First report'), reportFixture('report-two', 'Second report')], next_cursor: 'page-2' }) })
  })
  await page.goto('/#/history')
  await expect(page.getByText('暂时无法读取真实记录')).toBeVisible()
  await page.getByRole('button', { name: '重试读取' }).click()
  await expect(page.locator('tbody tr')).toHaveCount(2)
  await expect(page.getByText('First report').first()).toBeVisible()
  await page.getByRole('button', { name: '加载更多记录' }).click()
  await expect(page.locator('tbody tr')).toHaveCount(3)
  await expect(page.getByText('Third report').first()).toBeVisible()
  await expect(page.getByRole('button', { name: '加载更多记录' })).toHaveCount(0)
})

test('report failure shows retry instead of demo data, and evidence highlights in transcript', async ({ page }) => {
  await realLogin(page)
  const reportId = '22222222-2222-4222-8222-222222222222'
  let attempts = 0
  await page.route(`**/api/v1/reports/${reportId}`, async (route) => {
    attempts += 1
    if (attempts === 1) {
      return route.fulfill({ status: 503, contentType: 'application/problem+json', body: JSON.stringify({ detail: '报告服务暂时不可用', code: 'UPSTREAM_UNAVAILABLE', retryable: true }) })
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(reportFixture(reportId, 'Real mocked report')) })
  })
  await page.goto(`/#/report/${reportId}`)
  await expect(page.getByText('暂时无法读取这份报告')).toBeVisible()
  await expect(page.getByText(/当前不会用本地演示内容代替真实数据/)).toBeVisible()
  await expect(page.locator('.summary-card')).toHaveCount(0)
  await page.getByRole('button', { name: '重新读取' }).click()
  await expect(page.getByRole('heading', { name: 'Real mocked report' })).toBeVisible()
  await expect(page.locator('.dimension-row')).toHaveCount(0)
  await expect(page.getByText(/本次报告未返回可量化的维度分数/)).toBeVisible()
  await expect(page.getByText(/Pronunciation · 发音/)).toBeVisible()
  await expect(page.getByText(/未评估/).first()).toBeVisible()
  await page.getByRole('button', { name: /查看本次完整转写/ }).click()
  await expect(page.locator('.evidence-mark.is-strength')).toHaveCount(1)
  await expect(page.locator('.evidence-mark.is-improvement')).toHaveCount(1)
  await page.getByRole('button', { name: /教学依据与版本/ }).click()
  await expect(page.getByText(/Speaking Guide/).first()).toBeVisible()
})

test('analysis distinguishes read errors from failed tasks and only retries failed sessions', async ({ page }) => {
  await realLogin(page)
  const sessionId = '11111111-1111-4111-8111-111111111111'
  let reads = 0
  let retryCalls = 0
  await page.route(`**/api/v1/sessions/${sessionId}`, async (route) => {
    reads += 1
    if (reads === 1) {
      return route.fulfill({ status: 503, contentType: 'application/problem+json', body: JSON.stringify({ detail: '状态读取暂时不可用', code: 'UPSTREAM_UNAVAILABLE', retryable: true }) })
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(sessionFixture('processing')) })
  })
  await page.route(`**/api/v1/sessions/${sessionId}/retry-analysis`, async (route) => {
    retryCalls += 1
    return route.fulfill({ status: 202, contentType: 'application/json', body: JSON.stringify({ session_id: sessionId, status: 'processing', job_id: 'job-1' }) })
  })
  await page.goto(`/#/analysis/${sessionId}`)
  await expect(page.getByText('暂时无法读取分析状态')).toBeVisible()
  await page.getByRole('button', { name: '重试读取' }).click()
  await expect(page.getByText(/当前状态：分析处理中/)).toBeVisible()
  expect(retryCalls).toBe(0)

  await page.unroute(`**/api/v1/sessions/${sessionId}`)
  let failedState = true
  await page.route(`**/api/v1/sessions/${sessionId}`, async (route) => {
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(sessionFixture(failedState ? 'failed' : 'processing', failedState ? 'RetryableUpstreamError' : null)) })
  })
  await page.reload()
  await expect(page.getByRole('heading', { name: '分析服务暂时不可用' })).toBeVisible()
  await expect(page.getByText(/分析服务暂时繁忙/)).toBeVisible()
  failedState = false
  await page.getByRole('button', { name: '重新分析' }).click()
  await expect(page.getByText(/当前状态：分析处理中/)).toBeVisible()
  expect(retryCalls).toBe(1)
})

test('mobile routes remain contained at 375px and 390px', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await demoLogin(page)
  for (const width of [375, 390]) {
    await page.setViewportSize({ width, height: 844 })
    for (const path of ['/questions', '/history', '/device-check', '/profile', '/report/demo-report']) {
      await page.goto(`/#${path}`)
      await expect(page.locator('.main-content, .report-page').first()).toBeVisible()
      await page.waitForTimeout(150)
      await expectNoPageOverflow(page)
    }
    await page.goto('/#/questions')
    await page.locator('.round-action').first().click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await expectNoPageOverflow(page)
    await page.keyboard.press('Escape')
  }
})
