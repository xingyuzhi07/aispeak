import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const state = vi.hoisted(() => ({
  configured: true,
  healthy: true,
  session: null as any,
  signInError: null as any,
  getSessionError: null as any,
  signOut: vi.fn(async () => ({ error: null })),
  onAuthStateChange: vi.fn(),
  registerAccount: vi.fn(),
  resendVerificationCode: vi.fn(),
  verifyEmailCode: vi.fn(),
  requestPasswordResetCode: vi.fn(),
  resetPasswordWithCode: vi.fn(),
}))

vi.mock('../lib/supabase', () => ({
  get isSupabaseConfigured() { return state.configured },
  checkSupabaseHealth: vi.fn(async () => state.healthy),
  requireSupabase: () => ({
    auth: {
      getSession: async () => ({ data: { session: state.session }, error: state.getSessionError }),
      onAuthStateChange: state.onAuthStateChange,
      signInWithPassword: async () => ({ data: { session: state.signInError ? null : state.session }, error: state.signInError }),
      signOut: state.signOut,
    },
  }),
  supabase: {},
}))

vi.mock('../api/auth', () => ({
  registerAccount: state.registerAccount,
  resendVerificationCode: state.resendVerificationCode,
  verifyEmailCode: state.verifyEmailCode,
  requestPasswordResetCode: state.requestPasswordResetCode,
  resetPasswordWithCode: state.resetPasswordWithCode,
}))

const storage = new Map<string, string>()
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.delete(key),
})
vi.stubGlobal('window', { location: { origin: 'http://localhost:5173', pathname: '/' } })

import { useAuthStore } from '../stores/auth'

describe('auth service status and lifecycle', () => {
  beforeEach(() => {
    storage.clear()
    state.healthy = true
    state.session = null
    state.signInError = null
    state.getSessionError = null
    state.onAuthStateChange.mockReset()
    Object.values(state).forEach((value) => {
      if (value && typeof value === 'object' && 'mockClear' in value) (value as { mockClear: () => void }).mockClear()
    })
    setActivePinia(createPinia())
  })

  it('reports ready (not connected) when Supabase is reachable without an active session', async () => {
    const auth = useAuthStore()
    await auth.initialize()
    expect(auth.serviceStatus).toBe('ready')
    expect(auth.isLoggedIn).toBe(false)
    expect(auth.isRealSession).toBe(false)
  })

  it('marks the service unavailable offline and falls back to local demo auth if present', async () => {
    state.healthy = false
    storage.set('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '离线同学', email: 'offline@example.com' } }))
    const auth = useAuthStore()
    await auth.initialize()
    expect(auth.serviceStatus).toBe('unavailable')
    expect(auth.mode).toBe('demo')
    expect(auth.isRealSession).toBe(false)
    expect(auth.user?.nickname).toBe('离线同学')
  })

  it('keeps a seeded offline demo fallback when Supabase emits an initial null session', async () => {
    state.healthy = false
    storage.set('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '离线同学', email: 'offline@example.com' } }))
    let listener: ((event: string, session: unknown) => void) | undefined
    state.onAuthStateChange.mockImplementation((callback: (event: string, session: unknown) => void) => {
      listener = callback
      return { data: { subscription: { unsubscribe: () => undefined } } }
    })
    const auth = useAuthStore()
    await auth.initialize()
    expect(auth.user?.email).toBe('offline@example.com')
    listener?.('INITIAL_SESSION', null)
    expect(auth.user?.email).toBe('offline@example.com')
    expect(auth.isLoggedIn).toBe(true)
    listener?.('SIGNED_OUT', null)
    expect(auth.isLoggedIn).toBe(false)
  })

  it('upgrades an offline fallback when the auth listener receives a real session', async () => {
    state.healthy = false
    storage.set('aispeak-auth-v1', JSON.stringify({ isLoggedIn: true, user: { nickname: '离线同学', email: 'offline@example.com' } }))
    let listener: ((event: string, session: unknown) => void) | undefined
    state.onAuthStateChange.mockImplementation((callback: (event: string, session: unknown) => void) => {
      listener = callback
      return { data: { subscription: { unsubscribe: () => undefined } } }
    })
    const auth = useAuthStore()
    await auth.initialize()
    listener?.('SIGNED_IN', { user: { email: 'real@example.com', user_metadata: { nickname: '真实同学' } } })
    expect(auth.isRealSession).toBe(true)
    expect(auth.serviceStatus).toBe('connected')
    expect(auth.user).toEqual({ nickname: '真实同学', email: 'real@example.com' })
  })

  it('still registers the auth listener when the initial session check fails', async () => {
    state.getSessionError = new Error('session check failed')
    const auth = useAuthStore()
    await auth.initialize()
    await auth.initialize()
    expect(state.onAuthStateChange).toHaveBeenCalledTimes(1)
    expect(auth.serviceStatus).toBe('unavailable')
    expect(auth.isLoggedIn).toBe(false)
  })

  it('treats a verified session as connected and real', async () => {
    state.session = { user: { email: 'real@example.com', user_metadata: { nickname: '真实同学' } } }
    const auth = useAuthStore()
    await auth.initialize()
    expect(auth.serviceStatus).toBe('connected')
    expect(auth.isRealSession).toBe(true)
    expect(auth.user).toEqual({ nickname: '真实同学', email: 'real@example.com' })
  })

  it('signs out the Supabase client even after a demo-mode login and returns to ready', async () => {
    const auth = useAuthStore()
    await auth.initialize()
    auth.login('demo@aispeak.cn')
    expect(auth.mode).toBe('demo')
    auth.logout()
    expect(state.signOut).toHaveBeenCalledTimes(1)
    expect(auth.serviceStatus).toBe('ready')
    expect(storage.has('aispeak-auth-v1')).toBe(false)
  })

  it('delegates email-code password reset to the backend and maps the response', async () => {
    state.requestPasswordResetCode.mockResolvedValue({
      status: 'sent',
      email: 'student@example.com',
      email_verified: false,
      expires_in_seconds: 600,
      resend_cooldown_seconds: 60,
    })
    state.resetPasswordWithCode.mockResolvedValue({ status: 'reset', email: 'student@example.com' })
    const auth = useAuthStore()
    await auth.initialize()
    await expect(auth.requestEmailPasswordReset(' student@example.com ')).resolves.toEqual({
      email: 'student@example.com',
      emailVerified: false,
      expiresInSeconds: 600,
      resendCooldownSeconds: 60,
    })
    expect(state.requestPasswordResetCode).toHaveBeenCalledWith('student@example.com')
    await expect(auth.resetEmailPasswordWithCode(' student@example.com ', ' 123456 ', 'new-secret')).resolves.toEqual({
      status: 'reset',
      email: 'student@example.com',
    })
    expect(state.resetPasswordWithCode).toHaveBeenCalledWith('student@example.com', '123456', 'new-secret')
  })

  it('registers through the verification API and stays ready until the code is verified', async () => {
    state.registerAccount.mockResolvedValue({
      status: 'verification_sent',
      email: 'new@example.com',
      expires_in_seconds: 600,
      resend_cooldown_seconds: 60,
    })
    const auth = useAuthStore()
    await auth.initialize()
    const result = await auth.registerEmailAccount(' New@Example.com ', 'secret123')
    expect(state.registerAccount).toHaveBeenCalledWith({ email: 'New@Example.com', password: 'secret123', nickname: undefined })
    expect(result).toEqual({ status: 'verification-sent', email: 'new@example.com', expiresInSeconds: 600, resendCooldownSeconds: 60 })
    expect(auth.isLoggedIn).toBe(false)
    expect(auth.serviceStatus).toBe('ready')
  })

  it('turns an ACCOUNT_EXISTS error into an existing-account result with verification metadata', async () => {
    state.registerAccount.mockRejectedValueOnce(Object.assign(new Error('账号已经存在，请直接登录。'), { code: 'ACCOUNT_EXISTS', status: 409, email_verified: true }))
    state.registerAccount.mockRejectedValueOnce(Object.assign(new Error('账号已经存在，请直接登录。'), { code: 'ACCOUNT_EXISTS', status: 409 }))
    const auth = useAuthStore()
    await auth.initialize()
    await expect(auth.registerEmailAccount('old@example.com', 'secret123')).resolves.toEqual({ status: 'account-exists', emailVerified: true })
    await expect(auth.registerEmailAccount('old@example.com', 'secret123')).resolves.toEqual({ status: 'account-exists', emailVerified: null })
  })

  it('delegates resend and verification code calls to the API', async () => {
    state.resendVerificationCode.mockResolvedValue({ status: 'sent', resend_cooldown_seconds: 60 })
    state.verifyEmailCode.mockResolvedValue({ status: 'verified', email: 'new@example.com' })
    const auth = useAuthStore()
    await auth.initialize()
    await expect(auth.resendEmailVerification(' new@example.com ')).resolves.toEqual({ resendCooldownSeconds: 60 })
    expect(state.resendVerificationCode).toHaveBeenCalledWith('new@example.com')
    await expect(auth.verifyEmailWithCode(' new@example.com ', ' 123456 ')).resolves.toEqual({ status: 'verified', email: 'new@example.com' })
    expect(state.verifyEmailCode).toHaveBeenCalledWith('new@example.com', '123456')
  })

  it('applies the Supabase session after a successful login and surfaces login errors', async () => {
    const auth = useAuthStore()
    await auth.initialize()
    expect(auth.isLoggedIn).toBe(false)
    state.session = { user: { email: 'real@example.com', user_metadata: { nickname: '真实同学' } } }
    await auth.loginWithSupabase(' real@example.com ', 'secret123')
    expect(auth.isRealSession).toBe(true)
    expect(auth.isLoggedIn).toBe(true)
    expect(auth.user?.email).toBe('real@example.com')

    state.signInError = new Error('Email not confirmed')
    await expect(auth.loginWithSupabase('pending@example.com', 'secret123')).rejects.toThrow('Email not confirmed')

    state.signInError = null
    state.session = null
    await expect(auth.loginWithSupabase('empty@example.com', 'secret123')).rejects.toThrow('登录未返回有效会话')
  })
})
