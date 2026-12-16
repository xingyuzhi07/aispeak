import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { FeedbackType, UserFeedback } from '../types'

const STORAGE_KEY = 'aispeak-feedback-v1'
const types: FeedbackType[] = ['system_error', 'suggestion', 'other']

function readFeedback(): UserFeedback[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(value)) return []
    return value.filter((item): item is UserFeedback => {
      if (!item || typeof item !== 'object') return false
      const feedback = item as Partial<UserFeedback>
      return typeof feedback.id === 'string' && feedback.id.length > 0
        && types.includes(feedback.type as FeedbackType)
        && typeof feedback.description === 'string' && feedback.description.trim().length > 0
        && typeof feedback.path === 'string' && feedback.path.startsWith('/')
        && typeof feedback.createdAt === 'number' && Number.isFinite(feedback.createdAt) && feedback.createdAt > 0
        && feedback.status === '已记录 · 演示'
        && (feedback.contact === undefined || typeof feedback.contact === 'string')
    })
  } catch {
    return []
  }
}

export const useFeedbackStore = defineStore('feedback', () => {
  const records = ref<UserFeedback[]>(readFeedback())
  const sortedRecords = computed(() => [...records.value].sort((a, b) => b.createdAt - a.createdAt))
  function submitFeedback(input: Pick<UserFeedback, 'type' | 'description' | 'path'> & { contact?: string }) {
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
    records.value.push(record)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(records.value))
    return record
  }
  return { records: sortedRecords, submitFeedback }
})
