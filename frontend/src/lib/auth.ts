function fields(error: unknown): { code: string; message: string; status: number | undefined } {
  const value = error && typeof error === 'object' ? error as { code?: unknown; message?: unknown; status?: unknown } : {}
  return {
    code: typeof value.code === 'string' ? value.code : '',
    message: typeof value.message === 'string' ? value.message : '',
    status: typeof value.status === 'number' ? value.status : undefined,
  }
}

export function isAccountExistsError(error: unknown): boolean {
  const { code, message } = fields(error)
  return code === 'ACCOUNT_EXISTS'
    || code === 'user_already_exists'
    || code === 'email_exists'
    || /already registered|already exists|user already exists/i.test(message)
}

export function isEmailNotConfirmedError(error: unknown): boolean {
  const { code, message } = fields(error)
  return code === 'email_not_confirmed' || /email not confirmed/i.test(message)
}

export function isInvalidCredentialsError(error: unknown): boolean {
  const { code, message } = fields(error)
  return code === 'invalid_credentials' || /invalid login credentials/i.test(message)
}

export function isRateLimitError(error: unknown): boolean {
  const { code, message } = fields(error)
  return code === 'RATE_LIMITED'
    || code === 'over_email_send_rate_limit'
    || code === 'over_request_rate_limit'
    || /rate limit|too many requests/i.test(message)
}

export function isAlreadyVerifiedError(error: unknown): boolean {
  const { code, message } = fields(error)
  return code === 'ALREADY_VERIFIED' || /已完成验证/.test(message)
}

export function emailVerifiedFromError(error: unknown): boolean | null {
  const value = error && typeof error === 'object' ? error as { email_verified?: unknown } : null
  return typeof value?.email_verified === 'boolean' ? value.email_verified : null
}

export function sanitizeRedirect(value: unknown, fallback = '/questions'): string {
  if (typeof value !== 'string') return fallback
  if (!value.startsWith('/') || value.startsWith('//') || value.startsWith('/\\') || value.startsWith('/login')) return fallback
  return value
}

export function authErrorMessage(error: unknown, context: 'login' | 'register' | 'verify' | 'reset' | 'forgot' = 'login'): string {
  const { code, message } = fields(error)
  if (isEmailNotConfirmedError(error)) return '邮箱尚未验证，请先完成邮件验证。'
  if (isAlreadyVerifiedError(error)) return '邮箱已完成验证，请直接登录。'
  if (isAccountExistsError(error)) return '账号已经存在，请直接登录。'
  if (code === 'ACCOUNT_NOT_FOUND') return message || '未找到该邮箱对应的账号，请先注册。'
  if (isRateLimitError(error)) {
    if (context === 'login' || context === 'forgot') return '请求过于频繁，请稍后重试。'
    if (message && /(\d+)\s*秒后/.test(message)) return message
    return '请求过于频繁，请稍后再试。'
  }
  if (code === 'EMAIL_NOT_CONFIGURED') return message || '邮箱验证服务尚未配置，暂时无法发送验证码。'
  if (code === 'EMAIL_DELIVERY_FAILED') return message || '验证邮件发送失败，请稍后重试。'
  if (code === 'VALIDATION_ERROR') {
    if (context === 'register') return '请检查邮箱格式和密码长度（6–72 个字符）后重试。'
    if (context === 'reset') return '请检查验证码和密码（6–72 个字符）后重试。'
    return '输入内容不符合要求，请检查后重试。'
  }
  if (code === 'VERIFICATION_EXPIRED' || code === 'VERIFICATION_TOO_MANY_ATTEMPTS' || code === 'VERIFICATION_INVALID' || code === 'VERIFICATION_UNAVAILABLE') {
    return message || '验证码校验失败，请重新输入或重新发送。'
  }
  if (isInvalidCredentialsError(error)) return '邮箱或密码不正确，请重新输入。'
  if (code === 'INVALID_EMAIL' || /unable to validate email|invalid email/i.test(message)) return '邮箱格式无效，请检查后重试。'
  if (code === 'WEAK_PASSWORD' || /password should be at least|weak password/i.test(message)) {
    return code === 'WEAK_PASSWORD' && message ? message : '密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。'
  }
  if (message.includes('请求超时')) return message
  if (message.includes('离线单文件页面')) return message
  if (message.includes('无法连接服务') || /failed to fetch|networkerror|fetch failed/i.test(message)) return '网络连接失败，请检查网络后重试。'
  if (context === 'forgot') return message ? `重置邮件发送失败：${message}` : '重置邮件发送失败，请稍后重试。'
  if (message && /验证码|账号|邮箱|密码|发送/.test(message)) return message
  return '登录服务暂不可用，请稍后重试。'
}
