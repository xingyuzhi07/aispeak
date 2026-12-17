import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { localDateKey, practiceLevel, useActivityStore } from '../stores/activity'

const V1_KEY = 'aispeak-practice-activity-v1'
const V2_KEY = 'aispeak-practice-activity-v2'
const storage = new Map<string, string>()
const windowListeners = new Map<string, () => void>()
const documentListeners = new Map<string, () => void>()
let hidden = false

vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage.get(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.delete(key),
})
vi.stubGlobal('window', {
  addEventListener: (event: string, listener: () => void) => windowListeners.set(event, listener),
})
vi.stubGlobal('performance', { now: () => Date.now() })
vi.stubGlobal('document', {
  get hidden() { return hidden },
  addEventListener: (event: string, listener: () => void) => documentListeners.set(event, listener),
})

function v2Payload() {
  return JSON.parse(storage.get(V2_KEY) ?? '{}')
}

describe('practice activity tracking', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.stubGlobal('performance', { now: () => Date.now() })
    vi.setSystemTime(new Date('2026-12-15T12:00:00'))
    storage.clear()
    windowListeners.clear()
    documentListeners.clear()
    hidden = false
    setActivePinia(createPinia())
  })

  afterEach(() => {
    vi.clearAllTimers()
    vi.useRealTimers()
  })

  it('uses all minute-based heatmap boundaries', () => {
    expect([0, 1, 29, 30, 59, 60, 119, 120, 179, 180].map(practiceLevel)).toEqual([
      0, 1, 1, 2, 2, 3, 3, 4, 4, 5,
    ])
  })

  it('does not count time without an active practice feature', async () => {
    const activity = useActivityStore()
    await vi.advanceTimersByTimeAsync(10000)
    expect(activity.todayMinutes).toBe(0)
    expect(storage.size).toBe(0)
  })

  it('counts 60 active seconds as one persisted integer minute', async () => {
    const activity = useActivityStore()
    activity.start('practice')
    await vi.advanceTimersByTimeAsync(60000)
    activity.stop()
    const key = localDateKey(new Date('2026-12-15T12:01:00'))
    expect(activity.todayMinutes).toBe(1)
    expect(v2Payload().days[key]).toEqual({ minutes: 1, completed: 0 })
    expect(storage.get(V2_KEY)).not.toContain('"seconds"')
  })

  it('keeps sub-minute remainders across repeated sessions', async () => {
    const activity = useActivityStore()
    for (let index = 0; index < 3; index += 1) {
      activity.start('practice')
      await vi.advanceTimersByTimeAsync(20000)
      activity.stop()
      expect(activity.todayMinutes).toBe(index === 2 ? 1 : 0)
    }
  })

  it('does not restore an unpersisted sub-minute remainder after refresh', async () => {
    const activity = useActivityStore()
    activity.start('practice')
    await vi.advanceTimersByTimeAsync(30000)
    activity.stop()

    setActivePinia(createPinia())
    const refreshed = useActivityStore()
    refreshed.start('practice')
    await vi.advanceTimersByTimeAsync(30000)
    refreshed.stop()
    expect(refreshed.todayMinutes).toBe(0)
  })

  it('does not stack timers when start is repeated', async () => {
    const activity = useActivityStore()
    activity.start('practice')
    activity.start('practice')
    await vi.advanceTimersByTimeAsync(60000)
    activity.stop()
    expect(activity.todayMinutes).toBe(1)
  })

  it('pauses while the window is blurred or the page is hidden', async () => {
    const activity = useActivityStore()
    activity.start('device')
    await vi.advanceTimersByTimeAsync(20000)
    windowListeners.get('blur')?.()
    expect(activity.isTracking).toBe(false)
    await vi.advanceTimersByTimeAsync(40000)
    windowListeners.get('focus')?.()
    expect(activity.isTracking).toBe(true)
    await vi.advanceTimersByTimeAsync(20000)
    hidden = true
    documentListeners.get('visibilitychange')?.()
    expect(activity.isTracking).toBe(false)
    await vi.advanceTimersByTimeAsync(40000)
    hidden = false
    documentListeners.get('visibilitychange')?.()
    expect(activity.isTracking).toBe(true)
    await vi.advanceTimersByTimeAsync(20000)
    activity.stop()
    expect(activity.todayMinutes).toBe(1)
    expect(activity.isTracking).toBe(false)
  })

  it('allocates elapsed minutes to the correct local days across midnight', async () => {
    vi.setSystemTime(new Date('2026-12-15T23:59:00'))
    const activity = useActivityStore()
    activity.start('practice')
    await vi.advanceTimersByTimeAsync(120000)
    activity.stop()
    const first = localDateKey(new Date('2026-12-15T23:59:00'))
    const next = localDateKey(new Date('2026-12-16T00:01:00'))
    expect(activity.days[first].minutes).toBe(1)
    expect(activity.days[next].minutes).toBe(1)
    expect(activity.todayMinutes).toBe(1)
  })

  it('migrates legacy seconds to v2 minutes once and removes v1', () => {
    storage.set(V1_KEY, JSON.stringify({
      '2026-12-14': { seconds: 119, completed: 2 },
      '2026-12-15': { seconds: 180, completed: 1 },
    }))
    const activity = useActivityStore()
    expect(activity.days['2026-12-14']).toEqual({ minutes: 1, completed: 2 })
    expect(activity.days['2026-12-15']).toEqual({ minutes: 3, completed: 1 })
    expect(storage.has(V1_KEY)).toBe(false)
    expect(v2Payload()).toEqual({
      version: 2,
      days: {
        '2026-12-14': { minutes: 1, completed: 2 },
        '2026-12-15': { minutes: 3, completed: 1 },
      },
      completedSubmissionIds: [],
    })
  })

  it('migrates exact minute boundaries without rounding remainders up', () => {
    storage.set(V1_KEY, JSON.stringify({
      '2026-12-01': { seconds: 0, completed: 0 },
      '2026-12-02': { seconds: 59, completed: 0 },
      '2026-12-03': { seconds: 60, completed: 0 },
      '2026-12-04': { seconds: 119, completed: 0 },
      '2026-12-05': { seconds: 120, completed: 0 },
      '2026-12-06': { seconds: 179, completed: 0 },
      '2026-12-07': { seconds: 180, completed: 0 },
    }))
    const activity = useActivityStore()
    expect(Object.values(activity.days).map((day) => day.minutes)).toEqual([0, 0, 1, 1, 2, 2, 3])
  })

  it('recovers from damaged v2 storage and keeps the warning', () => {
    storage.set(V2_KEY, '{broken')
    const activity = useActivityStore()
    expect(activity.days).toEqual({})
    expect(activity.todayCompleted).toBe(0)
    expect(activity.storageWarning).toContain('损坏')
    activity.completePractice('recovered-submission')
    expect(activity.todayCompleted).toBe(1)
    expect(v2Payload().version).toBe(2)
    expect(activity.storageWarning).toContain('损坏')
  })

  it('deduplicates completion by submission ID, including after refresh', () => {
    const activity = useActivityStore()
    activity.completePractice('submission-a')
    activity.completePractice('submission-a')
    activity.completePractice('submission-b')
    expect(activity.todayCompleted).toBe(2)

    setActivePinia(createPinia())
    const refreshed = useActivityStore()
    refreshed.completePractice('submission-a')
    refreshed.completePractice('submission-b')
    expect(refreshed.todayCompleted).toBe(2)
    refreshed.completePractice('submission-c')
    expect(refreshed.todayCompleted).toBe(3)
    expect(v2Payload().completedSubmissionIds).toEqual(['submission-a', 'submission-b', 'submission-c'])
  })

  it('exposes local-week and cumulative minute and completion metrics', () => {
    storage.set(V2_KEY, JSON.stringify({
      version: 2,
      days: {
        '2026-12-13': { minutes: 20, completed: 1 },
        '2026-12-14': { minutes: 30, completed: 2 },
        '2026-12-15': { minutes: 7, completed: 3 },
      },
      completedSubmissionIds: [],
    }))
    const activity = useActivityStore()
    expect(activity.todayMinutes).toBe(7)
    expect(activity.weekMinutes).toBe(37)
    expect(activity.totalMinutes).toBe(57)
    expect(activity.practicedDays).toBe(3)
    expect(activity.todayCompleted).toBe(3)
    expect(activity.totalCompleted).toBe(6)
  })
})
