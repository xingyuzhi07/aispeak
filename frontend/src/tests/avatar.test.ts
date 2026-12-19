import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { avatarPresets, defaultAvatarPreset, fallbackAvatar } from '../data/avatars'
import { isValidAvatar, useAuthStore } from '../stores/auth'

const storage = new Map<string, string>()
const setItem = vi.fn((key: string, value: string) => { storage.set(key, value) })
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem,
  removeItem: (key: string) => storage.delete(key),
})

const customDataUrl = `data:image/webp;base64,${'A'.repeat(48)}`
const email = 'avatar@example.com'

function persistLogin() {
  storage.set('aispeak-auth-v1', JSON.stringify({
    isLoggedIn: true,
    user: { nickname: '林同学', email },
  }))
}

describe('avatar presets and validation', () => {
  it('provides ten unique, self-contained original SVG presets', () => {
    expect(avatarPresets).toHaveLength(10)
    expect(new Set(avatarPresets.map((preset) => preset.id)).size).toBe(10)
    avatarPresets.forEach((preset) => {
      expect(preset.id).not.toBe('')
      expect(preset.name).not.toBe('')
      expect(preset.bg).toMatch(/^#[0-9a-f]{6}$/i)
      expect(preset.svg).toContain('viewBox="0 0 120 120"')
      expect(preset.svg).not.toContain('<image')
      expect(preset.svg).not.toContain('href=')
    })
  })

  it('accepts valid values and rejects invalid IDs, URLs and oversized data', () => {
    expect(isValidAvatar({ kind: 'preset', presetId: defaultAvatarPreset.id })).toBe(true)
    expect(isValidAvatar({ kind: 'custom', dataUrl: customDataUrl })).toBe(true)
    expect(isValidAvatar({ kind: 'preset', presetId: 'not-a-preset' })).toBe(false)
    expect(isValidAvatar({ kind: 'custom', dataUrl: 'https://example.com/avatar.png' })).toBe(false)
    expect(isValidAvatar({ kind: 'custom', dataUrl: `data:text/html;base64,${'A'.repeat(48)}` })).toBe(false)
    expect(isValidAvatar({ kind: 'custom', dataUrl: `data:image/webp;base64,${'A'.repeat(1_500_001)}` })).toBe(false)
    expect(isValidAvatar(null)).toBe(false)
  })

  it('falls back deterministically by email and nickname', () => {
    expect(fallbackAvatar(email, '林同学')).toEqual(fallbackAvatar(email, '林同学'))
    expect(isValidAvatar(fallbackAvatar(email, '林同学'))).toBe(true)
  })
})

describe('avatar persistence', () => {
  beforeEach(() => {
    storage.clear()
    setItem.mockClear()
    setItem.mockImplementation((key: string, value: string) => { storage.set(key, value) })
    setActivePinia(createPinia())
  })

  it('persists preset, custom and reset avatars across new Pinia instances', () => {
    const auth = useAuthStore()
    auth.login(email)
    const initial = auth.avatar
    auth.setAvatar({ kind: 'preset', presetId: 'panda' })
    expect(storage.get('aispeak-avatar-v1')).toContain('"panda"')

    setActivePinia(createPinia())
    const restored = useAuthStore()
    expect(restored.user).toEqual({ nickname: '林同学', email })
    expect(restored.avatar).toEqual({ kind: 'preset', presetId: 'panda' })
    restored.setAvatar({ kind: 'custom', dataUrl: customDataUrl })
    expect(restored.avatar).toEqual({ kind: 'custom', dataUrl: customDataUrl })
    restored.removeCustomAvatar()
    expect(restored.avatar).toEqual(initial)

    restored.setAvatar({ kind: 'preset', presetId: 'rabbit' })
    restored.resetAvatar()
    setActivePinia(createPinia())
    expect(useAuthStore().avatar).toEqual(initial)
  })

  it('keeps saved avatars after logout and restores them for the same email', () => {
    const auth = useAuthStore()
    auth.login(email)
    auth.setAvatar({ kind: 'preset', presetId: 'fox' })
    auth.logout()
    expect(auth.avatar).toBeNull()
    expect(storage.has('aispeak-auth-v1')).toBe(false)
    expect(storage.has('aispeak-avatar-v1')).toBe(true)
    auth.login(email)
    expect(auth.avatar).toEqual({ kind: 'preset', presetId: 'fox' })
  })

  it('isolates avatars by normalized email address', () => {
    const auth = useAuthStore()
    auth.login('Alice@Example.com')
    auth.setAvatar({ kind: 'preset', presetId: 'panda' })
    auth.logout()
    auth.login('bob@example.com')
    expect(auth.avatar).not.toEqual({ kind: 'preset', presetId: 'panda' })
    auth.setAvatar({ kind: 'preset', presetId: 'fox' })
    auth.logout()
    auth.login('alice@example.com')
    expect(auth.avatar).toEqual({ kind: 'preset', presetId: 'panda' })
    const stored = JSON.parse(storage.get('aispeak-avatar-v1') ?? '{}')
    expect(Object.keys(stored).sort()).toEqual(['alice@example.com', 'bob@example.com'])
  })

  it('recovers silently from damaged or invalid avatar storage', () => {
    persistLogin()
    storage.set('aispeak-avatar-v1', '{broken')
    expect(() => useAuthStore()).not.toThrow()
    expect(isValidAvatar(useAuthStore().avatar)).toBe(true)

    setActivePinia(createPinia())
    storage.set('aispeak-avatar-v1', JSON.stringify({ [email]: { kind: 'preset', presetId: 'missing' } }))
    const restored = useAuthStore()
    expect(restored.avatar).toEqual(fallbackAvatar(email, '林同学'))
  })

  it('keeps the previous avatar when localStorage writes fail', () => {
    const auth = useAuthStore()
    auth.login(email)
    auth.setAvatar({ kind: 'preset', presetId: 'bear' })
    setItem.mockImplementation((key: string, value: string) => {
      if (key === 'aispeak-avatar-v1') throw new DOMException('Quota exceeded', 'QuotaExceededError')
      storage.set(key, value)
    })
    expect(() => auth.setAvatar({ kind: 'preset', presetId: 'frog' })).toThrow()
    expect(auth.avatar).toEqual({ kind: 'preset', presetId: 'bear' })
  })
})
