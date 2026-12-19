import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const state = vi.hoisted(() => ({
  configured: true,
  healthy: true,
  session: null as any,
  signOut: vi.fn(async () => ({ error: null })),
  reset: vi.fn(async () => ({ data: {}, error: null })),
  onAuthStateChange: vi.fn(),
}))

vi.mock('../lib/supabase', () => ({
  get isSupabaseConfigured() { return state.configured },
  checkSupabaseHealth: vi.fn(async () => state.healthy),
  requireSupabase: () => ({
    auth: {
      getSession: async () => ({ data: { session: state.session }, error: null }),
      onAuthStateChange: state.onAuthStateChange,
      signInWithPassword: async () => ({ data: { session: state.session }, error: null }),
      signOut: state.signOut,
      resetPasswordForEmail: state.reset,
    },
  }),
  supabase: {},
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
    state.signOut.mockClear()
    state.reset.mockClear()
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

  it('delegates password reset to Supabase with a local redirect URL', async () => {
    const auth = useAuthStore()
    await auth.initialize()
    await auth.requestPasswordReset('student@example.com')
    expect(state.reset).toHaveBeenCalledWith('student@example.com', { redirectTo: 'http://localhost:5173/' })
  })
})
