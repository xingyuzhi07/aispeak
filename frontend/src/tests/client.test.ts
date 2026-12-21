import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const state = vi.hoisted(() => ({
  error: null as any,
  session: { access_token: 'test-token' } as any,
}))

vi.mock('../lib/supabase', () => ({
  requireSupabase: () => ({
    auth: {
      getSession: async () => ({ data: { session: state.session }, error: state.error }),
    },
  }),
}))

import { api, publicApi } from '../api/client'

describe('api client errors and timeout', () => {
  const originalFetch = globalThis.fetch
  beforeEach(() => {
    state.error = null
    state.session = { access_token: 'test-token' }
    vi.useRealTimers()
  })
  afterEach(() => {
    globalThis.fetch = originalFetch
    vi.useRealTimers()
  })

  it('returns JSON responses and handles 204', async () => {
    globalThis.fetch = vi.fn(async (input: any, init: any) => {
      expect(String(input)).toContain('/api/v1/questions')
      expect(init.headers.get('Authorization')).toBe('Bearer test-token')
      return new Response(JSON.stringify({ ok: true }), { status: 200, headers: { 'Content-Type': 'application/json' } })
    }) as any
    await expect(api('/questions')).resolves.toEqual({ ok: true })

    globalThis.fetch = vi.fn(async () => new Response(null, { status: 204 })) as any
    await expect(api('/recordings/x', { method: 'DELETE' })).resolves.toBeUndefined()
  })

  it('maps network failures to an actionable message', async () => {
    globalThis.fetch = vi.fn(async () => { throw new TypeError('Failed to fetch') }) as any
    await expect(api('/questions')).rejects.toThrow('无法连接服务')
  })

  it('preserves problem status and detail for non-2xx responses', async () => {
    globalThis.fetch = vi.fn(async () => new Response(JSON.stringify({ detail: 'Session not found', code: 'NOT_FOUND', retryable: false }), { status: 404, headers: { 'Content-Type': 'application/problem+json' } })) as any
    await expect(api('/sessions/1')).rejects.toMatchObject({ message: 'Session not found', status: 404, code: 'NOT_FOUND', retryable: false })
  })

  it('falls back to a readable message when the error body is not JSON', async () => {
    globalThis.fetch = vi.fn(async () => new Response('oops', { status: 503 })) as any
    await expect(api('/reports')).rejects.toThrow('HTTP 503')
  })

  it('surfaces unauthenticated sessions without calling the network', async () => {
    state.session = null
    const fetchSpy = vi.fn()
    globalThis.fetch = fetchSpy as any
    await expect(api('/questions')).rejects.toThrow('UNAUTHENTICATED')
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('publicApi skips auth even without a session and omits Authorization', async () => {
    state.session = null
    const fetchSpy = vi.fn(async (_input: any, init: any) => {
      expect(init.headers.has('Authorization')).toBe(false)
      return new Response(JSON.stringify({ status: 'verification_sent' }), { status: 202, headers: { 'Content-Type': 'application/json' } })
    })
    globalThis.fetch = fetchSpy as any
    await expect(publicApi('/auth/register', { method: 'POST', body: '{}' })).resolves.toEqual({ status: 'verification_sent' })
    expect(fetchSpy).toHaveBeenCalledTimes(1)
  })

  it('aborts requests after the timeout', async () => {
    vi.useFakeTimers()
    globalThis.fetch = vi.fn((_input: any, init: any) => new Promise((_resolve, reject) => {
      init.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
    })) as any
    const pending = api('/reports')
    const assertion = expect(pending).rejects.toThrow('请求超时')
    await vi.advanceTimersByTimeAsync(30000)
    await assertion
  })
})
