import { beforeEach, describe, expect, it, vi } from 'vitest'

const storage = new Map<string, string>()
let failWrites = false
const localStorageStub = {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem: (key: string, value: string) => {
    if (failWrites) throw new Error('quota exceeded')
    storage.set(key, value)
  },
  removeItem: (key: string) => storage.delete(key),
}
vi.stubGlobal('localStorage', localStorageStub)

const getUserMedia = vi.fn()
const permissionsQuery = vi.fn(async () => ({ state: 'granted' as PermissionState }))
const navigatorStub: Record<string, unknown> = {
  onLine: true,
  mediaDevices: { getUserMedia },
  permissions: { query: permissionsQuery },
}
vi.stubGlobal('navigator', navigatorStub)
vi.stubGlobal('window', { isSecureContext: true })
const mediaRecorderStub = {
  isTypeSupported: ((type: string) => type === 'audio/webm;codecs=opus') as (type: string) => boolean,
}
vi.stubGlobal('MediaRecorder', mediaRecorderStub)

import {
  DEVICE_READINESS_KEY,
  clearDeviceReadiness,
  detectRecordingMimeType,
  getDeviceReadiness,
  isDeviceReady,
  saveDeviceReadiness,
} from '../lib/deviceReadiness'

describe('device readiness memory', () => {
  beforeEach(() => {
    storage.clear()
    failWrites = false
    navigatorStub.onLine = true
    permissionsQuery.mockResolvedValue({ state: 'granted' })
    mediaRecorderStub.isTypeSupported = (type: string) => type === 'audio/webm;codecs=opus'
  })

  it('stores a passed check per normalized account', () => {
    expect(saveDeviceReadiness(' Learner@Example.com ', { peakDb: -23, mimeType: 'audio/webm;codecs=opus' })).toBe(true)
    expect(getDeviceReadiness('learner@example.com')).toMatchObject({ peakDb: -23, mimeType: 'audio/webm;codecs=opus' })
    expect(getDeviceReadiness('other@example.com')).toBeNull()
    expect(getDeviceReadiness('')).toBeNull()
  })

  it('keeps separate records for different accounts', () => {
    saveDeviceReadiness('a@example.com', { peakDb: -20, mimeType: 'audio/webm;codecs=opus' })
    saveDeviceReadiness('b@example.com', { peakDb: -30, mimeType: 'audio/webm;codecs=opus' })
    expect(getDeviceReadiness('a@example.com')?.peakDb).toBe(-20)
    expect(getDeviceReadiness('b@example.com')?.peakDb).toBe(-30)
    expect(clearDeviceReadiness('a@example.com')).toBe(true)
    expect(getDeviceReadiness('a@example.com')).toBeNull()
    expect(getDeviceReadiness('b@example.com')?.peakDb).toBe(-30)
  })

  it('ignores damaged storage without throwing', () => {
    storage.set(DEVICE_READINESS_KEY, '{not-json')
    expect(getDeviceReadiness('learner@example.com')).toBeNull()
    storage.set(DEVICE_READINESS_KEY, JSON.stringify({ version: 1, users: { 'learner@example.com': { passedAt: 'bad' } } }))
    expect(getDeviceReadiness('learner@example.com')).toBeNull()
    expect(saveDeviceReadiness('learner@example.com', { peakDb: -25, mimeType: 'audio/webm;codecs=opus' })).toBe(true)
    expect(getDeviceReadiness('learner@example.com')?.peakDb).toBe(-25)
  })

  it('remains usable in the current tab when storage writes fail', () => {
    failWrites = true
    expect(saveDeviceReadiness('offline@example.com', { peakDb: -28, mimeType: 'audio/webm;codecs=opus' })).toBe(false)
    expect(getDeviceReadiness('offline@example.com')?.peakDb).toBe(-28)
    // Restore writable storage so later tests start from a clean persisted state.
    failWrites = false
    expect(saveDeviceReadiness('offline@example.com', { peakDb: -28, mimeType: 'audio/webm;codecs=opus' })).toBe(true)
    clearDeviceReadiness('offline@example.com')
  })

  it('reports browser capability and recording format support', () => {
    expect(detectRecordingMimeType()).toBe('audio/webm;codecs=opus')
    mediaRecorderStub.isTypeSupported = () => false
    expect(detectRecordingMimeType()).toBeNull()
  })

  it('treats a stored pass as ready while permission is granted, prompt, or unknown', async () => {
    saveDeviceReadiness('learner@example.com', { peakDb: -23, mimeType: 'audio/webm;codecs=opus' })
    for (const state of ['granted', 'prompt', 'denied'] as const) {
      permissionsQuery.mockResolvedValue({ state })
      expect(await isDeviceReady('learner@example.com')).toBe(state !== 'denied')
    }
    permissionsQuery.mockRejectedValue(new Error('unsupported'))
    expect(await isDeviceReady('learner@example.com')).toBe(true)
  })

  it('invalidates readiness when capability, format, network, or account changes', async () => {
    saveDeviceReadiness('learner@example.com', { peakDb: -23, mimeType: 'audio/webm;codecs=opus' })
    expect(await isDeviceReady('another@example.com')).toBe(false)
    navigatorStub.onLine = false
    expect(await isDeviceReady('learner@example.com')).toBe(false)
    navigatorStub.onLine = true
    mediaRecorderStub.isTypeSupported = () => false
    expect(await isDeviceReady('learner@example.com')).toBe(false)
    mediaRecorderStub.isTypeSupported = (type: string) => type === 'audio/webm;codecs=opus'
    const original = window.isSecureContext
    ;(window as { isSecureContext: boolean }).isSecureContext = false
    expect(await isDeviceReady('learner@example.com')).toBe(false)
    ;(window as { isSecureContext: boolean }).isSecureContext = original
    expect(await isDeviceReady('learner@example.com')).toBe(true)
  })
})
