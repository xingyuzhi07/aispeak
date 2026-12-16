import { ref } from 'vue'
import { defineStore } from 'pinia'
import { questions } from '../data/mock'
import type { PracticeMode, Question } from '../types'

export const usePracticeStore = defineStore('practice', () => {
  const selectedQuestion = ref<Question>(questions[0])
  const mode = ref<PracticeMode>('strict')
  const focus = ref('流利度与连贯性')
  const isRetry = ref(false)
  const deviceReady = ref(false)

  function selectQuestion(question: Question, selectedMode?: PracticeMode) {
    selectedQuestion.value = question
    mode.value = selectedMode ?? question.modes[0]
    isRetry.value = false
  }

  function startRetry(dimension: string) {
    selectedQuestion.value = questions[0]
    mode.value = 'strict'
    focus.value = dimension
    isRetry.value = true
  }

  return { selectedQuestion, mode, focus, isRetry, deviceReady, selectQuestion, startRetry }
})
