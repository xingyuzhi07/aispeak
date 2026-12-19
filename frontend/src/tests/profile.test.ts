import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '../stores/auth'
import { defaultProfileSettings, useProfileStore } from '../stores/profile'

const storage = new Map<string, string>()
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.delete(key),
})

async function loginAs(email: string) {
  const auth = useAuthStore()
  auth.login(email)
  await nextTick()
  return auth
}

describe('local profile settings store', () => {
  beforeEach(() => {
    storage.clear()
    setActivePinia(createPinia())
  })

  it('returns defaults without writing when logged out', () => {
    const profile = useProfileStore()
    expect(profile.settings).toEqual(defaultProfileSettings)
    expect(() => profile.updateSettings(defaultProfileSettings)).toThrow()
    expect(storage.has('aispeak-profile-v1')).toBe(false)
  })

  it('persists settings per email and restores them after refresh', async () => {
    await loginAs('student@example.com')
    const profile = useProfileStore()
    profile.updateSettings({ ...defaultProfileSettings, exam: 'TOEFL 2026', target: '7.5', reminders: false })
    expect(profile.settings.exam).toBe('TOEFL 2026')
    expect(profile.settings.reminders).toBe(false)

    setActivePinia(createPinia())
    await loginAs('student@example.com')
    const restored = useProfileStore()
    expect(restored.settings.exam).toBe('TOEFL 2026')
    expect(restored.settings.target).toBe('7.5')
    expect(restored.settings.reminders).toBe(false)
    expect(restored.settings.language).toBe(defaultProfileSettings.language)
  })

  it('isolates settings between emails and hides them after logout', async () => {
    const auth = await loginAs('a@example.com')
    const profile = useProfileStore()
    profile.updateSettings({ ...defaultProfileSettings, target: '8.0' })

    auth.login('b@example.com')
    await nextTick()
    expect(profile.settings.target).toBe(defaultProfileSettings.target)
    profile.updateSettings({ ...defaultProfileSettings, target: '6.5' })

    auth.login('a@example.com')
    await nextTick()
    expect(profile.settings.target).toBe('8.0')

    auth.logout()
    await nextTick()
    expect(profile.settings).toEqual(defaultProfileSettings)
    const stored = JSON.parse(storage.get('aispeak-profile-v1') ?? '{}')
    expect(Object.keys(stored.users).sort()).toEqual(['a@example.com', 'b@example.com'])
  })

  it('recovers from damaged or invalid storage without breaking', async () => {
    storage.set('aispeak-profile-v1', '{broken')
    await loginAs('student@example.com')
    const profile = useProfileStore()
    expect(profile.settings).toEqual(defaultProfileSettings)
    expect(profile.storageWarning).toContain('损坏')

    setActivePinia(createPinia())
    storage.set('aispeak-profile-v1', JSON.stringify({
      version: 1,
      users: { 'student@example.com': { exam: 'BAD', target: '99', date: '2026-13-40', reminders: 'yes' } },
    }))
    await loginAs('student@example.com')
    const recovered = useProfileStore()
    expect(recovered.settings).toEqual(defaultProfileSettings)
    expect(recovered.storageWarning).toContain('损坏')
  })

  it('does not report success when storage write fails', async () => {
    await loginAs('student@example.com')
    const profile = useProfileStore()
    profile.updateSettings({ ...defaultProfileSettings, target: '7.5' })
    const originalSet = localStorage.setItem
    ;(localStorage as any).setItem = (key: string, value: string) => {
      if (key === 'aispeak-profile-v1') throw new DOMException('Quota exceeded', 'QuotaExceededError')
      originalSet(key, value)
    }
    expect(() => profile.updateSettings({ ...defaultProfileSettings, target: '8.0' })).toThrow()
    expect(profile.settings.target).toBe('7.5')
    expect(profile.storageWarning).toContain('无法保存')
  })
})
