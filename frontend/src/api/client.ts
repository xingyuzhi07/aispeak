import { requireSupabase } from '../lib/supabase'

const API_URL = String(import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')
const REQUEST_TIMEOUT_MS = 30000

async function request<T>(path: string, init: RequestInit, authenticated: boolean): Promise<T> {
  if (!authenticated && typeof window !== 'undefined' && window.location.protocol === 'file:') {
    throw new Error('当前是离线单文件页面，无法连接注册/登录服务。请改用 http://localhost:5173 打开页面后重试。')
  }
  const headers = new Headers(init.headers)
  if (authenticated) {
    const { data: { session }, error } = await requireSupabase().auth.getSession()
    if (error) throw error
    if (!session) throw new Error('UNAUTHENTICATED')
    headers.set('Authorization', `Bearer ${session.access_token}`)
  }
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, REQUEST_TIMEOUT_MS)
  const external = init.signal
  const onExternalAbort = () => controller.abort()
  if (external) {
    if (external.aborted) controller.abort()
    else external.addEventListener('abort', onExternalAbort, { once: true })
  }
  let response: Response
  try {
    response = await fetch(`${API_URL}/api/v1${path}`, { ...init, headers, signal: controller.signal })
  } catch (cause) {
    if (timedOut) throw new Error('请求超时，请检查网络后重试。')
    if (external?.aborted) throw cause
    throw new Error('无法连接服务，请检查网络或稍后重试。')
  } finally {
    clearTimeout(timer)
    external?.removeEventListener('abort', onExternalAbort)
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}))
    const message = typeof problem.detail === 'string' && problem.detail
      ? problem.detail
      : `服务暂时不可用（HTTP ${response.status}），请稍后重试。`
    throw Object.assign(new Error(message), { status: response.status, ...problem })
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  return request<T>(path, init, true)
}

export function publicApi<T>(path: string, init: RequestInit = {}): Promise<T> {
  return request<T>(path, init, false)
}
