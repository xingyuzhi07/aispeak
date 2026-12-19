import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'
import { useFeedbackStore } from '../stores/feedback'
import type { FavoriteItem, UserFeedback } from '../types'

const storage = new Map<string, string>()
const setItem = vi.fn((key: string, value: string) => { storage.set(key, value) })
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem,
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

function legacyFavorite(id: string): FavoriteItem {
  return { ...favorite, id: `question:${id}`, targetId: id, title: `Title ${id}` }
}

function legacyFeedback(id: string, description: string): UserFeedback {
  return {
    id,
    type: 'suggestion',
    description,
    path: '/profile',
    createdAt: 1000,
    status: '已记录 · 演示',
  }
}

async function loginAs(auth: ReturnType<typeof useAuthStore>, email: string) {
  auth.login(email)
  await nextTick()
}

describe('local demo stores', () => {
  beforeEach(() => {
    storage.clear()
    setItem.mockClear()
    setItem.mockImplementation((key: string, value: string) => { storage.set(key, value) })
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
    storage.set('aispeak-favorites-v1', '{broken')
    storage.set('aispeak-feedback-v1', '{"unexpected":true}')
    expect(useAuthStore().isLoggedIn).toBe(false)
    expect(useFavoritesStore().favorites).toEqual([])
    expect(useFavoritesStore().storageWarning).toContain('受损')
    expect(useFeedbackStore().records).toEqual([])
    expect(useFeedbackStore().storageWarning).toContain('受损')
  })

  it('deduplicates favorites by type and target, filters and removes them', async () => {
    const auth = useAuthStore()
    await loginAs(auth, 'demo@aispeak.cn')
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
    const stored = JSON.parse(storage.get('aispeak-favorites-v1') ?? '{}')
    expect(stored.version).toBe(2)
    expect(stored.users['demo@aispeak.cn'].map((item: FavoriteItem) => item.id)).toEqual(['report:demo-report'])
  })

  it('isolates favorites by email and hides them after logout', async () => {
    const auth = useAuthStore()
    await loginAs(auth, 'Alice@Example.com')
    const favorites = useFavoritesStore()
    favorites.toggleFavorite(favorite)

    auth.logout()
    await nextTick()
    expect(favorites.favorites).toEqual([])
    expect(favorites.toggleFavorite(favorite)).toBe(false)
    expect(storage.get('aispeak-favorites-v1')).toContain('alice@example.com')

    await loginAs(auth, 'bob@example.com')
    expect(favorites.favorites).toEqual([])
    favorites.toggleFavorite(legacyFavorite('bob-question'))
    expect(favorites.favorites.map((item) => item.targetId)).toEqual(['bob-question'])

    await loginAs(auth, 'alice@example.com')
    expect(favorites.favorites.map((item) => item.targetId)).toEqual(['ielts-p2-skill'])
    const stored = JSON.parse(storage.get('aispeak-favorites-v1') ?? '{}')
    expect(Object.keys(stored.users).sort()).toEqual(['alice@example.com', 'bob@example.com'])
  })

  it('migrates legacy global favorites to the first logged-in email once', async () => {
    storage.set('aispeak-favorites-v1', JSON.stringify([
      legacyFavorite('one'),
      legacyFavorite('one'),
      { id: 'broken' },
      legacyFavorite('two'),
    ]))
    const auth = useAuthStore()
    await loginAs(auth, 'first@example.com')
    const favorites = useFavoritesStore()
    expect(favorites.favorites.map((item) => item.targetId)).toEqual(['one', 'two'])
    expect(favorites.storageWarning).toContain('受损')
    const migrated = JSON.parse(storage.get('aispeak-favorites-v1') ?? '{}')
    expect(migrated.users['first@example.com']).toHaveLength(2)
    expect(Array.isArray(migrated)).toBe(false)

    setActivePinia(createPinia())
    const secondAuth = useAuthStore()
    secondAuth.login('second@example.com')
    const secondFavorites = useFavoritesStore()
    expect(secondFavorites.favorites).toEqual([])
  })

  it('stores local feedback records and validates required content', async () => {
    const auth = useAuthStore()
    await loginAs(auth, 'demo@aispeak.cn')
    const feedback = useFeedbackStore()
    expect(() => feedback.submitFeedback({ type: 'suggestion', description: '  ', path: '/profile' })).toThrow()
    const record = feedback.submitFeedback({ type: 'suggestion', description: '  增加一个练习入口  ', path: '/profile' })
    expect(record.description).toBe('增加一个练习入口')
    expect(record.status).toBe('已记录 · 演示')
    expect(feedback.records).toHaveLength(1)
    const stored = JSON.parse(storage.get('aispeak-feedback-v1') ?? '{}')
    expect(stored.users['demo@aispeak.cn'][0].path).toBe('/profile')
  })

  it('isolates feedback by email and migrates legacy records', async () => {
    storage.set('aispeak-feedback-v1', JSON.stringify([legacyFeedback('old-1', '旧反馈'), { id: 'bad' }]))
    const auth = useAuthStore()
    await loginAs(auth, 'a@example.com')
    const feedback = useFeedbackStore()
    expect(feedback.records.map((item) => item.description)).toEqual(['旧反馈'])
    expect(feedback.storageWarning).toContain('受损')

    await loginAs(auth, 'b@example.com')
    expect(feedback.records).toEqual([])
    feedback.submitFeedback({ type: 'system_error', description: 'B 的问题', path: '/report/x' })
    expect(feedback.records.map((item) => item.description)).toEqual(['B 的问题'])

    await loginAs(auth, 'a@example.com')
    expect(feedback.records.map((item) => item.description)).toEqual(['旧反馈'])

    auth.logout()
    await nextTick()
    expect(feedback.records).toEqual([])
    expect(() => feedback.submitFeedback({ type: 'other', description: '未登录', path: '/profile' })).toThrow()
  })

  it('does not report success when feedback storage writes fail', async () => {
    const auth = useAuthStore()
    await loginAs(auth, 'demo@aispeak.cn')
    const feedback = useFeedbackStore()
    setItem.mockImplementation((key: string, value: string) => {
      if (key === 'aispeak-feedback-v1') throw new DOMException('Quota exceeded', 'QuotaExceededError')
      storage.set(key, value)
    })
    expect(() => feedback.submitFeedback({ type: 'other', description: '写不进去', path: '/profile' })).toThrow()
    expect(feedback.records).toEqual([])
    expect(feedback.storageWarning).toContain('无法保存')
  })
})
