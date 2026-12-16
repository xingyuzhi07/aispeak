import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { FavoriteItem, FavoriteType } from '../types'

const STORAGE_KEY = 'aispeak-favorites-v1'
const builtInTypes: FavoriteType[] = ['question', 'report', 'expression']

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
function readFavorites(): FavoriteItem[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(value)) return []
    const seen = new Set<string>()
    return value.filter(validItem).filter((item) => {
      const key = `${item.type}:${item.targetId}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    }).map((item) => ({ ...item, id: `${item.type}:${item.targetId}` }))
  } catch {
    return []
  }
}

export const useFavoritesStore = defineStore('favorites', () => {
  const favorites = ref<FavoriteItem[]>(readFavorites())
  function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(favorites.value))
  }
  function favoritesByType(type?: FavoriteType) {
    return favorites.value.filter((item) => !type || item.type === type).sort((a, b) => b.createdAt - a.createdAt)
  }
  function isFavorite(type: FavoriteType, targetId: string) {
    return favorites.value.some((item) => item.type === type && item.targetId === targetId)
  }
  function toggleFavorite(item: FavoriteItem) {
    const id = `${item.type}:${item.targetId}`
    const exists = favorites.value.some((favorite) => favorite.id === id)
    if (exists) {
      favorites.value = favorites.value.filter((favorite) => favorite.id !== id)
      persist()
      return false
    }
    favorites.value.push({ ...item, id, createdAt: item.createdAt || Date.now() })
    persist()
    return true
  }
  function removeFavorite(id: string) {
    favorites.value = favorites.value.filter((item) => item.id !== id)
    persist()
  }

  return { favorites, favoritesByType, isFavorite, toggleFavorite, removeFavorite, builtInTypes }
})
