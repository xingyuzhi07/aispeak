import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import type { FavoriteItem, FavoriteType } from '../types'
import { normalizeActorEmail } from '../lib/localActor'
import { useAuthStore } from './auth'

const STORAGE_KEY = 'aispeak-favorites-v1'
const builtInTypes: FavoriteType[] = ['question', 'report', 'expression']
const DAMAGE_WARNING = '检测到受损的本地收藏记录，已隔离异常条目；合法收藏仍会保留。'
const SAVE_WARNING = '浏览器暂时无法保存本地收藏，本次更改仅在当前页面有效。'

type FavoriteMap = Record<string, FavoriteItem[]>
interface StoredFavorites { version: 2; users: FavoriteMap }
interface ParsedFavorites { users: FavoriteMap; legacy: FavoriteItem[] | null; damaged: boolean }

function validItem(value: unknown): value is FavoriteItem {
  if (!value || typeof value !== 'object') return false
  const item = value as Partial<FavoriteItem>
  return typeof item.id === 'string' && item.id.length > 0
    && typeof item.type === 'string' && item.type.length > 0
    && typeof item.targetId === 'string' && item.targetId.length > 0
    && typeof item.title === 'string' && item.title.length > 0
    && typeof item.subtitle === 'string'
    && typeof item.route === 'string' && item.route.startsWith('/')
    && typeof item.createdAt === 'number' && Number.isFinite(item.createdAt) && item.createdAt > 0
    && (item.exam === undefined || item.exam === 'IELTS' || item.exam === 'TOEFL')
}

function normalizeItems(value: unknown): { items: FavoriteItem[]; damaged: boolean } {
  if (!Array.isArray(value)) return { items: [], damaged: value !== undefined && value !== null }
  let damaged = false
  const seen = new Set<string>()
  const items: FavoriteItem[] = []
  value.forEach((entry) => {
    if (!validItem(entry)) {
      damaged = true
      return
    }
    const key = `${entry.type}:${entry.targetId}`
    if (seen.has(key)) return
    seen.add(key)
    items.push({ ...entry, id: key })
  })
  return { items, damaged }
}

function mergeItems(existing: FavoriteItem[], incoming: FavoriteItem[]) {
  const seen = new Set<string>()
  const merged: FavoriteItem[] = []
  ;[...existing, ...incoming].forEach((item) => {
    const key = `${item.type}:${item.targetId}`
    if (seen.has(key)) return
    seen.add(key)
    merged.push({ ...item, id: key })
  })
  return merged
}

function parseStored(raw: unknown): ParsedFavorites {
  if (raw === null || raw === undefined) return { users: {}, legacy: null, damaged: false }
  if (Array.isArray(raw)) {
    const { items, damaged } = normalizeItems(raw)
    return { users: {}, legacy: items, damaged }
  }
  if (typeof raw !== 'object') return { users: {}, legacy: null, damaged: true }
  const root = raw as Record<string, unknown>
  if (!root.users || typeof root.users !== 'object' || Array.isArray(root.users)) {
    return { users: {}, legacy: null, damaged: true }
  }
  const users: FavoriteMap = {}
  let damaged = false
  Object.entries(root.users as Record<string, unknown>).forEach(([rawEmail, list]) => {
    const email = normalizeActorEmail(rawEmail)
    if (!email) {
      damaged = true
      return
    }
    const normalized = normalizeItems(list)
    if (normalized.damaged) damaged = true
    const previous = users[email] ?? []
    users[email] = mergeItems(previous, normalized.items)
  })
  return { users, legacy: null, damaged }
}

export const useFavoritesStore = defineStore('favorites', () => {
  const auth = useAuthStore()
  const email = ref('')
  const users = ref<FavoriteMap>({})
  const storageWarning = ref('')
  let initialized = false

  function readRaw(): unknown {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    } catch {
      return { __damaged: true }
    }
  }

  function persist() {
    if (!email.value) return false
    try {
      const payload: StoredFavorites = { version: 2, users: users.value }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
      if (storageWarning.value === SAVE_WARNING) storageWarning.value = ''
      return true
    } catch {
      storageWarning.value = SAVE_WARNING
      return false
    }
  }

  function load() {
    const raw = readRaw()
    const parsed = raw && typeof raw === 'object' && '__damaged' in raw
      ? { users: {}, legacy: null, damaged: true }
      : parseStored(raw)
    users.value = parsed.users
    storageWarning.value = parsed.damaged ? DAMAGE_WARNING : ''
    if (!email.value) return
    if (parsed.legacy !== null) {
      const existing = users.value[email.value] ?? []
      users.value = { ...users.value, [email.value]: mergeItems(existing, parsed.legacy) }
      persist()
      if (parsed.damaged && storageWarning.value !== SAVE_WARNING) storageWarning.value = DAMAGE_WARNING
    }
  }

  watch(() => auth.user?.email, (value) => {
    const next = normalizeActorEmail(value)
    if (initialized && next === email.value) return
    initialized = true
    email.value = next
    load()
  }, { immediate: true })

  const favorites = computed(() => email.value ? users.value[email.value] ?? [] : [])

  function favoritesByType(type?: FavoriteType) {
    return favorites.value.filter((item) => !type || item.type === type).sort((a, b) => b.createdAt - a.createdAt)
  }
  function isFavorite(type: FavoriteType, targetId: string) {
    return favorites.value.some((item) => item.type === type && item.targetId === targetId)
  }
  function toggleFavorite(item: FavoriteItem) {
    if (!email.value) return false
    const id = `${item.type}:${item.targetId}`
    const current = users.value[email.value] ?? []
    const exists = current.some((favorite) => favorite.id === id)
    const next = exists
      ? current.filter((favorite) => favorite.id !== id)
      : [...current, { ...item, id, createdAt: item.createdAt || Date.now() }]
    users.value = { ...users.value, [email.value]: next }
    persist()
    return !exists
  }
  function removeFavorite(id: string) {
    if (!email.value) return
    const current = users.value[email.value] ?? []
    const next = current.filter((item) => item.id !== id)
    users.value = { ...users.value, [email.value]: next }
    persist()
  }

  return { favorites, favoritesByType, isFavorite, toggleFavorite, removeFavorite, builtInTypes, storageWarning }
})
