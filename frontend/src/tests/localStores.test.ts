import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'
import { useFeedbackStore } from '../stores/feedback'
import type { FavoriteItem } from '../types'

const storage = new Map<string, string>()
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.delete(key),
})
vi.stubGlobal('crypto', { randomUUID: () => 'test-uuid' })

const favorite: FavoriteItem = {
  id: 'question:ielts-p2-skill',
  type: 'question',
  targetId: 'ielts-p2-skill',
  title: 'Describe a skill',
  subtitle: 'IELTS · Part 2',
  exam: 'IELTS',
  route: '/questions?exam=IELTS',
  createdAt: 1,
}

describe('local demo stores', () => {
  beforeEach(() => {
    storage.clear()
    setActivePinia(createPinia())
  })

  it('persists demo login, updates profile and logs out', () => {
    const auth = useAuthStore()
    expect(auth.isLoggedIn).toBe(false)
    auth.login()
    expect(auth.user).toEqual({ nickname: '林同学', email: 'demo@aispeak.cn' })
    auth.updateProfile('新昵称')
    setActivePinia(createPinia())
    const restored = useAuthStore()
    expect(restored.user?.nickname).toBe('新昵称')
    restored.logout()
    expect(restored.isLoggedIn).toBe(false)
    expect(storage.has('aispeak-auth-v1')).toBe(false)
  })

  it('rejects damaged auth and favorites data without breaking', () => {
    storage.set('aispeak-auth-v1', '{broken')
    storage.set('aispeak-favorites-v1', '{}')
    expect(useAuthStore().isLoggedIn).toBe(false)
    expect(useFavoritesStore().favorites).toEqual([])
  })

  it('deduplicates favorites by type and target, filters and removes them', () => {
    const favorites = useFavoritesStore()
    expect(favorites.toggleFavorite(favorite)).toBe(true)
    expect(favorites.toggleFavorite(favorite)).toBe(false)
    expect(favorites.favorites).toHaveLength(0)
    favorites.toggleFavorite(favorite)
    favorites.toggleFavorite({ ...favorite, id: 'report:demo-report', type: 'report', targetId: 'demo-report', route: '/report/demo-report' })
    expect(favorites.favoritesByType('question')).toHaveLength(1)
    expect(favorites.isFavorite('report', 'demo-report')).toBe(true)
    favorites.removeFavorite('question:ielts-p2-skill')
    expect(favorites.favorites).toHaveLength(1)
    expect(storage.get('aispeak-favorites-v1')).toContain('demo-report')
  })

  it('stores local feedback records and validates required content', () => {
    const feedback = useFeedbackStore()
    expect(() => feedback.submitFeedback({ type: 'suggestion', description: '  ', path: '/profile' })).toThrow()
    const record = feedback.submitFeedback({ type: 'suggestion', description: '  增加一个练习入口  ', path: '/profile' })
    expect(record.description).toBe('增加一个练习入口')
    expect(record.status).toBe('已记录 · 演示')
    expect(feedback.records).toHaveLength(1)
    expect(storage.get('aispeak-feedback-v1')).toContain('/profile')
  })
})
