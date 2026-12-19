import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { normalizeActorEmail } from '../lib/localActor'
import { useAuthStore } from './auth'

export interface ProfileSettings {
  exam: string
  target: string
  date: string
  language: string
  playback: string
  retention: string
  reminders: boolean
  reducedMotion: boolean
}

export const defaultProfileSettings: ProfileSettings = {
  exam: 'IELTS',
  target: '7.0',
  date: '2027-01-30',
  language: '中文反馈 + 英文示例',
  playback: '自动播放考官问题',
  retention: '30 天',
  reminders: true,
  reducedMotion: true,
}

const STORAGE_KEY = 'aispeak-profile-v1'
const exams = ['IELTS', 'TOEFL 2026']
const targets = ['6.5', '7.0', '7.5', '8.0']
const languages = ['中文反馈 + 英文示例', '全英文反馈', '全中文反馈']
const playbacks = ['自动播放考官问题', '手动播放考官问题']
const retentions = ['30 天', '7 天', '练习完成后立即删除']
const DAMAGE_WARNING = '检测到损坏的本机设置，已恢复默认值。'
const SAVE_WARNING = '浏览器暂时无法保存设置，请检查存储空间后重试。'

interface StoredProfile { version: 1; users: Record<string, ProfileSettings> }

function validDate(value: unknown) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const [year, month, day] = value.split('-').map(Number)
  const date = new Date(year, month - 1, day)
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day
}

function parseSettings(value: unknown, lenient = false): { settings: ProfileSettings; damaged: boolean } {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return { settings: { ...defaultProfileSettings }, damaged: true }
  const raw = value as Partial<ProfileSettings>
  const settings: ProfileSettings = {
    exam: exams.includes(String(raw.exam)) ? String(raw.exam) : defaultProfileSettings.exam,
    target: targets.includes(String(raw.target)) ? String(raw.target) : defaultProfileSettings.target,
    date: validDate(raw.date) ? String(raw.date) : defaultProfileSettings.date,
    language: languages.includes(String(raw.language)) ? String(raw.language) : defaultProfileSettings.language,
    playback: playbacks.includes(String(raw.playback)) ? String(raw.playback) : defaultProfileSettings.playback,
    retention: retentions.includes(String(raw.retention)) ? String(raw.retention) : defaultProfileSettings.retention,
    reminders: typeof raw.reminders === 'boolean' ? raw.reminders : defaultProfileSettings.reminders,
    reducedMotion: typeof raw.reducedMotion === 'boolean' ? raw.reducedMotion : defaultProfileSettings.reducedMotion,
  }
  const damaged = !lenient && (
    (raw.exam !== undefined && raw.exam !== settings.exam)
    || (raw.target !== undefined && raw.target !== settings.target)
    || (raw.date !== undefined && raw.date !== settings.date)
    || (raw.language !== undefined && raw.language !== settings.language)
    || (raw.playback !== undefined && raw.playback !== settings.playback)
    || (raw.retention !== undefined && raw.retention !== settings.retention)
    || (raw.reminders !== undefined && raw.reminders !== settings.reminders)
    || (raw.reducedMotion !== undefined && raw.reducedMotion !== settings.reducedMotion)
    || Object.keys(raw).some((key) => !(key in settings))
  )
  return { settings, damaged }
}

export const useProfileStore = defineStore('profile', () => {
  const auth = useAuthStore()
  const email = ref('')
  const users = ref<Record<string, ProfileSettings>>({})
  const storageWarning = ref('')
  let initialized = false

  function load() {
    let raw: unknown = null
    try {
      raw = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    } catch {
      raw = { __damaged: true }
    }
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
      users.value = {}
      storageWarning.value = raw === null ? '' : DAMAGE_WARNING
      return
    }
    const root = raw as Record<string, unknown>
    if ('__damaged' in root || !root.users || typeof root.users !== 'object' || Array.isArray(root.users)) {
      users.value = {}
      storageWarning.value = DAMAGE_WARNING
      return
    }
    const next: Record<string, ProfileSettings> = {}
    let damaged = false
    Object.entries(root.users as Record<string, unknown>).forEach(([rawEmail, entry]) => {
      const key = normalizeActorEmail(rawEmail)
      if (!key) {
        damaged = true
        return
      }
      const parsed = parseSettings(entry)
      if (parsed.damaged) damaged = true
      next[key] = parsed.settings
    })
    users.value = next
    storageWarning.value = damaged ? DAMAGE_WARNING : ''
  }

  function persist() {
    const current = email.value
    if (!current) return false
    try {
      const payload: StoredProfile = {
        version: 1,
        users: { ...users.value, [current]: users.value[current] ?? { ...defaultProfileSettings } },
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
      if (storageWarning.value === SAVE_WARNING) storageWarning.value = ''
      return true
    } catch {
      storageWarning.value = SAVE_WARNING
      return false
    }
  }

  watch(() => auth.user?.email, (value) => {
    const next = normalizeActorEmail(value)
    if (initialized && next === email.value) return
    initialized = true
    email.value = next
    load()
  }, { immediate: true })

  const settings = computed<ProfileSettings>(() => (email.value ? users.value[email.value] : undefined) ?? { ...defaultProfileSettings })

  function updateSettings(input: ProfileSettings) {
    if (!email.value) throw new Error('请先登录后再保存设置')
    const parsed = parseSettings(input, true)
    const previous = users.value
    users.value = { ...users.value, [email.value]: parsed.settings }
    if (!persist()) {
      users.value = previous
      throw new Error(SAVE_WARNING)
    }
    return parsed.settings
  }
  function resetSettings() {
    return updateSettings({ ...defaultProfileSettings })
  }

  return { settings, storageWarning, updateSettings, resetSettings }
})
