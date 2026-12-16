import { requireSupabase } from '../lib/supabase'

const API_URL = String(import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { data: { session }, error } = await requireSupabase().auth.getSession()
  if (error) throw error
  if (!session) throw new Error('UNAUTHENTICATED')
  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${session.access_token}`)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const response = await fetch(`${API_URL}/api/v1${path}`, { ...init, headers })
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}))
    throw Object.assign(new Error(problem.detail || `HTTP ${response.status}`), problem)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
