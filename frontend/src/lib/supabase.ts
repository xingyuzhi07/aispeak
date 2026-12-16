import { createClient, type SupabaseClient } from '@supabase/supabase-js'

const url = String(import.meta.env.VITE_SUPABASE_URL ?? '').replace(/\/$/, '')
const key = String(import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? '')
export const isSupabaseConfigured = typeof window !== 'undefined' && Boolean(url && key && !url.includes('your-project.supabase.co'))
export const supabase: SupabaseClient | null = isSupabaseConfigured
  ? createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } })
  : null

export function requireSupabase() {
  if (!supabase) throw new Error('Supabase 未配置，当前只能使用本地演示')
  return supabase
}
