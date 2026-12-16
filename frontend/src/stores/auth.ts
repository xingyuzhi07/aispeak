import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { fallbackAvatar, getAvatarPreset } from '../data/avatars'
import type { AvatarValue } from '../types'

const STORAGE_KEY = 'aispeak-auth-v1'
const AVATAR_STORAGE_KEY = 'aispeak-avatar-v1'
const MAX_CUSTOM_AVATAR_LENGTH = 1_500_000
export interface DemoUser { nickname: string; email: string }
interface StoredAuth { isLoggedIn: true; user: DemoUser }
type AvatarMap = Record<string, AvatarValue>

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
      if (email && isValidAvatar(avatar)) avatars[email] = avatar
    })
    return avatars
  } catch {
    return {}
  }
}

function avatarForUser(user: DemoUser | null): AvatarValue | null {
  if (!user) return null
  return readAvatarMap()[user.email] ?? fallbackAvatar(user.email, user.nickname)
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<DemoUser | null>(readAuth())
  const avatar = ref<AvatarValue | null>(avatarForUser(user.value))
  const isLoggedIn = computed(() => user.value !== null)

  function persist() {
    if (!user.value) return
    const payload: StoredAuth = { isLoggedIn: true, user: user.value }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
  }
  function persistAvatar(value: AvatarValue) {
    if (!user.value) throw new Error('请先登录后再设置头像')
    const avatars = readAvatarMap()
    avatars[user.value.email] = value
    localStorage.setItem(AVATAR_STORAGE_KEY, JSON.stringify(avatars))
  }
  function login(email = 'demo@aispeak.cn', nickname = '林同学') {
    const nextUser = { email, nickname }
    user.value = nextUser
    avatar.value = avatarForUser(nextUser)
    persist()
  }
  function register(email = 'demo@aispeak.cn', nickname = '林同学') {
    login(email, nickname)
  }
  function logout() {
    user.value = null
    avatar.value = null
    localStorage.removeItem(STORAGE_KEY)
  }
  function updateProfile(nickname: string) {
    const normalized = nickname.trim()
    if (!normalized || normalized.length > 40) throw new Error('昵称需为 1–40 个字符')
    if (!user.value) return
    user.value.nickname = normalized
    persist()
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

  return { isLoggedIn, user, avatar, login, register, logout, updateProfile, setAvatar, resetAvatar, removeCustomAvatar }
})
