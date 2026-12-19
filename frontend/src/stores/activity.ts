import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { normalizeActorEmail } from '../lib/localActor'
import { useAuthStore } from './auth'

export type ActivitySource = 'device' | 'practice' | 'report'
export interface DayActivity { minutes: number; completed: number }
type ActivityMap = Record<string, DayActivity>

export interface UserActivity {
  days: ActivityMap
  completedSubmissionIds: string[]
}

interface StoredActivity {
  version: 2
  users: Record<string, UserActivity>
}

interface ParsedActivityRoot {
  users: Record<string, UserActivity>
  legacy: UserActivity | null
  damaged: boolean
}

interface LoadedActivity {
  data: UserActivity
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

function emptyUserActivity(): UserActivity {
  return { days: {}, completedSubmissionIds: [] }
}

function emptyLoad(warning = ''): LoadedActivity {
  return { data: emptyUserActivity(), warning }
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

function parseSubmissionIds(value: unknown): { ids: string[]; damaged: boolean } {
  if (value === undefined) return { ids: [], damaged: false }
  if (!Array.isArray(value)) return { ids: [], damaged: true }
  const valid = value.every((id) => typeof id === 'string')
  return {
    ids: [...new Set(value.filter((id): id is string => typeof id === 'string'))],
    damaged: !valid,
  }
}

function parseUserActivity(value: unknown): { data: UserActivity; damaged: boolean; valid: boolean } {
  if (!isRecord(value)) return { data: emptyUserActivity(), damaged: true, valid: false }
  const parsedDays = parseDays(value.days)
  if (!parsedDays.validRoot) return { data: emptyUserActivity(), damaged: true, valid: false }
  const parsedIds = parseSubmissionIds(value.completedSubmissionIds ?? [])
  return {
    data: { days: parsedDays.days, completedSubmissionIds: parsedIds.ids },
    damaged: parsedDays.damaged || parsedIds.damaged,
    valid: true,
  }
}

/**
 * Accepts both the per-email v2 shape `{version:2, users:{email:{days,completedSubmissionIds}}}`
 * and the legacy global shapes written before per-email isolation:
 * `{version:2, days, completedSubmissionIds}` or a bare `{dateKey: DayActivity}` map.
 */
function parseV2Root(raw: unknown): ParsedActivityRoot {
  if (!isRecord(raw)) return { users: {}, legacy: null, damaged: true }
  if ('users' in raw) {
    if (!isRecord(raw.users)) return { users: {}, legacy: null, damaged: true }
    const users: Record<string, UserActivity> = {}
    let damaged = false
    Object.entries(raw.users).forEach(([rawEmail, entry]) => {
      const email = normalizeActorEmail(rawEmail)
      const parsed = parseUserActivity(entry)
      if (!email || !parsed.valid) {
        damaged = true
        return
      }
      if (parsed.damaged) damaged = true
      users[email] = parsed.data
    })
    return { users, legacy: null, damaged }
  }
  const versioned = 'version' in raw || 'days' in raw || 'completedSubmissionIds' in raw
  if (versioned && raw.version !== 2) return { users: {}, legacy: null, damaged: true }
  const rawDays = versioned ? raw.days : raw
  const parsedDays = parseDays(rawDays)
  if (!parsedDays.validRoot) return { users: {}, legacy: null, damaged: true }
  const parsedIds = parseSubmissionIds(versioned ? raw.completedSubmissionIds ?? [] : [])
  return {
    users: {},
    legacy: { days: parsedDays.days, completedSubmissionIds: parsedIds.ids },
    damaged: parsedDays.damaged || parsedIds.damaged,
  }
}

function readLegacyV1(raw: string): { data: UserActivity; damaged: boolean; validRoot: boolean } {
  try {
    const parsed = parseDays(JSON.parse(raw), true)
    return {
      data: { days: parsed.days, completedSubmissionIds: [] },
      damaged: parsed.damaged,
      validRoot: parsed.validRoot,
    }
  } catch {
    return { data: emptyUserActivity(), damaged: true, validRoot: false }
  }
}

function writeRoot(users: Record<string, UserActivity>) {
  const payload: StoredActivity = { version: 2, users }
  localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
}

function loadForEmail(email: string): LoadedActivity {
  let currentRaw: string | null
  try {
    currentRaw = localStorage.getItem(STORAGE_KEY)
  } catch {
    return emptyLoad(DAMAGE_WARNING)
  }
  if (currentRaw !== null) {
    let parsed: ParsedActivityRoot
    try {
      parsed = parseV2Root(JSON.parse(currentRaw))
    } catch {
      return emptyLoad(DAMAGE_WARNING)
    }
    const baseWarning = parsed.damaged ? DAMAGE_WARNING : ''
    if (parsed.legacy) {
      if (!email) return emptyLoad('')
      const data = parsed.legacy
      try {
        writeRoot({ [email]: data })
      } catch {
        return { data, warning: SAVE_WARNING }
      }
      return { data, warning: baseWarning }
    }
    if (!email) return emptyLoad('')
    const data = parsed.users[email] ?? emptyUserActivity()
    return { data, warning: baseWarning }
  }

  let legacyRaw: string | null
  try {
    legacyRaw = localStorage.getItem(LEGACY_STORAGE_KEY)
  } catch {
    return emptyLoad(DAMAGE_WARNING)
  }
  if (legacyRaw === null || !email) return emptyLoad()
  const legacy = readLegacyV1(legacyRaw)
  if (!legacy.validRoot) return emptyLoad(DAMAGE_WARNING)
  try {
    writeRoot({ [email]: legacy.data })
    localStorage.removeItem(LEGACY_STORAGE_KEY)
  } catch {
    return { data: legacy.data, warning: SAVE_WARNING }
  }
  return { data: legacy.data, warning: legacy.damaged ? DAMAGE_WARNING : '' }
}

export const useActivityStore = defineStore('activity', () => {
  const auth = useAuthStore()
  const userData = ref<UserActivity>(emptyUserActivity())
  const currentEmail = ref('')
  const storageWarning = ref('')
  const activeSource = ref<ActivitySource | null>(null)
  const pageFocused = ref(true)
  const pageVisible = ref(!document.hidden)
  const isTracking = computed(() => Boolean(activeSource.value) && pageFocused.value && pageVisible.value)
  const completedSubmissionIds = new Set<string>()
  let timer: ReturnType<typeof setInterval> | undefined
  let lastTick: number | null = null
  let listenersReady = false
  let initialized = false
  // Sub-minute remainders are deliberately memory-only and are never restored after a refresh.
  const pendingSeconds: Record<string, number> = {}

  const days = computed(() => userData.value.days)

  function persist() {
    const email = currentEmail.value
    if (!email) return false
    try {
      let users: Record<string, UserActivity> = {}
      try {
        const raw = localStorage.getItem(STORAGE_KEY)
        if (raw) {
          const parsed = parseV2Root(JSON.parse(raw))
          if (parsed.users) users = parsed.users
        }
      } catch {
        // A damaged root will be replaced with the current user's clean data.
      }
      users = {
        ...users,
        [email]: {
          days: userData.value.days,
          completedSubmissionIds: [...completedSubmissionIds],
        },
      }
      writeRoot(users)
      if (storageWarning.value === SAVE_WARNING) storageWarning.value = ''
      return true
    } catch {
      storageWarning.value = SAVE_WARNING
      return false
    }
  }

  function applyEmail(rawEmail: string | null | undefined) {
    const next = normalizeActorEmail(rawEmail)
    if (initialized && next === currentEmail.value) return
    if (activeSource.value) tick()
    if (timer) clearInterval(timer)
    timer = undefined
    activeSource.value = null
    lastTick = null
    Object.keys(pendingSeconds).forEach((key) => { delete pendingSeconds[key] })
    initialized = true
    currentEmail.value = next
    const loaded = loadForEmail(next)
    userData.value = loaded.data
    completedSubmissionIds.clear()
    loaded.data.completedSubmissionIds.forEach((id) => completedSubmissionIds.add(id))
    storageWarning.value = loaded.warning
  }

  watch(() => auth.user?.email, applyEmail, { immediate: true })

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

  function ensureDay(key = localDateKey()) {
    if (!userData.value.days[key]) userData.value.days[key] = { minutes: 0, completed: 0 }
    return userData.value.days[key]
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
    if (!currentEmail.value) return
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
