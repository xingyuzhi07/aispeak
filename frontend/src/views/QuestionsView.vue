<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, BookOpen, Check, ChevronDown, Clock3, RefreshCw, Search, ShieldCheck, SlidersHorizontal, Sparkles, Star } from '@lucide/vue'
import QuestionCard from '../components/QuestionCard.vue'
import BaseModal from '../components/BaseModal.vue'
import StateNotice from '../components/StateNotice.vue'
import { questions as mockQuestions } from '../data/mock'
import { fetchAllQuestions } from '../api/questions'
import { usePracticeStore } from '../stores/practice'
import { useFavoritesStore } from '../stores/favorites'
import { useAuthStore } from '../stores/auth'
import { isDeviceReady } from '../lib/deviceReadiness'
import type { PracticeMode, Question } from '../types'

const route = useRoute()
const router = useRouter()
const practice = usePracticeStore()
const favorites = useFavoritesStore()
const auth = useAuthStore()
const onlyFavorites = ref(false)
const exam = ref<'全部' | 'IELTS' | 'TOEFL'>(route.query.exam === 'IELTS' || route.query.exam === 'TOEFL' ? route.query.exam : '全部')
const task = ref('全部题型')
const topic = ref('全部话题')
const difficulty = ref('全部难度')
const search = ref('')
const selected = ref<Question | null>(null)
const selectedMode = ref<PracticeMode>('strict')
const startingPractice = ref(false)
const questions = ref<Question[]>([])
const loading = ref(true)
const loadError = ref('')
const source = ref<'server' | 'demo'>('server')
const searchInput = ref<HTMLInputElement | null>(null)
const exams = ['全部', 'IELTS', 'TOEFL'] as const
const topics = computed(() => ['全部话题', ...new Set(questions.value.map((item) => item.topic))])
const modeNames = { strict: '严格模式', guided: '引导模式', free_chat: '自由对话' }
const modeDescriptions = { strict: '正式计时，无提示，不可暂停或重录', guided: '作答后可获得追问与提示，提交前可重录', free_chat: '低压力自由表达，只提供学习建议' }
const isMacPlatform = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/i.test(navigator.platform ?? '')
const shortcutLabel = isMacPlatform ? '⌘ K' : 'Ctrl K'

const tasks = computed(() => ['全部题型', ...new Set(questions.value.filter((item) => exam.value === '全部' || item.exam === exam.value).map((item) => item.task))])
const filtered = computed(() => questions.value.filter((item) => {
  const keyword = search.value.trim().toLowerCase()
  return (!onlyFavorites.value || favorites.isFavorite('question', item.id))
    && (exam.value === '全部' || item.exam === exam.value)
    && (task.value === '全部题型' || item.task === task.value)
    && (topic.value === '全部话题' || item.topic === topic.value)
    && (difficulty.value === '全部难度' || item.difficulty === difficulty.value)
    && (!keyword || `${item.title} ${item.titleZh} ${item.topic} ${item.task}`.toLowerCase().includes(keyword))
}))
watch(topics, (options) => {
  if (!options.includes(topic.value)) topic.value = '全部话题'
})
watch(tasks, (options) => {
  if (!options.includes(task.value)) task.value = '全部题型'
})

function openFromQuery() {
  const value = route.query.question
  if (typeof value !== 'string') return
  const question = questions.value.find((item) => item.id === value)
  if (question) openQuestion(question)
}
async function loadQuestions() {
  loading.value = true
  try {
    questions.value = await fetchAllQuestions()
    source.value = 'server'
    loadError.value = ''
  } catch {
    questions.value = mockQuestions
    source.value = 'demo'
    loadError.value = '题库服务未连接，当前显示本地演示题目；这些结果不代表已从服务端读取。'
  } finally {
    loading.value = false
  }
  openFromQuery()
}
function onMountedAdd() {
  window.addEventListener('keydown', onGlobalKeydown)
}
function onGlobalKeydown(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    selected.value = null
    void nextTick(() => {
      searchInput.value?.focus()
      searchInput.value?.select()
    })
  }
}
onMounted(() => {
  onMountedAdd()
  void loadQuestions()
})
onUnmounted(() => window.removeEventListener('keydown', onGlobalKeydown))
function setExam(value: '全部' | 'IELTS' | 'TOEFL') {
  exam.value = value
  task.value = '全部题型'
  topic.value = '全部话题'
  difficulty.value = '全部难度'
  closeQuestion(false)
  router.replace({ query: { ...route.query, exam: value === '全部' ? undefined : value, question: undefined } })
}
watch(() => route.query.exam, (value) => {
  exam.value = value === 'IELTS' || value === 'TOEFL' ? value : '全部'
  task.value = '全部题型'
  topic.value = '全部话题'
  difficulty.value = '全部难度'
  openFromQuery()
})
watch(() => route.query.question, () => openFromQuery())
function favoritePayload(question: Question) {
  return { id: `question:${question.id}`, type: 'question' as const, targetId: question.id, title: question.title, subtitle: `${question.exam} · ${question.task} · ${question.topic}`, exam: question.exam, route: `/questions?exam=${question.exam}&question=${question.id}`, createdAt: Date.now() }
}
function toggleSelectedFavorite() {
  if (selected.value) favorites.toggleFavorite(favoritePayload(selected.value))
}
function openQuestion(question: Question) {
  selected.value = question
  selectedMode.value = question.modes[0] ?? 'strict'
}
function closeQuestion(clearQuery = true) {
  selected.value = null
  if (clearQuery && route.query.question) {
    const query = { ...route.query }
    delete query.question
    void router.replace({ path: route.path, query })
  }
}
async function start() {
  if (!selected.value || startingPractice.value) return
  const question = selected.value
  const mode = selectedMode.value
  startingPractice.value = true
  practice.selectQuestion(question, mode)
  try {
    const ready = await isDeviceReady(auth.user?.email)
    if (selected.value !== question) return
    practice.deviceReady = ready
    selected.value = null
    await router.push(ready ? '/practice/new' : '/device-check')
  } finally {
    startingPractice.value = false
  }
}
function resetFilters() {
  onlyFavorites.value = false
  exam.value = '全部'
  task.value = '全部题型'
  topic.value = '全部话题'
  difficulty.value = '全部难度'
  search.value = ''
  void router.replace({ query: {} })
}
</script>

<template>
  <div class="questions-page page-enter">
    <section class="page-heading-row">
      <div><p class="eyebrow">PRACTICE LIBRARY</p><h1>找到适合你的那一次开口</h1><p class="page-subtitle">现行 IELTS 与 2026 新 TOEFL 题型，每一次练习都有明确目标。</p></div>
      <div class="library-stat"><strong>{{ questions.length }}</strong><span>{{ source === 'server' ? '套当前内容' : '套本地演示题目' }}<br />{{ source === 'server' ? '已授权题目' : '不代表服务端题库' }}</span></div>
    </section>

    <section class="filter-panel" aria-label="题库筛选">
      <div class="filter-panel__top">
        <div class="exam-tabs" role="group" aria-label="选择考试"><button v-for="item in exams" :key="item" type="button" :aria-pressed="exam === item" :class="{ 'is-active': exam === item }" @click="setExam(item)">{{ item === '全部' ? '全部题目' : item }}<span v-if="item !== '全部'">{{ item === 'TOEFL' ? '2026' : 'Speaking' }}</span></button></div>
        <label class="search-box"><Search :size="17" /><input ref="searchInput" v-model="search" type="search" placeholder="搜索话题或题目" aria-label="搜索题目" /><kbd aria-hidden="true">{{ shortcutLabel }}</kbd></label>
      </div>
      <div class="filter-panel__bottom">
        <div class="filter-label"><SlidersHorizontal :size="15" /> 筛选</div>
        <label class="select-wrap"><span class="sr-only">题型</span><select v-model="task"><option v-for="item in tasks" :key="item">{{ item }}</option></select><ChevronDown :size="14" /></label>
        <label class="select-wrap"><span class="sr-only">话题</span><select v-model="topic"><option v-for="item in topics" :key="item">{{ item }}</option></select><ChevronDown :size="14" /></label>
        <label class="select-wrap"><span class="sr-only">难度</span><select v-model="difficulty"><option>全部难度</option><option>基础</option><option>进阶</option><option>挑战</option></select><ChevronDown :size="14" /></label>
        <button type="button" class="favorites-filter" :class="{ 'is-active': onlyFavorites }" :aria-pressed="onlyFavorites" @click="onlyFavorites = !onlyFavorites"><Star :size="13" :fill="onlyFavorites ? 'currentColor' : 'none'" /> 我的收藏 <span>{{ favorites.favoritesByType('question').length }}</span></button>
        <span class="result-count" aria-live="polite">{{ filtered.length }} 套可练习</span>
      </div>
    </section>

    <StateNotice v-if="loadError" class="service-note" tone="warning" inline role="status" :title="source === 'demo' ? '当前显示本地演示题库' : undefined" :message="loadError">
      <template #actions><button type="button" class="button button--secondary button--small" :disabled="loading" @click="loadQuestions"><RefreshCw :size="14" :class="{ spin: loading }" /> 重试读取真实题库</button></template>
    </StateNotice>
    <StateNotice v-if="favorites.storageWarning" class="service-note" tone="warning" inline role="status" :message="favorites.storageWarning" />

    <section v-if="loading" class="empty-state" role="status">
      <StateNotice tone="loading" centered title="正在读取题库…" message="正在确认真实服务状态并逐页读取已发布题目，请稍候。" />
    </section>
    <div v-else-if="filtered.length" class="question-grid" :aria-busy="loading"><QuestionCard v-for="question in filtered" :key="question.id" :question="question" @select="openQuestion" /></div>
    <StateNotice v-else class="empty-state" tone="neutral" centered :title="onlyFavorites ? '还没有符合条件的收藏题目' : '暂时没有匹配的题目'" :message="onlyFavorites ? '点击题目卡片右上角星标，即可在本机按当前邮箱收藏；不会云同步。' : '试试减少筛选条件，或搜索其他话题。'">
      <template #actions><button type="button" class="button button--primary" @click="resetFilters">清除全部筛选</button></template>
    </StateNotice>

    <section class="library-note"><ShieldCheck :size="19" /><div><strong>只练习现行、已授权的内容</strong><p>TOEFL 题目均为 2026 新题型；所有内容标注来源与授权，不混入旧 Task 1–4 或来源不明的“机经”。{{ source === 'demo' ? '当前为本地演示题库，真实服务恢复后可重试读取。' : '题库按游标逐页读取并按题目 ID 去重，任一页失败会明确回退演示。' }}</p></div></section>

    <BaseModal :open="Boolean(selected)" labelledby="question-dialog-title" describedby="question-dialog-desc" size="md" close-label="关闭题目详情" @close="closeQuestion()">
      <div v-if="selected" class="question-dialog">
        <div class="question-dialog__badges"><span class="exam-badge">{{ selected.exam }}</span><span>{{ selected.task }}</span><span>{{ selected.topic }}</span><span>{{ selected.difficulty }}</span></div>
        <h2 id="question-dialog-title">{{ selected.title }}</h2>
        <p id="question-dialog-desc" class="question-dialog__zh">{{ selected.titleZh }}</p>
        <p class="question-dialog__description">{{ selected.description }}</p>
        <div class="question-dialog__facts"><span><Clock3 :size="16" /> {{ selected.duration }}</span><span><BookOpen :size="16" /> {{ selected.items }} 项任务</span></div>
        <div class="question-dialog__cue"><p>本题作答提示</p><ul><li v-for="cue in selected.cue" :key="cue"><Check :size="14" />{{ cue }}</li></ul></div>
        <fieldset class="mode-options"><legend>选择练习模式</legend><label v-for="mode in selected.modes" :key="mode" :class="{ 'is-selected': selectedMode === mode }"><input v-model="selectedMode" type="radio" name="practice-mode" :value="mode" /><span class="mode-radio"><i /></span><span><strong>{{ modeNames[mode] }}</strong><small>{{ modeDescriptions[mode] }}</small></span><Sparkles v-if="mode === 'guided'" :size="17" /></label></fieldset>
        <button type="button" class="button button--secondary button--wide dialog-favorite" :aria-pressed="favorites.isFavorite('question', selected.id)" :aria-label="favorites.isFavorite('question', selected.id) ? `取消收藏题目：${selected.title}` : `收藏题目：${selected.title}`" @click="toggleSelectedFavorite"><Star :size="16" :fill="favorites.isFavorite('question', selected.id) ? 'currentColor' : 'none'" />{{ favorites.isFavorite('question', selected.id) ? '已收藏题目，点击取消' : '收藏题目' }}</button>
        <button type="button" class="button button--primary button--wide" :disabled="startingPractice" :aria-busy="startingPractice" @click="start">检查设备并开始 <ArrowRight :size="17" /></button>
        <p class="question-dialog__privacy">{{ auth.isRealSession ? '首次开始前会检测麦克风与网络，通过后本机记住设备授权，后续题目可直接开始；真实练习会创建私有录音并上传分析。' : '首次开始前会检测麦克风与网络，通过后本机记住设备授权；当前为本地演示/未连接真实服务，练习不会上传录音。' }}</p>
      </div>
    </BaseModal>
  </div>
</template>

<style scoped>
.page-heading-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; margin-bottom: 30px; }
.page-heading-row h1 { margin-top: 8px; font-size: clamp(28px, 3vw, 38px); letter-spacing: -1px; }
.page-subtitle { margin-top: 10px; color: var(--text-soft); font-size: var(--text-sm); }
.library-stat { display: flex; align-items: center; gap: 12px; padding-bottom: 4px; }
.library-stat strong { color: var(--forest); font-family: var(--font-editorial); font-size: 36px; font-weight: 500; }
.library-stat span { color: var(--muted); font-size: var(--text-2xs); line-height: 1.7; }
.filter-panel { margin-bottom: 25px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); }
.filter-panel__top { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 14px 16px; }
.exam-tabs { display: flex; align-items: center; gap: 5px; }
.exam-tabs button { min-height: 40px; display: flex; align-items: center; gap: 7px; padding: 9px 13px; border: 0; border-radius: var(--radius-md); color: var(--text-soft); background: transparent; font-size: var(--text-sm); font-weight: 600; cursor: pointer; }
.exam-tabs button span { color: var(--muted); font-size: var(--text-2xs); font-weight: 600; }
.exam-tabs button.is-active { color: var(--forest); background: var(--primary); }
.exam-tabs button.is-active span { color: var(--forest-light); }
.search-box { width: 250px; display: flex; align-items: center; gap: 8px; padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--radius-md); color: var(--muted); background: var(--canvas); }
.search-box:focus-within { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.search-box input { min-width: 0; flex: 1; border: 0; outline: 0; color: var(--ink); background: transparent; font-size: var(--text-xs); }
.search-box input:focus-visible { outline: none; }
.search-box kbd { padding: 2px 4px; border: 1px solid var(--line); border-radius: var(--radius-xs); color: var(--muted); background: var(--surface-raised); font-family: inherit; font-size: var(--text-2xs); white-space: nowrap; }
.filter-panel__bottom { display: flex; align-items: center; flex-wrap: wrap; gap: 9px; padding: 12px 16px; border-top: 1px solid var(--line-soft); background: var(--canvas); border-radius: 0 0 var(--radius-card) var(--radius-card); }
.filter-label { display: inline-flex; align-items: center; gap: 5px; margin-right: 4px; color: var(--muted); font-size: var(--text-2xs); }
.select-wrap { position: relative; display: flex; align-items: center; }
.select-wrap:focus-within { border-radius: var(--radius-sm); outline: 2px solid var(--forest-light); outline-offset: 2px; }
.select-wrap select { min-width: 122px; min-height: 36px; padding: 7px 29px 7px 10px; border: 1px solid var(--line); border-radius: var(--radius-sm); outline: none; appearance: none; color: var(--text-soft); background: var(--surface-raised); font-size: var(--text-xs); cursor: pointer; }
.select-wrap svg { position: absolute; right: 9px; pointer-events: none; color: var(--muted); }
.result-count { margin-left: auto; color: var(--muted); font-size: var(--text-2xs); }
.favorites-filter { min-height: 36px; display: inline-flex; align-items: center; gap: 5px; padding: 7px 10px; border: 1px solid var(--line); border-radius: var(--radius-sm); color: var(--text-soft); background: var(--surface); font-size: var(--text-2xs); cursor: pointer; }
.favorites-filter.is-active { color: var(--gold-ink); border-color: var(--star-line); background: var(--star-soft); }
.favorites-filter span { font-variant-numeric: tabular-nums; }
.dialog-favorite { margin-bottom: 10px; color: var(--gold-ink); }
.question-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.service-note { margin-bottom: 18px; }
.empty-state { padding: 0; border: 0; background: transparent; }
.empty-state > * { width: 100%; }
.library-note { display: flex; align-items: flex-start; gap: 12px; margin-top: 28px; padding: 17px 20px; border-radius: var(--radius-xl); color: var(--forest); background: var(--mint-soft); }
.library-note svg { flex: 0 0 auto; margin-top: 1px; }
.library-note strong { display: block; font-size: var(--text-xs); }
.library-note p { margin-top: 5px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.7; }
.question-dialog__badges { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; padding-right: 40px; color: var(--muted); font-size: var(--text-2xs); }
.question-dialog__badges span + span { padding-left: 8px; border-left: 1px solid var(--line); }
.exam-badge { padding: 4px 7px; border-radius: var(--radius-xs); color: var(--forest); background: var(--mint); font-size: var(--text-2xs); font-weight: 800; letter-spacing: .6px; }
.question-dialog h2 { max-width: 470px; margin-top: 18px; padding-right: 10px; font-family: var(--font-editorial); font-size: 29px; font-weight: 550; line-height: 1.25; }
.question-dialog__zh { margin-top: 7px; color: var(--text-soft); font-size: var(--text-sm); }
.question-dialog__description { margin-top: 18px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.question-dialog__facts { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 17px; color: var(--muted); font-size: var(--text-xs); }
.question-dialog__facts span { display: inline-flex; align-items: center; gap: 6px; }
.question-dialog__cue { margin-top: 23px; padding: 17px; border-radius: var(--radius-xl); background: var(--canvas); }
.question-dialog__cue > p { margin-bottom: 11px; font-size: var(--text-xs); font-weight: 650; }
.question-dialog__cue ul { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 0; padding: 0; list-style: none; }
.question-dialog__cue li { display: flex; align-items: center; gap: 6px; color: var(--text-soft); font-size: var(--text-2xs); }
.question-dialog__cue li svg { color: var(--forest-light); flex: 0 0 auto; }
.mode-options { display: grid; gap: 8px; margin: 23px 0; padding: 0; border: 0; min-width: 0; }
.mode-options legend { margin-bottom: 10px; font-size: var(--text-xs); font-weight: 650; }
.mode-options label { position: relative; display: flex; align-items: center; gap: 11px; padding: 13px; border: 1px solid var(--line); border-radius: var(--radius-lg); cursor: pointer; }
.mode-options label:has(input:focus-visible) { outline: 2px solid var(--forest-light); outline-offset: 2px; }
.mode-options label.is-selected { border-color: var(--forest-light); background: var(--mint-soft); }
.mode-options input { position: absolute; opacity: 0; }
.mode-radio { width: 18px; height: 18px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; border: 1px solid #aab7af; border-radius: 50%; background: var(--surface-raised); }
.mode-options label.is-selected .mode-radio { border-color: var(--forest); }
.mode-options label.is-selected .mode-radio i { width: 9px; height: 9px; border-radius: 50%; background: var(--forest); }
.mode-options strong, .mode-options small { display: block; }
.mode-options strong { font-size: var(--text-xs); }
.mode-options small { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.5; }
.mode-options label > svg { margin-left: auto; color: var(--accent-dark); flex: 0 0 auto; }
.question-dialog__privacy { margin-top: 10px; color: var(--muted); font-size: var(--text-2xs); text-align: center; line-height: 1.6; }
@media (max-width: 1250px) { .question-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 720px) {
  .page-heading-row { align-items: flex-start; flex-direction: column; gap: 12px; }
  .library-stat { display: none; }
  .filter-panel__top { align-items: stretch; flex-direction: column; }
  .exam-tabs { overflow-x: auto; padding-bottom: 2px; }
  .exam-tabs button { flex: 0 0 auto; }
  .search-box { width: auto; }
  .search-box kbd { display: none; }
  .filter-panel__bottom { flex-wrap: wrap; }
  .result-count { width: 100%; margin: 4px 0 0; }
  .question-grid { grid-template-columns: 1fr; }
}
@media (max-width: 520px) {
  .exam-tabs button { padding: 8px 9px; font-size: var(--text-xs); }
  .exam-tabs button span { display: none; }
  .filter-label { width: 100%; }
  .select-wrap { flex: 1; min-width: 0; }
  .select-wrap select { width: 100%; min-width: 0; }
  .favorites-filter { flex: 1; justify-content: center; }
  .question-dialog h2 { font-size: 25px; }
  .question-dialog__cue ul { grid-template-columns: 1fr; }
}
</style>
