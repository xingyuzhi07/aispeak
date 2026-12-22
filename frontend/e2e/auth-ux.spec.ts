import { expect, test, type Page, type Route } from '@playwright/test'

function json(route: Route, status: number, body: unknown, contentType = 'application/json') {
  return route.fulfill({ status, contentType, body: JSON.stringify(body) })
}

function problem(route: Route, status: number, code: string, detail: string, extra: Record<string, unknown> = {}) {
  return json(route, status, {
    type: `https://api.aispeak.example/problems/${code.toLowerCase().replace(/_/g, '-')}`,
    title: 'Request failed',
    status,
    code,
    detail,
    request_id: 'req_test',
    retryable: status >= 500 || status === 429,
    ...extra,
  }, 'application/problem+json')
}

function authFailure(route: Route, errorCode: string, message: string) {
  return json(route, 400, { code: 400, error_code: errorCode, msg: message })
}

function sessionFor(email: string, nickname = '测试同学') {
  const now = Math.floor(Date.now() / 1000)
  return {
    access_token: 'test-access-token',
    token_type: 'bearer',
    expires_in: 3600,
    expires_at: now + 3600,
    refresh_token: 'test-refresh-token',
    user: {
      id: '11111111-1111-4111-8111-111111111111',
      aud: 'authenticated',
      role: 'authenticated',
      email,
      email_confirmed_at: new Date().toISOString(),
      app_metadata: { provider: 'email', providers: ['email'] },
      user_metadata: { nickname },
      created_at: new Date().toISOString(),
    },
  }
}

async function mockBaseAppRoutes(page: Page, quotaAuthorizations: string[] = []) {
  await page.route('**/api/v1/questions**', (route) => json(route, 200, { questions: [], next_cursor: null }))
  await page.route('**/api/v1/reports**', (route) => json(route, 200, { reports: [], next_cursor: null }))
  await page.route('**/api/v1/me/quota', (route) => {
    const header = route.request().headers().authorization
    if (header) quotaAuthorizations.push(header)
    return json(route, 200, {
      analysis_used: 0,
      analysis_limit: 3,
      analysis_remaining: 3,
      realtime_used_ms: 0,
      realtime_limit_ms: 600000,
      realtime_remaining_ms: 600000,
    })
  })
}

test('login page removes local demo entry, fixes password toggle and reveals login switch only on existing account', async ({ page }) => {
  let registerAttempts = 0
  let emailVerified = true
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', async (route) => {
    registerAttempts += 1
    return problem(route, 409, 'ACCOUNT_EXISTS', '账号已经存在，请直接登录。', { email_verified: emailVerified })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  await expect(page.getByRole('heading', { name: '从第一次有效练习开始' })).toBeVisible()
  await expect(page.getByRole('button', { name: '使用本地演示账号' })).toHaveCount(0)
  await expect(page.getByText('本地演示模式')).toHaveCount(0)
  await expect(page.getByText('已经有账号？')).toHaveCount(0)

  const password = page.getByLabel('密码', { exact: true })
  const toggle = page.locator('.password-toggle')
  await expect(password).toHaveAttribute('type', 'password')
  await expect(toggle).toHaveAttribute('aria-label', '显示密码')
  await expect(toggle.locator('svg')).toHaveClass(/lucide-eye-off/)
  await toggle.click()
  await expect(password).toHaveAttribute('type', 'text')
  await expect(toggle).toHaveAttribute('aria-label', '隐藏密码')
  await expect(toggle.locator('svg')).toHaveClass(/lucide-eye(?!-off)/)
  await toggle.click()
  await expect(password).toHaveAttribute('type', 'password')
  await expect(toggle.locator('svg')).toHaveClass(/lucide-eye-off/)

  await page.getByLabel('邮箱地址').fill('existing@example.com')
  await password.fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()

  await expect(page.locator('.field-error')).toHaveText('账号已经存在，请直接登录；忘记密码可在下方用邮箱验证码重置。')
  await expect(page.locator('.input-shell.has-error')).toBeVisible()
  await expect(page.getByText('已经有账号？')).toBeVisible()
  await expect(page.getByRole('button', { name: '忘记密码？用邮箱验证码重置' })).toBeVisible()
  await expect(password).toHaveAttribute('aria-invalid', 'true')
  await expect(password).toHaveAttribute('aria-describedby', 'password-error')
  await expect(page.getByLabel('密码', { exact: true })).toBeVisible()
  expect(registerAttempts).toBe(1)
  await expect(page).toHaveURL(/#\/login\?mode=register/)

  await password.fill('12345679')
  await expect(page.locator('.field-error')).toHaveCount(0)
  await expect(page.getByText('已经有账号？')).toHaveCount(0)
  await expect(page.getByRole('button', { name: '忘记密码？用邮箱验证码重置' })).toHaveCount(0)
  emailVerified = false
  await page.getByRole('button', { name: '注册并开始' }).click()
  await expect(page.locator('.field-error')).toHaveText('账号已经存在，但邮箱尚未验证；可通过邮箱验证码重置密码并完成验证。')
  await expect(page.getByText('已经有账号？')).toBeVisible()
  await expect(page.getByRole('button', { name: '忘记密码？用邮箱验证码重置' })).toBeVisible()
  expect(registerAttempts).toBe(2)

  await page.getByRole('button', { name: '返回登录' }).click()
  await expect(page.getByRole('button', { name: '进入学习空间' })).toBeVisible()
  await expect(page.getByLabel('邮箱地址')).toHaveValue('existing@example.com')
})

test('new registration opens a prominent modal, validates codes and signs in with a persistent real session', async ({ page }) => {
  const requests: Array<{ path: string; body: any }> = []
  const quotaAuthorizations: string[] = []
  let verified = false
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) {
      const body = route.request().postDataJSON()
      const grantType = url.searchParams.get('grant_type')
      requests.push({ path: `token:${grantType}`, body })
      if (grantType === 'password') {
        if (body.email !== 'new@example.com' || body.password !== '12345678') {
          return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
        }
        return json(route, 200, sessionFor(body.email, '新同学'))
      }
      return authFailure(route, 'invalid_grant', 'unsupported grant')
    }
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', async (route) => {
    const body = route.request().postDataJSON()
    requests.push({ path: 'register', body })
    return json(route, 202, { status: 'verification_sent', email: 'new@example.com', expires_in_seconds: 600, resend_cooldown_seconds: 60 })
  })
  await page.route('**/api/v1/auth/verify-email', async (route) => {
    const body = route.request().postDataJSON()
    requests.push({ path: 'verify', body })
    if (body.code !== '123456') return problem(route, 400, 'VERIFICATION_INVALID', '验证码不正确，还可尝试 4 次。')
    verified = true
    return json(route, 200, { status: 'verified', email: 'new@example.com' })
  })
  await mockBaseAppRoutes(page, quotaAuthorizations)

  await page.goto('/#/login?mode=register')
  await page.getByLabel('邮箱地址').fill('new@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()

  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('heading', { name: '请检查邮箱并完成验证' })).toBeVisible()
  await expect(dialog.getByText('new@example.com')).toBeVisible()
  await expect(dialog.getByRole('button', { name: /秒后可重新发送/ })).toBeDisabled()
  await expect(page.getByText('已经有账号？')).toHaveCount(0)

  await page.getByRole('button', { name: '关闭邮箱验证提示' }).click()
  await expect(dialog).toHaveCount(0)
  await expect(page.getByRole('button', { name: /重新查看验证提示/ })).toBeVisible()
  await page.getByRole('button', { name: /重新查看验证提示/ }).click()
  await expect(dialog).toBeVisible()

  const codeInput = dialog.getByLabel('6 位邮箱验证码')
  const submitCode = dialog.getByRole('button', { name: '验证并进入学习空间' })
  await expect(submitCode).toBeDisabled()
  await codeInput.fill('000000')
  await submitCode.click()
  await expect(dialog.getByText('验证码不正确，还可尝试 4 次。')).toBeVisible()
  expect(verified).toBe(false)

  await codeInput.fill('12a3456')
  await expect(codeInput).toHaveValue('123456')
  await submitCode.click()
  await expect(page).toHaveURL(/#\/questions/)
  await expect(dialog).toHaveCount(0)
  await expect(page.getByRole('heading', { name: /找到适合你的|练习复盘/ }).first()).toBeVisible()
  await expect.poll(() => quotaAuthorizations.length).toBeGreaterThan(0)
  expect(quotaAuthorizations.every((value) => value === 'Bearer test-access-token')).toBe(true)

  expect(requests.find((item) => item.path === 'register')?.body).toMatchObject({ email: 'new@example.com', password: '12345678' })
  const verifyBodies = requests.filter((item) => item.path === 'verify').map((item) => item.body)
  expect(verifyBodies).toEqual([
    { email: 'new@example.com', code: '000000' },
    { email: 'new@example.com', code: '123456' },
  ])
  const tokenRequest = requests.find((item) => item.path === 'token:password')
  expect(tokenRequest?.body).toMatchObject({ email: 'new@example.com', password: '12345678' })

  await page.reload()
  await expect(page).toHaveURL(/#\/questions/)
  await expect(page.getByRole('heading', { name: /找到适合你的|练习复盘/ }).first()).toBeVisible()
})

test('unconfirmed login sends a fresh code and follows the redirect after verification', async ({ page }) => {
  let confirmed = false
  const requests: Array<{ path: string; body: any }> = []
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) {
      const body = route.request().postDataJSON()
      const grantType = url.searchParams.get('grant_type')
      requests.push({ path: `token:${grantType}`, body })
      if (!confirmed) return authFailure(route, 'email_not_confirmed', 'Email not confirmed')
      if (body.email !== 'pending@example.com' || body.password !== '12345678') {
        return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
      }
      return json(route, 200, sessionFor('pending@example.com'))
    }
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/resend-verification', async (route) => {
    requests.push({ path: 'resend', body: route.request().postDataJSON() })
    return json(route, 202, { status: 'sent', resend_cooldown_seconds: 60 })
  })
  await page.route('**/api/v1/auth/verify-email', async (route) => {
    const body = route.request().postDataJSON()
    requests.push({ path: 'verify', body })
    if (body.code !== '654321') return problem(route, 400, 'VERIFICATION_INVALID', '验证码不正确，还可尝试 4 次。')
    confirmed = true
    return json(route, 200, { status: 'verified', email: 'pending@example.com' })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?redirect=/history')
  await page.getByLabel('邮箱地址').fill('pending@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('button', { name: '进入学习空间' }).click()

  await expect(page.locator('.field-error')).toHaveText('邮箱尚未验证，请先完成邮件验证。')
  const verifyButton = page.getByRole('button', { name: '验证邮箱并登录' })
  await expect(verifyButton).toBeVisible()
  await verifyButton.click()

  const dialog = page.getByRole('dialog')
  await expect(dialog.getByRole('heading', { name: '请检查邮箱并完成验证' })).toBeVisible()
  await expect(dialog.getByText('pending@example.com')).toBeVisible()
  await expect(dialog.getByText('新的验证码已发送，请检查收件箱和垃圾邮件。')).toBeVisible()
  expect(requests.some((item) => item.path === 'resend' && item.body.email === 'pending@example.com')).toBe(true)

  await dialog.getByLabel('6 位邮箱验证码').fill('654321')
  await dialog.getByRole('button', { name: '验证并登录' }).click()
  await expect(page).toHaveURL(/#\/history/)
  await expect(page.getByRole('heading', { name: /找到适合你的|练习复盘/ }).first()).toBeVisible()
  const tokenRequest = requests.find((item) => item.path === 'token:password')
  expect(tokenRequest?.body).toMatchObject({ email: 'pending@example.com', password: '12345678' })
})

test('registration errors from unconfigured or failing SMTP stay visible and never open a fake verification modal', async ({ page }) => {
  let mode: 'not_configured' | 'delivery_failed' = 'not_configured'
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', async (route) => {
    if (mode === 'not_configured') return problem(route, 503, 'EMAIL_NOT_CONFIGURED', '邮箱验证服务尚未配置，请先在后端配置 SMTP 后再试。')
    return problem(route, 503, 'EMAIL_DELIVERY_FAILED', '验证邮件发送失败，请稍后重试。')
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  await page.getByLabel('邮箱地址').fill('new@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()

  await expect(page.getByRole('alert')).toContainText('邮箱验证服务尚未配置')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByText('请检查邮箱并完成验证')).toHaveCount(0)
  await expect(page.getByText('验证码已发送')).toHaveCount(0)

  mode = 'delivery_failed'
  await page.getByRole('button', { name: '注册并开始' }).click()
  await expect(page.getByRole('alert')).toContainText('验证邮件发送失败')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('verification handles delayed confirmation and wrong-password login failures before entering the app', async ({ page }) => {
  let tokenAttempts = 0
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) {
      const body = route.request().postDataJSON()
      const grantType = url.searchParams.get('grant_type')
      if (grantType !== 'password') return authFailure(route, 'invalid_grant', 'unsupported grant')
      tokenAttempts += 1
      if (tokenAttempts === 1) return authFailure(route, 'email_not_confirmed', 'Email not confirmed')
      if (tokenAttempts === 2) return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
      return json(route, 200, sessionFor(body.email, '新同学'))
    }
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', (route) => json(route, 202, {
    status: 'verification_sent',
    email: 'new@example.com',
    expires_in_seconds: 600,
    resend_cooldown_seconds: 60,
  }))
  await page.route('**/api/v1/auth/verify-email', (route) => json(route, 200, { status: 'verified', email: 'new@example.com' }))
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  await page.getByLabel('邮箱地址').fill('new@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('6 位邮箱验证码').fill('123456')
  const verifyButton = dialog.getByRole('button', { name: '验证并进入学习空间' })
  await verifyButton.click()

  await expect(dialog.getByText('邮箱验证尚未生效，请稍等片刻后重试，或重新发送验证码。')).toBeVisible()
  await expect(page).toHaveURL(/#\/login/)
  await expect(dialog).toBeVisible()

  await verifyButton.click()
  await expect(dialog.getByText('邮箱验证成功。')).toBeVisible()
  await expect(dialog.getByText('密码校验未通过，请关闭弹窗后重新登录。')).toBeVisible()
  await expect(page).toHaveURL(/#\/login/)
  await expect(dialog).toBeVisible()

  await verifyButton.click()
  await expect(page).toHaveURL(/#\/questions/)
  expect(tokenAttempts).toBe(3)
})

test('resend becomes available when cooldown is zero, sends a new code and starts a cooldown', async ({ page }) => {
  const requests: Array<{ path: string; body: any }> = []
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', (route) => json(route, 202, {
    status: 'verification_sent',
    email: 'new@example.com',
    expires_in_seconds: 600,
    resend_cooldown_seconds: 0,
  }))
  await page.route('**/api/v1/auth/resend-verification', (route) => {
    requests.push({ path: 'resend', body: route.request().postDataJSON() })
    return json(route, 202, { status: 'sent', resend_cooldown_seconds: 60 })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  await page.getByLabel('邮箱地址').fill('new@example.com')
  await page.getByLabel('密码', { exact: true }).fill('12345678')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()

  const dialog = page.getByRole('dialog')
  const resend = dialog.getByRole('button', { name: '重新发送验证码' })
  await expect(resend).toBeEnabled()
  await resend.click()
  await expect(dialog.getByText('新的验证码已发送，请检查收件箱和垃圾邮件。')).toBeVisible()
  await expect(dialog.getByRole('button', { name: /秒后可重新发送/ })).toBeDisabled()
  expect(requests).toEqual([{ path: 'resend', body: { email: 'new@example.com' } }])
})

test('slow registration locks inputs, snapshots the submitted password and blocks closing while verifying', async ({ page }) => {
  const tokenBodies: any[] = []
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) {
      const body = route.request().postDataJSON()
      if (url.searchParams.get('grant_type') !== 'password') return authFailure(route, 'invalid_grant', 'unsupported grant')
      tokenBodies.push(body)
      if (body.email !== 'new@example.com' || body.password !== 'original-password') {
        return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
      }
      return json(route, 200, sessionFor(body.email, '慢请求同学'))
    }
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 400))
    return json(route, 202, { status: 'verification_sent', email: 'new@example.com', expires_in_seconds: 600, resend_cooldown_seconds: 0 })
  })
  await page.route('**/api/v1/auth/verify-email', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 400))
    return json(route, 200, { status: 'verified', email: 'new@example.com' })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  const emailInput = page.getByLabel('邮箱地址')
  const passwordInput = page.getByLabel('密码', { exact: true })
  const consent = page.getByRole('checkbox')
  await emailInput.fill('new@example.com')
  await passwordInput.fill('original-password')
  await consent.check()
  await page.getByRole('button', { name: '注册并开始' }).click()

  await expect(emailInput).toBeDisabled()
  await expect(passwordInput).toBeDisabled()
  await expect(consent).toBeDisabled()
  await expect(page.getByRole('button', { name: '注册' })).toBeDisabled()

  const dialog = page.getByRole('dialog')
  await expect(dialog.getByRole('heading', { name: '请检查邮箱并完成验证' })).toBeVisible()
  await dialog.getByLabel('6 位邮箱验证码').fill('123456')
  await dialog.getByRole('button', { name: '验证并进入学习空间' }).click()

  await expect(dialog.getByLabel('6 位邮箱验证码')).toBeDisabled()
  await expect(dialog.getByRole('button', { name: '返回修改邮箱' })).toBeDisabled()
  await page.getByRole('button', { name: '关闭邮箱验证提示' }).click()
  await expect(dialog).toBeVisible()

  await expect(page).toHaveURL(/#\/questions/)
  expect(tokenBodies).toHaveLength(1)
  expect(tokenBodies[0]).toMatchObject({ email: 'new@example.com', password: 'original-password' })
})

test('existing account resets password with email code and enters the app without the old password', async ({ page }) => {
  const requests: Array<{ path: string; body: any }> = []
  let resetConfirmed = false
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) {
      const body = route.request().postDataJSON()
      const grantType = url.searchParams.get('grant_type')
      requests.push({ path: `token:${grantType}`, body })
      if (grantType !== 'password') return authFailure(route, 'invalid_grant', 'unsupported grant')
      if (body.email !== 'reset@example.com' || body.password !== 'new-secret-789') {
        return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
      }
      return json(route, 200, sessionFor(body.email, '重置同学'))
    }
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await page.route('**/api/v1/auth/register', (route) => problem(route, 409, 'ACCOUNT_EXISTS', '账号已经存在，请直接登录。', { email_verified: true }))
  await page.route('**/api/v1/auth/password-reset/request', (route) => {
    const body = route.request().postDataJSON()
    requests.push({ path: 'reset-request', body })
    return json(route, 202, {
      status: 'sent',
      email: 'reset@example.com',
      email_verified: true,
      expires_in_seconds: 600,
      resend_cooldown_seconds: 60,
    })
  })
  await page.route('**/api/v1/auth/password-reset/confirm', (route) => {
    const body = route.request().postDataJSON()
    requests.push({ path: 'reset-confirm', body })
    if (body.code !== '135790') return problem(route, 400, 'VERIFICATION_INVALID', '验证码不正确，还可尝试 4 次。')
    resetConfirmed = true
    return json(route, 200, { status: 'reset', email: 'reset@example.com' })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login?mode=register')
  await page.getByLabel('邮箱地址').fill('reset@example.com')
  await page.getByLabel('密码', { exact: true }).fill('old-password')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: '注册并开始' }).click()
  await expect(page.locator('.field-error')).toContainText('账号已经存在')
  await page.getByRole('button', { name: '忘记密码？用邮箱验证码重置' }).click()

  await expect(page.getByRole('heading', { name: '找回你的账号' })).toBeVisible()
  await expect(page.getByLabel('邮箱地址')).toHaveValue('reset@example.com')
  await page.getByRole('button', { name: '发送重置验证码' }).click()
  await expect(page.getByText('重置验证码已发送至')).toBeVisible()
  await expect(page.getByText('reset@example.com').first()).toBeVisible()
  await expect(page.getByRole('button', { name: /秒后可重新发送/ })).toBeDisabled()

  await page.getByLabel('6 位邮箱验证码').fill('000000')
  await page.getByLabel('新密码', { exact: true }).fill('new-secret-789')
  await page.getByLabel('确认新密码', { exact: true }).fill('new-secret-789')
  await page.getByRole('button', { name: '验证并重置密码' }).click()
  await expect(page.locator('.auth-error')).toContainText('验证码不正确')
  expect(resetConfirmed).toBe(false)

  await page.getByLabel('6 位邮箱验证码').fill('135790')
  await page.getByLabel('确认新密码', { exact: true }).fill('different-secret')
  await page.getByRole('button', { name: '验证并重置密码' }).click()
  await expect(page.getByText('两次输入的新密码不一致，请重新确认。')).toBeVisible()
  await page.getByLabel('确认新密码', { exact: true }).fill('new-secret-789')
  await page.getByRole('button', { name: '验证并重置密码' }).click()
  await expect(page).toHaveURL(/#\/questions/)
  await expect(page.getByRole('heading', { name: /找到适合你的|练习复盘/ }).first()).toBeVisible()
  expect(resetConfirmed).toBe(true)

  expect(requests.find((item) => item.path === 'reset-request')?.body).toEqual({ email: 'reset@example.com' })
  const confirmBodies = requests.filter((item) => item.path === 'reset-confirm').map((item) => item.body)
  expect(confirmBodies.at(-1)).toEqual({ email: 'reset@example.com', code: '135790', new_password: 'new-secret-789' })
  expect(requests.some((item) => item.path === 'token:password' && item.body.password === 'new-secret-789')).toBe(true)
})

test('wrong password login points to the email-code reset flow with the email preserved', async ({ page }) => {
  await page.route('**/auth/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/health')) return json(route, 200, { name: 'GoTrue' })
    if (url.pathname.endsWith('/token')) return authFailure(route, 'invalid_credentials', 'Invalid login credentials')
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' })
  })
  await mockBaseAppRoutes(page)

  await page.goto('/#/login')
  await page.getByLabel('邮箱地址').fill('forgot@example.com')
  await page.getByLabel('密码', { exact: true }).fill('wrong-password')
  await page.getByRole('button', { name: '进入学习空间' }).click()
  await expect(page.locator('.auth-error')).toContainText('邮箱或密码不正确')
  const resetEntry = page.getByRole('button', { name: '用邮箱验证码重置密码' })
  await expect(resetEntry).toBeVisible()
  await resetEntry.click()

  await expect(page.getByRole('heading', { name: '找回你的账号' })).toBeVisible()
  await expect(page.getByLabel('邮箱地址')).toHaveValue('forgot@example.com')
  await expect(page.getByRole('button', { name: '发送重置验证码' })).toBeVisible()
})
