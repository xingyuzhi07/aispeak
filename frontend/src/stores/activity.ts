import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

export type ActivitySource = 'device' | 'practice' | 'report'
export interface DayActivity { minutes: number; completed: number }
type ActivityMap = Record<string, DayActivity>

interface ActivityPayload {
  version: 2
  days: ActivityMap
  completedSubmissionIds: string[]
}

interface LoadedActivity {
  days: ActivityMap
  completedSubmissionIds: string[]
  warning: string
}

const STORAGE_KEY = 'aispeak-practice-activity-v2'
const LEGACY_STORAGE_KEY = 'aispeak-practice-activity-v1'
const DAMAGE_WARNING = '检测到损坏的本地活动记录，已安全重置；后续练习会重新统计。'
const SAVE_WARNING = '浏览器暂时无法保存练习活动，本次统计仅在当前页面有效。'

export function practiceLevel(minutes: number) {
  if (minutes <= 0) return 0
  if (minutes < 30) return 1
  if (minutes < 60) return 2
  if (minutes < 120) return 3
  if (minutes < 180) return 4
  return 5
}

export function localDateKey(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function isValidDateKey(key: string) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(key)
  if (!match) return false
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const date = new Date(year, month - 1, day)
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day
}

function parseDays(value: unknown, legacy = false): { days: ActivityMap; damaged: boolean; validRoot: boolean } {
  if (!isRecord(value)) return { days: {}, damaged: true, validRoot: false }
  const days: ActivityMap = {}
  let damaged = false
  for (const [date, item] of Object.entries(value)) {
    if (!isValidDateKey(date) || !isRecord(item)) {
      damaged = true
      continue
    }
    const duration = legacy ? item.seconds : item.minutes
    const completed = item.completed
    const validDuration = legacy
      ? typeof duration === 'number' && Number.isFinite(duration) && duration >= 0
      : typeof duration === 'number' && Number.isInteger(duration) && duration >= 0
    const validCompleted = legacy
      ? typeof completed === 'number' && Number.isFinite(completed) && completed >= 0
      : typeof completed === 'number' && Number.isInteger(completed) && completed >= 0
    if (!validDuration || !validCompleted) {
      damaged = true
      continue
    }
    days[date] = {
      minutes: legacy ? Math.floor((duration as number) / 60) : duration as number,
      completed: legacy ? Math.floor(completed as number) : completed as number,
    }
  }
  return { days, damaged, validRoot: true }
}

function emptyLoad(warning = ''): LoadedActivity {
  return { days: {}, completedSubmissionIds: [], warning }
}

function readV2(raw: string): LoadedActivity {
  try {
    const parsed: unknown = JSON.parse(raw)
    if (!isRecord(parsed)) return emptyLoad(DAMAGE_WARNING)
    const versioned = 'version' in parsed || 'days' in parsed || 'completedSubmissionIds' in parsed
    const rawDays = versioned ? parsed.days : parsed
    if (versioned && parsed.version !== 2) return emptyLoad(DAMAGE_WARNING)
    const parsedDays = parseDays(rawDays)
    if (!parsedDays.validRoot) return emptyLoad(DAMAGE_WARNING)
    const rawIds = versioned ? (parsed.completedSubmissionIds ?? []) : []
    const validIds = Array.isArray(rawIds) && rawIds.every((id) => typeof id === 'string')
    const completedSubmissionIds = Array.isArray(rawIds)
      ? [...new Set(rawIds.filter((id): id is string => typeof id === 'string'))]
      : []
    return {
      days: parsedDays.days,
      completedSubmissionIds,
      warning: parsedDays.damaged || !validIds ? DAMAGE_WARNING : '',
    }
  } catch {
    return emptyLoad(DAMAGE_WARNING)
  }
}

function readLegacy(raw: string): { days: ActivityMap; damaged: boolean; validRoot: boolean } {
  try {
    return parseDays(JSON.parse(raw), true)
  } catch {
    return { days: {}, damaged: true, validRoot: false }
  }
}

function loadActivity(): LoadedActivity {
  let currentRaw: string | null
  try {
    currentRaw = localStorage.getItem(STORAGE_KEY)
  } catch {
    return emptyLoad(DAMAGE_WARNING)
  }
  if (currentRaw !== null) return readV2(currentRaw)

  let legacyRaw: string | null
  try {
    legacyRaw = localStorage.getItem(LEGACY_STORAGE_KEY)
  } catch {
    return emptyLoad(DAMAGE_WARNING)
  }
  if (legacyRaw === null) return emptyLoad()

  const legacy = readLegacy(legacyRaw)
  if (!legacy.validRoot) return emptyLoad(DAMAGE_WARNING)
  const payload: ActivityPayload = { version: 2, days: legacy.days, completedSubmissionIds: [] }
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
    localStorage.removeItem(LEGACY_STORAGE_KEY)
  } catch {
    return { days: legacy.days, completedSubmissionIds: [], warning: SAVE_WARNING }
  }
  return {
    days: legacy.days,
    completedSubmissionIds: [],
    warning: legacy.damaged ? DAMAGE_WARNING : '',
  }
}

export const useActivityStore = defineStore('activity', () => {
  const loaded = loadActivity()
  const days = ref<ActivityMap>(loaded.days)
  const completedSubmissionIds = new Set(loaded.completedSubmissionIds)
  const storageWarning = ref(loaded.warning)
  const activeSource = ref<ActivitySource | null>(null)
  const pageFocused = ref(true)
  const pageVisible = ref(!document.hidden)
  const isTracking = computed(() => Boolean(activeSource.value) && pageFocused.value && pageVisible.value)
  let timer: ReturnType<typeof setInterval> | undefined
  let lastTick: number | null = null
  let listenersReady = false
  // Sub-minute remainders are deliberately memory-only and are never restored after a refresh.
  const pendingSeconds: Record<string, number> = {}

  const todayMinutes = computed(() => days.value[localDateKey()]?.minutes ?? 0)
  const todayCompleted = computed(() => days.value[localDateKey()]?.completed ?? 0)
  const weekMinutes = computed(() => {
    const today = new Date()
    today.setHours(0, 0, 0, 0)
    const monday = new Date(today)
    monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7))
    const firstKey = localDateKey(monday)
    const lastKey = localDateKey(today)
    return Object.entries(days.value).reduce((sum, [key, day]) => (
      key >= firstKey && key <= lastKey ? sum + day.minutes : sum
    ), 0)
  })
  const totalMinutes = computed(() => Object.values(days.value).reduce((sum, day) => sum + day.minutes, 0))
  const practicedDays = computed(() => Object.values(days.value).filter((day) => day.minutes > 0).length)
  const totalCompleted = computed(() => Object.values(days.value).reduce((sum, day) => sum + day.completed, 0))

  function persist() {
    const payload: ActivityPayload = {
      version: 2,
      days: days.value,
      completedSubmissionIds: [...completedSubmissionIds],
    }
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
    } catch {
      storageWarning.value = SAVE_WARNING
    }
  }

  function ensureDay(key = localDateKey()) {
    if (!days.value[key]) days.value[key] = { minutes: 0, completed: 0 }
    return days.value[key]
  }

  function addSeconds(key: string, seconds: number) {
    if (seconds <= 0) return false
    const total = (pendingSeconds[key] ?? 0) + seconds
    const wholeMinutes = Math.floor(total / 60)
    pendingSeconds[key] = total - wholeMinutes * 60
    if (!wholeMinutes) return false
    ensureDay(key).minutes += wholeMinutes
    return true
  }

  function addElapsed(wallStart: number, wallEnd: number) {
    let cursor = wallStart
    let minutesChanged = false
    while (cursor < wallEnd) {
      const date = new Date(cursor)
      const nextMidnight = new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1).getTime()
      const segmentEnd = Math.min(wallEnd, nextMidnight)
      minutesChanged = addSeconds(localDateKey(date), (segmentEnd - cursor) / 1000) || minutesChanged
      cursor = segmentEnd
    }
    return minutesChanged
  }

  function tick() {
    const now = performance.now()
    const previousTick = lastTick
    lastTick = now
    if (!activeSource.value || previousTick === null || !pageFocused.value || !pageVisible.value) return
    const elapsedMs = Math.min(5000, Math.max(0, now - previousTick))
    if (elapsedMs > 0) {
      const wallEnd = Date.now()
      if (addElapsed(wallEnd - elapsedMs, wallEnd)) persist()
    }
  }

  function onVisibilityChange() {
    if (document.hidden) {
      tick()
      pageVisible.value = false
      persist()
    } else {
      pageVisible.value = true
      lastTick = performance.now()
    }
  }

  function onFocus() {
    pageFocused.value = true
    lastTick = performance.now()
  }

  function onBlur() {
    tick()
    pageFocused.value = false
    persist()
  }

  function prepareListeners() {
    if (listenersReady) return
    document.addEventListener('visibilitychange', onVisibilityChange)
    window.addEventListener('focus', onFocus)
    window.addEventListener('blur', onBlur)
    listenersReady = true
  }

  function start(source: ActivitySource) {
    prepareListeners()
    if (activeSource.value === source) return
    if (activeSource.value) stop()
    activeSource.value = source
    lastTick = performance.now()
    timer = setInterval(tick, 1000)
  }

  function stop(source?: ActivitySource) {
    if (source && activeSource.value !== source) return
    tick()
    if (timer) clearInterval(timer)
    timer = undefined
    activeSource.value = null
    lastTick = null
    persist()
  }

  function completePractice(submissionId: string) {
    if (completedSubmissionIds.has(submissionId)) return
    completedSubmissionIds.add(submissionId)
    ensureDay().completed += 1
    persist()
  }

  return {
    days,
    activeSource,
    isTracking,
    pageFocused,
    pageVisible,
    todayMinutes,
    weekMinutes,
    totalMinutes,
    practicedDays,
    totalCompleted,
    todayCompleted,
    storageWarning,
    start,
    stop,
    completePractice,
  }
})
