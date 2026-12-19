import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import type { FeedbackType, UserFeedback } from '../types'
import { normalizeActorEmail } from '../lib/localActor'
import { useAuthStore } from './auth'

const STORAGE_KEY = 'aispeak-feedback-v1'
const types: FeedbackType[] = ['system_error', 'suggestion', 'other']
const DAMAGE_WARNING = '检测到受损的本机反馈记录，已隔离异常条目。'
const SAVE_WARNING = '浏览器暂时无法保存本机反馈，请检查存储空间后重试。'

type FeedbackMap = Record<string, UserFeedback[]>
interface StoredFeedback { version: 2; users: FeedbackMap }
interface ParsedFeedback { users: FeedbackMap; legacy: UserFeedback[] | null; damaged: boolean }

function validFeedback(item: unknown): item is UserFeedback {
  if (!item || typeof item !== 'object') return false
  const feedback = item as Partial<UserFeedback>
  return typeof feedback.id === 'string' && feedback.id.length > 0
    && types.includes(feedback.type as FeedbackType)
    && typeof feedback.description === 'string' && feedback.description.trim().length > 0
    && typeof feedback.path === 'string' && feedback.path.startsWith('/')
    && typeof feedback.createdAt === 'number' && Number.isFinite(feedback.createdAt) && feedback.createdAt > 0
    && feedback.status === '已记录 · 演示'
    && (feedback.contact === undefined || typeof feedback.contact === 'string')
}

function normalizeRecords(value: unknown): { records: UserFeedback[]; damaged: boolean } {
  if (!Array.isArray(value)) return { records: [], damaged: value !== undefined && value !== null }
  let damaged = false
  const records: UserFeedback[] = []
  value.forEach((entry) => {
    if (!validFeedback(entry)) {
      damaged = true
      return
    }
    records.push({ ...entry })
  })
  return { records, damaged }
}

function parseStored(raw: unknown): ParsedFeedback {
  if (raw === null || raw === undefined) return { users: {}, legacy: null, damaged: false }
  if (Array.isArray(raw)) {
    const { records, damaged } = normalizeRecords(raw)
    return { users: {}, legacy: records, damaged }
  }
  if (typeof raw !== 'object') return { users: {}, legacy: null, damaged: true }
  const root = raw as Record<string, unknown>
  if (!root.users || typeof root.users !== 'object' || Array.isArray(root.users)) {
    return { users: {}, legacy: null, damaged: true }
  }
  const users: FeedbackMap = {}
  let damaged = false
  Object.entries(root.users as Record<string, unknown>).forEach(([rawEmail, list]) => {
    const email = normalizeActorEmail(rawEmail)
    if (!email) {
      damaged = true
      return
    }
    const normalized = normalizeRecords(list)
    if (normalized.damaged) damaged = true
    users[email] = [...(users[email] ?? []), ...normalized.records]
  })
  return { users, legacy: null, damaged }
}

export const useFeedbackStore = defineStore('feedback', () => {
  const auth = useAuthStore()
  const email = ref('')
  const users = ref<FeedbackMap>({})
  const storageWarning = ref('')
  let initialized = false

  function load() {
    let raw: unknown = null
    try {
      raw = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    } catch {
      raw = { __damaged: true }
    }
    const parsed = raw && typeof raw === 'object' && '__damaged' in raw
      ? { users: {}, legacy: null, damaged: true }
      : parseStored(raw)
    users.value = parsed.users
    storageWarning.value = parsed.damaged ? DAMAGE_WARNING : ''
    if (!email.value) return
    if (parsed.legacy !== null) {
      users.value = { ...users.value, [email.value]: [...(users.value[email.value] ?? []), ...parsed.legacy] }
      persist()
    }
  }

  function persist() {
    if (!email.value) return false
    try {
      const payload: StoredFeedback = { version: 2, users: users.value }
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

  const currentRecords = computed(() => email.value ? users.value[email.value] ?? [] : [])
  const records = computed(() => [...currentRecords.value].sort((a, b) => b.createdAt - a.createdAt))

  function submitFeedback(input: Pick<UserFeedback, 'type' | 'description' | 'path'> & { contact?: string }) {
    if (!email.value) throw new Error('请先登录后再提交本机反馈')
    const description = input.description.trim()
    if (!description) throw new Error('反馈描述不能为空')
    if (!types.includes(input.type)) throw new Error('反馈类型无效')
    const record: UserFeedback = {
      id: `feedback-${Date.now()}-${crypto.randomUUID()}`,
      type: input.type,
      description,
      contact: input.contact?.trim() || undefined,
      path: input.path,
      createdAt: Date.now(),
      status: '已记录 · 演示',
    }
    const previous = users.value
    users.value = { ...users.value, [email.value]: [...(users.value[email.value] ?? []), record] }
    if (!persist()) {
      users.value = previous
      throw new Error(SAVE_WARNING)
    }
    return record
  }

  return { records, submitFeedback, storageWarning }
})
