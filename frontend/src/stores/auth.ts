import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { Session } from '@supabase/supabase-js'
import { fallbackAvatar, getAvatarPreset } from '../data/avatars'
import { isSupabaseConfigured, requireSupabase } from '../lib/supabase'
import { normalizeActorEmail } from '../lib/localActor'
import type { AvatarValue } from '../types'

const STORAGE_KEY = 'aispeak-auth-v1'
const AVATAR_STORAGE_KEY = 'aispeak-avatar-v1'
const MAX_CUSTOM_AVATAR_LENGTH = 1_500_000
export interface DemoUser { nickname: string; email: string }
interface StoredAuth { isLoggedIn: true; user: DemoUser }
type AvatarMap = Record<string, AvatarValue>
type ServiceStatus = 'local' | 'checking' | 'connected' | 'unavailable'

function readAuth(): DemoUser | null {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    if (!value || typeof value !== 'object') return null
    const stored = value as Partial<StoredAuth>
    const user = stored.user
    if (stored.isLoggedIn !== true || !user || typeof user !== 'object') return null
    if (typeof user.nickname !== 'string' || !user.nickname.trim() || user.nickname.length > 40) return null
    if (typeof user.email !== 'string' || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(user.email)) return null
    return { nickname: user.nickname.trim(), email: user.email.trim() }
  } catch {
    return null
  }
}

export function isValidAvatar(value: unknown): value is AvatarValue {
  if (!value || typeof value !== 'object') return false
  const avatar = value as Partial<AvatarValue>
  if (avatar.kind === 'preset') {
    return typeof avatar.presetId === 'string' && Boolean(getAvatarPreset(avatar.presetId))
  }
  if (avatar.kind !== 'custom' || typeof avatar.dataUrl !== 'string') return false
  return avatar.dataUrl.length >= 32
    && avatar.dataUrl.length <= MAX_CUSTOM_AVATAR_LENGTH
    && /^data:image\/(png|jpeg|webp);base64,[a-z0-9+/=\s]+$/i.test(avatar.dataUrl)
}

function readAvatarMap(): AvatarMap {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(AVATAR_STORAGE_KEY) ?? '{}')
    if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
    const avatars: AvatarMap = Object.create(null) as AvatarMap
    Object.entries(value).forEach(([email, avatar]) => {
      const key = normalizeActorEmail(email)
      if (key && isValidAvatar(avatar)) avatars[key] = avatar
    })
    return avatars
  } catch {
    return {}
  }
}

function avatarForUser(user: DemoUser | null): AvatarValue | null {
  if (!user) return null
  return readAvatarMap()[normalizeActorEmail(user.email)] ?? fallbackAvatar(user.email, user.nickname)
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<DemoUser | null>(isSupabaseConfigured ? null : readAuth())
  const avatar = ref<AvatarValue | null>(avatarForUser(user.value))
  const ready = ref(!isSupabaseConfigured)
  const mode = ref<'demo' | 'supabase'>(isSupabaseConfigured ? 'supabase' : 'demo')
  const serviceStatus = ref<ServiceStatus>(isSupabaseConfigured ? 'checking' : 'local')
  const isLoggedIn = computed(() => user.value !== null)
  const isRealSession = computed(() => mode.value === 'supabase' && serviceStatus.value === 'connected' && user.value !== null)
  let initialization: Promise<void> | null = null
  let listening = false

  function applySession(session: Session | null) {
    const email = session?.user.email
    if (email) {
      const metadata = session?.user.user_metadata as Record<string, unknown> | undefined
      const nickname = typeof metadata?.nickname === 'string' && metadata.nickname.trim()
        ? metadata.nickname.trim().slice(0, 40)
        : email.split('@')[0].slice(0, 40) || '学习者'
      user.value = { email, nickname }
      avatar.value = avatarForUser(user.value)
      mode.value = 'supabase'
      serviceStatus.value = 'connected'
    } else {
      user.value = null
      avatar.value = null
    }
    serviceStatus.value = 'connected'
    ready.value = true
  }
  function initialize() {
    if (!isSupabaseConfigured) {
      ready.value = true
      return Promise.resolve()
    }
    if (initialization) return initialization
    initialization = (async () => {
      try {
        let timer: ReturnType<typeof setTimeout> | undefined
        const sessionResult = await Promise.race([
          requireSupabase().auth.getSession(),
          new Promise<never>((_, reject) => {
            timer = setTimeout(() => reject(new Error('Supabase session check timed out')), 8000)
          }),
        ]).finally(() => { if (timer) clearTimeout(timer) })
        if (sessionResult.error) throw sessionResult.error
        applySession(sessionResult.data.session)
        if (!listening) {
          requireSupabase().auth.onAuthStateChange((_event, session) => applySession(session))
          listening = true
        }
      } catch {
        if (!user.value) {
          user.value = readAuth()
          avatar.value = avatarForUser(user.value)
        }
        mode.value = 'demo'
        serviceStatus.value = 'unavailable'
        ready.value = true
      }
    })()
    return initialization
  }
  function persist() {
    if (!user.value) return
    const payload: StoredAuth = { isLoggedIn: true, user: user.value }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
  }
  function persistAvatar(value: AvatarValue) {
    if (!user.value) throw new Error('请先登录后再设置头像')
    const avatars = readAvatarMap()
    avatars[normalizeActorEmail(user.value.email)] = value
    localStorage.setItem(AVATAR_STORAGE_KEY, JSON.stringify(avatars))
  }
  function login(email = 'demo@aispeak.cn', nickname = '林同学') {
    const nextUser = { email, nickname }
    mode.value = 'demo'
    serviceStatus.value = 'local'
    ready.value = true
    user.value = nextUser
    avatar.value = avatarForUser(nextUser)
    persist()
  }
  function register(email = 'demo@aispeak.cn', nickname = '林同学') {
    login(email, nickname)
  }
  async function loginWithSupabase(email: string, password: string) {
    const { data, error } = await requireSupabase().auth.signInWithPassword({ email, password })
    if (error) throw error
    applySession(data.session)
  }
  async function registerWithSupabase(email: string, password: string, nickname = '林同学') {
    const { data, error } = await requireSupabase().auth.signUp({ email, password, options: { data: { nickname } } })
    if (error) throw error
    serviceStatus.value = 'connected'
    if (!data.session) return true
    applySession(data.session)
    return false
  }
  function logout() {
    const signOut = mode.value === 'supabase'
    user.value = null
    avatar.value = null
    localStorage.removeItem(STORAGE_KEY)
    if (signOut) void requireSupabase().auth.signOut()
  }
  function updateProfile(nickname: string) {
    const normalized = nickname.trim()
    if (!normalized || normalized.length > 40) throw new Error('昵称需为 1–40 个字符')
    if (!user.value) return
    user.value.nickname = normalized
    persist()
    if (mode.value === 'supabase') void requireSupabase().auth.updateUser({ data: { nickname: normalized } })
  }
  function setAvatar(value: AvatarValue) {
    if (!isValidAvatar(value)) throw new Error('头像数据无效，请重新选择')
    const nextAvatar: AvatarValue = value.kind === 'preset'
      ? { kind: 'preset', presetId: value.presetId }
      : { kind: 'custom', dataUrl: value.dataUrl }
    persistAvatar(nextAvatar)
    avatar.value = nextAvatar
  }
  function resetAvatar() {
    if (!user.value) return
    setAvatar(fallbackAvatar(user.value.email, user.value.nickname))
  }
  function removeCustomAvatar() {
    resetAvatar()
  }

  return {
    isLoggedIn, isRealSession, isSupabaseConfigured, user, avatar, ready, mode, serviceStatus,
    initialize, login, register, loginWithSupabase, registerWithSupabase, logout, updateProfile,
    setAvatar, resetAvatar, removeCustomAvatar,
  }
})
