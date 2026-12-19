<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BookMarked, Check, ChevronDown, ChevronLeft, CircleAlert, Clock3, FileAudio, FileText, Gauge, Info, LoaderCircle, MessageSquareText, Quote, RefreshCw, RotateCcw, ShieldCheck, Sparkles, Star, ThumbsUp, Trash2, TrendingUp } from '@lucide/vue'
import FeedbackItem from '../components/FeedbackItem.vue'
import BaseModal from '../components/BaseModal.vue'
import StateNotice from '../components/StateNotice.vue'
import { improvements as demoImprovements, transcript as demoTranscript } from '../data/mock'
import { deleteRecording, getPracticeSession, getReport, retryPractice, submitReportFeedback, type PracticeReport, type PracticeSession } from '../api/practice'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'
import { buildTranscriptSegments, type EvidenceInput } from '../lib/evidence'
import { activeRecordingIds, deleteSessionRecordings, deletedRecordingCount } from '../lib/recordings'
import type { Improvement } from '../types'

const route = useRoute()
const focusQuery = ref(typeof route.query.focus === 'string' ? route.query.focus : '')
const router = useRouter()
const auth = useAuthStore()
const favorites = useFavoritesStore()
const reportId = String(route.params.reportId)
const practice = usePracticeStore()
const activity = useActivityStore()

const isDemo = computed(() => reportId === 'demo-report')
const loading = ref(!isDemo.value)
const report = ref<PracticeReport | null>(null)
const loadError = ref('')
const actionError = ref('')
const actionNotice = ref('')
const showTranscript = ref(false)
const showCitations = ref(false)
const rating = ref(0)
const feedbackComment = ref('')
const feedbackSubmitting = ref(false)
const feedbackSent = ref(false)
const feedbackDemo = ref(false)
const retrying = ref(false)

const recordingResponses = ref<PracticeSession['responses'] | null>(null)
const recordingError = ref('')
const recordingNotice = ref('')
const recordingBusy = ref<'idle' | 'loading' | 'deleting' | 'deleted'>('idle')
const recordingModalOpen = ref(false)
const pendingDeleteCount = ref(0)
const deleteError = ref('')

const dimensionNames: Record<string, string> = {
  fluency_coherence: '流利度与连贯性',
  lexical_resource: '词汇资源',
  grammatical_range_accuracy: '语法范围与准确性',
  pronunciation: '发音',
}
const unassessedNames: Record<string, string> = {
  pronunciation: 'Pronunciation · 发音',
  phoneme_accuracy: 'Phoneme Accuracy · 音素准确性',
}
const taskNames: Record<string, string> = {
  ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3',
  listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview',
}
const scopeNames: Record<string, string> = {
  single_response: '单题练习',
  task_set: '整套任务',
}
const demoDimensions = [
  { name: 'Fluency & Coherence', zh: '流利度与连贯性', score: '6.0', width: 67, change: '+0.5' },
  { name: 'Lexical Resource', zh: '词汇资源', score: '6.0', width: 67, change: '稳定' },
  { name: 'Grammar Range & Accuracy', zh: '语法范围与准确性', score: '5.5', width: 61, change: '待加强' },
]
const demoStrength = {
  text: '你用真实细节让经历变得可信',
  evidence: 'Now I can prepare a meal for my family, and that makes me feel proud.',
}
const demoCitations = [
  { id: 'demo-1', title: 'IELTS Speaking Band Descriptors', source_url: '官方评分标准', rubric_version: 'v1', score: 1 },
  { id: 'demo-2', title: 'IELTS Part 2 答题策略', source_url: '自建教学文档', rubric_version: 'v1', score: 1 },
  { id: 'demo-3', title: 'Coaching Playbook', source_url: '自建教学文档', rubric_version: 'v1', score: 1 },
]

const exam = computed(() => (report.value?.exam ?? 'ielts').toUpperCase())
const reportTitle = computed(() => report.value?.title ?? (isDemo.value ? 'Describe a skill you learned from someone' : '练习报告'))
const taskName = computed(() => {
  if (report.value) return taskNames[report.value.task_type] ?? report.value.task_type
  return isDemo.value ? 'Part 2' : ''
})
const scopeLabel = computed(() => report.value ? scopeNames[report.value.scope] ?? report.value.scope : '单题练习')
const createdLabel = computed(() => {
  if (!report.value) return '演示数据'
  const date = new Date(report.value.created_at)
  return Number.isNaN(date.getTime()) ? '时间未知' : date.toLocaleString('zh-CN', { hour12: false })
})
const citations = computed(() => report.value?.citations ?? (isDemo.value ? demoCitations : []))
const citationMap = computed(() => new Map(citations.value.map((citation) => [citation.id, citation])))

function citationText(ids: string[]) {
  if (!ids.length) return '本次无外部引用'
  return ids.map((id) => {
    const citation = citationMap.value.get(id)
    const shortId = `#${id.slice(0, 8)}`
    return citation ? `${citation.title}（${shortId}）` : shortId
  }).join('；')
}

const dimensions = computed(() => {
  if (report.value) {
    const max = report.value.exam === 'ielts' ? 9 : 5
    return report.value.dimensions
      .filter((item) => item && typeof item.id === 'string' && item.score != null)
      .map((item) => ({
        name: item.id,
        zh: dimensionNames[item.id] ?? item.id,
        score: String(item.score),
        width: Math.max(0, Math.min(100, Math.round((Number(item.score) / max) * 100))),
        change: item.id === 'pronunciation' ? '文本不可推断' : '练习估计',
      }))
  }
  return isDemo.value ? demoDimensions : []
})
const dimensionScaleLabel = computed(() => report.value?.exam === 'toefl' ? '0–5 · 练习估计' : '0–9 · 0.5 步长')
const unassessedLabels = computed(() => {
  const ids = new Set<string>()
  if (report.value) {
    report.value.unassessed_dimensions.forEach((id) => ids.add(id))
    report.value.dimensions.forEach((item) => { if (item && item.score == null && item.id) ids.add(item.id) })
  } else if (isDemo.value) {
    ids.add('pronunciation')
    ids.add('phoneme_accuracy')
  }
  return [...ids].map((id) => unassessedNames[id] ?? id)
})

const strength = computed(() => report.value ? report.value.strengths[0] ?? null : (isDemo.value ? demoStrength : null))
const items = computed<Improvement[]>(() => {
  if (report.value) {
    return report.value.improvements.map((item) => ({
      dimension: dimensionNames[item.dimension] ?? item.dimension,
      priority: item.priority,
      evidence: item.evidence,
      issue: item.issue,
      suggestion: item.suggestion,
      rewrite: item.rewrite,
      nextDrill: item.next_drill,
      citation: citationText(item.citation_ids),
    }))
  }
  return isDemo.value ? demoImprovements : []
})
const durationLabel = computed(() => {
  if (!report.value) return '1:46'
  const seconds = Math.max(0, Math.round((report.value.metrics?.duration_ms ?? 0) / 1000))
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
})
const wordCount = computed(() => report.value ? report.value.metrics?.word_count ?? 0 : 214)
const wpm = computed(() => {
  if (!report.value) return 126
  return report.value.metrics?.wpm == null ? '—' : report.value.metrics.wpm
})
const rawScore = computed(() => report.value?.raw_score_estimate ?? null)
const transcriptText = computed(() => report.value ? report.value.transcript ?? '' : (isDemo.value ? demoTranscript : ''))
const transcriptSegments = computed(() => {
  if (!transcriptText.value) return []
  const evidence: EvidenceInput[] = []
  if (strength.value) evidence.push({ id: 'strength', kind: 'strength', text: strength.value.evidence })
  if (report.value) {
    report.value.improvements.forEach((item, index) => {
      evidence.push({ id: `improvement-${item.priority}-${index}`, kind: 'improvement', text: item.evidence })
    })
  } else if (isDemo.value) {
    demoImprovements.forEach((item) => {
      evidence.push({ id: `improvement-${item.priority}`, kind: 'improvement', text: item.evidence })
    })
  }
  return buildTranscriptSegments(transcriptText.value, evidence)
})
const summaryText = computed(() => {
  if (report.value) return report.value.improvements[0]?.suggestion ?? '本次报告未提供额外摘要，请结合维度、转写与证据查看。'
  return isDemo.value ? '你能够完整讲完学习技能的经历，也有真实的细节。优先减少重复修正，再让词汇和过去时态更稳定。' : ''
})
const versionText = computed(() => report.value
  ? `${report.value.schema_version} · ${report.value.prompt_version} · ${report.value.rubric_version}`
  : '报告 schema v1 · Prompt v1')
const canDeleteRecordings = computed(() => !isDemo.value && auth.isRealSession)
const deleteButtonLabel = computed(() => {
  if (recordingBusy.value === 'loading') return '正在读取录音…'
  if (recordingBusy.value === 'deleting') return '正在删除…'
  if (recordingBusy.value === 'deleted') return '录音已删除'
  if (recordingError.value) return '重试删除录音'
  return '删除本次练习录音'
})

let readingIdleTimer: ReturnType<typeof setTimeout> | undefined
function noteReadingActivity() {
  if (document.hidden) return
  activity.start('report')
  if (readingIdleTimer) clearTimeout(readingIdleTimer)
  readingIdleTimer = setTimeout(() => activity.stop('report'), 60000)
}
async function loadReport() {
  if (isDemo.value) return
  loading.value = true
  loadError.value = ''
  actionError.value = ''
  actionNotice.value = ''
  recordingResponses.value = null
  recordingError.value = ''
  recordingNotice.value = ''
  recordingBusy.value = 'idle'
  try {
    report.value = await getReport(reportId)
  } catch (error) {
    report.value = null
    const message = error instanceof Error && error.message ? error.message : ''
    loadError.value = message === 'UNAUTHENTICATED'
      ? '登录状态已失效，请重新登录后再读取真实报告。'
      : message || '报告服务暂时不可用。'
  } finally {
    loading.value = false
  }
}
async function retry() {
  actionError.value = ''
  actionNotice.value = ''
  if (isDemo.value || !report.value) {
    actionNotice.value = '当前是本地演示报告，不包含真实会话，无法创建针对复练。连接 Supabase 并登录真实账号后，可对真实报告发起复练。'
    return
  }
  if (retrying.value) return
  retrying.value = true
  try {
    const result = await retryPractice(report.value.session_id)
    const focusId = result.retry_focus_dimension || report.value.improvements[0]?.dimension
    practice.focus = (focusId && dimensionNames[focusId]) || focusId || '流利度与连贯性'
    practice.isRetry = true
    practice.deviceReady = true
    await router.push(`/practice/${result.id}`)
  } catch (error) {
    actionError.value = error instanceof Error && error.message ? error.message : '复练创建失败，请重试。'
  } finally {
    retrying.value = false
  }
}
function toggleReportFavorite() {
  favorites.toggleFavorite({ id: `report:${reportId}`, type: 'report', targetId: reportId, title: reportTitle.value, subtitle: `${exam.value} · ${taskName.value} · ${createdLabel.value}`, exam: exam.value as 'IELTS' | 'TOEFL', route: `/report/${reportId}`, createdAt: Date.now() })
}
function toggleStrengthFavorite() {
  if (!strength.value) return
  favorites.toggleFavorite({ id: `expression:${reportId}:strength`, type: 'expression', targetId: `${reportId}:strength`, title: strength.value.evidence, subtitle: `${reportTitle.value} · 亮点原话`, exam: exam.value as 'IELTS' | 'TOEFL', route: `/report/${reportId}?focus=strength`, createdAt: Date.now() })
}
async function sendFeedback() {
  if (!rating.value || feedbackSubmitting.value || feedbackSent.value) return
  actionError.value = ''
  if (isDemo.value || !report.value) {
    feedbackSent.value = true
    feedbackDemo.value = true
    return
  }
  feedbackSubmitting.value = true
  try {
    await submitReportFeedback(reportId, rating.value, feedbackComment.value.trim() || undefined)
    feedbackSent.value = true
    feedbackDemo.value = false
  } catch (error) {
    actionError.value = error instanceof Error && error.message ? error.message : '评价提交失败，请重试。'
  } finally {
    feedbackSubmitting.value = false
  }
}
async function openDeleteRecordings() {
  if (!canDeleteRecordings.value || !report.value || recordingBusy.value === 'loading' || recordingBusy.value === 'deleting' || recordingBusy.value === 'deleted') return
  recordingError.value = ''
  recordingNotice.value = ''
  deleteError.value = ''
  actionError.value = ''
  recordingBusy.value = 'loading'
  try {
    if (!recordingResponses.value) {
      const session = await getPracticeSession(report.value.session_id)
      recordingResponses.value = session.responses
    }
  } catch (error) {
    recordingBusy.value = 'idle'
    recordingError.value = error instanceof Error && error.message ? error.message : '无法读取本次练习的录音状态，请稍后重试。'
    return
  }
  recordingBusy.value = 'idle'
  const active = activeRecordingIds(recordingResponses.value ?? [])
  if (!active.length) {
    recordingNotice.value = deletedRecordingCount(recordingResponses.value ?? []) > 0
      ? '本次练习的录音已删除，文本报告继续保留。'
      : '本次练习没有可删除的录音。'
    return
  }
  pendingDeleteCount.value = active.length
  recordingModalOpen.value = true
}
async function confirmDeleteRecordings() {
  if (recordingBusy.value === 'deleting') return
  const responses = recordingResponses.value ?? []
  const active = activeRecordingIds(responses)
  if (!active.length) {
    recordingModalOpen.value = false
    return
  }
  recordingBusy.value = 'deleting'
  deleteError.value = ''
  pendingDeleteCount.value = active.length
  const result = await deleteSessionRecordings(responses, deleteRecording)
  if (result.deleted.length) {
    const deleted = new Set(result.deleted)
    recordingResponses.value = responses.map((response) => (
      response.recording_id && deleted.has(response.recording_id)
        ? { ...response, recording_status: 'deleted' }
        : response
    ))
  }
  if (result.failed.length) {
    recordingBusy.value = 'idle'
    pendingDeleteCount.value = activeRecordingIds(recordingResponses.value ?? []).length
    deleteError.value = `有 ${result.failed.length} 段录音删除失败：${result.failed[0].message}。可以重试删除剩余录音。`
    return
  }
  recordingBusy.value = 'deleted'
  recordingModalOpen.value = false
  recordingError.value = ''
  recordingNotice.value = `已删除 ${result.deleted.length} 段录音，访问链接已失效，文本报告继续保留。`
}
function closeDeleteModal() {
  if (recordingBusy.value === 'deleting') return
  recordingModalOpen.value = false
  if (deleteError.value) {
    recordingError.value = deleteError.value
    deleteError.value = ''
  }
}
async function scrollToTranscript() {
  showTranscript.value = true
  await nextTick()
  document.getElementById('report-transcript')?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest' })
}
async function applyFocus() {
  const focus = focusQuery.value
  if (!focus) return
  await nextTick()
  const behavior = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
  if (focus === 'strength') {
    showTranscript.value = true
    await nextTick()
    document.getElementById('strength-card')?.scrollIntoView({ behavior, block: 'center' })
    return
  }
  if (focus.startsWith('expression-')) {
    const priority = Number(focus.slice('expression-'.length))
    showTranscript.value = true
    await nextTick()
    document.getElementById(`feedback-${priority}`)?.scrollIntoView({ behavior, block: 'start' })
  }
}
watch(() => route.query.focus, (value) => {
  focusQuery.value = typeof value === 'string' ? value : ''
  void applyFocus()
})
onMounted(() => {
  void loadReport().then(() => { if (isDemo.value || report.value) void applyFocus() })
  window.addEventListener('scroll', noteReadingActivity, { passive: true })
  window.addEventListener('pointerdown', noteReadingActivity)
  window.addEventListener('keydown', noteReadingActivity)
  noteReadingActivity()
})
onUnmounted(() => {
  window.removeEventListener('scroll', noteReadingActivity)
  window.removeEventListener('pointerdown', noteReadingActivity)
  window.removeEventListener('keydown', noteReadingActivity)
  if (readingIdleTimer) clearTimeout(readingIdleTimer)
  activity.stop('report')
})
</script>

<template>
  <div class="report-page page-enter">
    <div class="report-topline"><RouterLink to="/history" class="back-link"><ChevronLeft :size="16" /> 返回练习复盘</RouterLink><span>{{ isDemo ? '本地演示报告' : `报告编号 · ${reportId}` }}</span></div>

    <template v-if="isDemo || (!loading && !loadError && report)">
      <section class="report-heading">
        <div>
          <div class="report-badges"><span>{{ exam }}</span><span>{{ taskName }}</span><span>{{ scopeLabel }}</span><span class="report-complete"><Check :size="12" /> {{ isDemo ? '本地演示' : '分析完成' }}</span></div>
          <h1>{{ reportTitle }}</h1>
          <p>{{ createdLabel }} · {{ versionText }}</p>
        </div>
        <div class="report-heading__actions">
          <button v-if="auth.isLoggedIn" type="button" class="button button--secondary" :aria-pressed="favorites.isFavorite('report', reportId)" @click="toggleReportFavorite"><Star :size="16" :fill="favorites.isFavorite('report', reportId) ? 'currentColor' : 'none'" />{{ favorites.isFavorite('report', reportId) ? '已收藏报告' : '收藏报告' }}</button>
          <button type="button" class="button button--primary" :disabled="retrying" @click="retry"><LoaderCircle v-if="retrying" :size="16" class="spin" /><RotateCcw v-else :size="16" /> {{ retrying ? '正在创建复练…' : '开始针对复练' }}</button>
        </div>
      </section>

      <div class="disclaimer"><Info :size="15" /><p><strong>AI 练习反馈，非官方成绩。</strong>以下分数仅为本题练习估计，不代表完整考试成绩或官方评分结果。{{ isDemo ? '当前内容为本地演示报告。' : '' }}</p></div>
      <StateNotice v-if="actionError" class="action-notice" tone="danger" inline role="alert" :message="actionError" />
      <StateNotice v-if="actionNotice" class="action-notice" tone="info" inline :message="actionNotice" />

      <section class="summary-card">
        <div class="summary-card__intro">
          <p class="eyebrow">这次表现</p>
          <h2>{{ strength ? strength.text : '本次报告未提供亮点摘要' }}</h2>
          <p v-if="summaryText">{{ summaryText }}</p>
          <div class="objective-metrics">
            <span><Clock3 :size="16" /><strong>{{ durationLabel }}</strong><small>作答时长</small></span>
            <span><FileText :size="16" /><strong>{{ wordCount }}</strong><small>有效词数</small></span>
            <span><Gauge :size="16" /><strong>{{ wpm }}</strong><small>WPM 语速</small></span>
          </div>
          <p v-if="rawScore !== null" class="raw-score">本题练习估计：<strong>{{ rawScore }}</strong>{{ exam === 'TOEFL' ? '（0–5）' : '' }}</p>
        </div>
        <div class="dimension-panel">
          <div class="dimension-panel__heading"><h3>本题维度练习估计</h3><span>{{ dimensionScaleLabel }}</span></div>
          <template v-if="dimensions.length">
            <div v-for="item in dimensions" :key="item.name" class="dimension-row">
              <div><span>{{ item.zh }}<small>{{ item.name }}</small></span><strong>{{ item.score }}</strong></div>
              <div class="dimension-track" role="presentation"><i :style="{ width: `${item.width}%` }" /></div>
              <p>{{ item.change }}</p>
            </div>
          </template>
          <p v-else class="dimension-empty">本次报告未返回可量化的维度分数；系统不会仅凭文本推断维度或发音分数。</p>
          <div v-if="unassessedLabels.length" class="unassessed">
            <span>{{ unassessedLabels.join(' · ') }}</span><strong>未评估</strong>
            <p>本次没有经授权的声学评估依据，不从文本推断发音或音素分数。</p>
          </div>
        </div>
      </section>

      <section v-if="strength" id="strength-card" class="strength-card">
        <span class="strength-card__icon"><ThumbsUp :size="22" /></span>
        <div>
          <p class="eyebrow">这次最值得保留的亮点</p>
          <h2>{{ strength.text }}</h2>
          <p>这条反馈来自你的真实回答，保留有效的表达细节，再针对一个问题复练。</p>
          <blockquote>
            <Quote :size="15" /> “{{ strength.evidence }}”
            <button v-if="auth.isLoggedIn" type="button" class="expression-favorite" :aria-pressed="favorites.isFavorite('expression', `${reportId}:strength`)" :aria-label="favorites.isFavorite('expression', `${reportId}:strength`) ? '取消收藏亮点表达' : '收藏亮点表达'" @click="toggleStrengthFavorite"><Star :size="16" :fill="favorites.isFavorite('expression', `${reportId}:strength`) ? 'currentColor' : 'none'" /></button>
            <button type="button" class="locate-link" @click="scrollToTranscript">在转写中查看</button>
          </blockquote>
        </div>
      </section>
      <StateNotice v-else class="strength-empty" tone="neutral" inline title="本次报告未提供亮点反馈" message="这一项暂缺，不代表没有可取之处；可结合维度与优先改进查看。" />

      <div class="report-layout">
        <main class="feedback-panel">
          <div class="feedback-panel__heading"><div><p class="eyebrow">优先改进</p><h2>下一次，只聚焦这 {{ items.length }} 件事</h2></div><span>按影响力排序</span></div>
          <FeedbackItem v-for="(item, index) in items" :key="`${item.dimension}-${item.priority}-${index}`" :item="item" :index="index" :report-id="reportId" :report-title="reportTitle" :exam="exam as 'IELTS' | 'TOEFL'" :initially-expanded="focusQuery === `expression-${item.priority}`" />
          <StateNotice v-if="!items.length" class="feedback-empty" tone="neutral" inline title="本次报告没有优先改进项" message="请结合转写与维度说明复盘；如为部分结果，可重新完成一次练习。" />
        </main>
        <aside class="report-aside">
          <section class="retry-card">
            <span class="retry-card__icon"><RotateCcw :size="21" /></span>
            <p class="eyebrow">把建议变成下一次动作</p>
            <h2>围绕“{{ items[0]?.dimension || '连贯表达' }}”<br />立即复练一次</h2>
            <p>{{ isDemo ? '本地演示不创建真实会话；真实报告可针对同一薄弱维度发起复练。' : '同一题型、同一个薄弱维度。保留本次报告，用一次短练习完成具体改进。' }}</p>
            <ul><li><Check :size="13" /> 只保留最关键的提示</li><li><Check :size="13" /> 加入一个具体个人细节</li><li><Check :size="13" /> 完成后查看同维度对比</li></ul>
            <button type="button" class="button button--lime button--wide" :disabled="retrying" @click="retry"><LoaderCircle v-if="retrying" :size="16" class="spin" /><RotateCcw v-else :size="16" /> {{ retrying ? '正在创建复练…' : '开始针对复练' }}</button>
            <RouterLink to="/history?compare=1" class="compare-link"><TrendingUp :size="14" /> 先看看前后对比</RouterLink>
          </section>

          <section class="report-details">
            <button type="button" :aria-expanded="showTranscript" aria-controls="report-transcript" @click="showTranscript = !showTranscript"><span><MessageSquareText :size="16" /> 查看本次完整转写</span><ChevronDown :size="16" :class="{ 'is-rotated': showTranscript }" /></button>
            <div v-if="showTranscript" id="report-transcript" class="transcript-content">
              <div v-if="transcriptSegments.length" class="transcript-legend"><span><i class="is-strength" /> 亮点原话</span><span><i class="is-improvement" /> 改进证据</span></div>
              <p v-if="transcriptSegments.length" class="transcript-text">
                <template v-for="(segment, index) in transcriptSegments" :key="index">
                  <mark v-if="segment.kind !== 'plain'" :class="['evidence-mark', `is-${segment.kind}`]" :title="segment.kind === 'strength' ? '亮点原话' : '改进证据'">{{ segment.text }}</mark>
                  <template v-else>{{ segment.text }}</template>
                </template>
              </p>
              <p v-else class="transcript-empty">本次报告未包含转写文本。</p>
              <small>ASR 原始转写 · 未预先修正语法 · 证据已高亮标注</small>
            </div>
          </section>

          <section class="report-details">
            <button type="button" :aria-expanded="showCitations" aria-controls="report-citations" @click="showCitations = !showCitations"><span><BookMarked :size="16" /> 教学依据与版本（{{ citations.length }}）</span><ChevronDown :size="16" :class="{ 'is-rotated': showCitations }" /></button>
            <div v-if="showCitations" id="report-citations" class="citation-content">
              <ol v-if="citations.length">
                <li v-for="citation in citations" :key="citation.id">
                  <strong>#{{ citation.id.slice(0, 8) }} {{ citation.title }}</strong>
                  <span v-if="/^https?:/i.test(citation.source_url)"><a :href="citation.source_url" target="_blank" rel="noopener noreferrer">{{ citation.source_url }}</a> · {{ citation.rubric_version }}</span>
                  <span v-else>{{ citation.source_url }} · {{ citation.rubric_version }}</span>
                </li>
              </ol>
              <p v-else>本次报告没有外部教学引用。</p>
              <p>引用仅来自本次检索白名单，未使用无依据引用。</p>
            </div>
          </section>

          <section class="data-card" aria-labelledby="recording-data-title">
            <div class="data-card__heading"><FileAudio :size="16" /><h3 id="recording-data-title">录音与隐私</h3></div>
            <p v-if="isDemo || !auth.isRealSession" id="recording-demo-note">本地演示报告不包含真实录音，录音删除不可用。真实账号可在报告中提前删除私人录音，文本报告会保留。</p>
            <p v-else>录音默认保留 30 天；提前删除后音频对象与访问链接失效，文本报告继续保留。</p>
            <button type="button" class="button button--secondary button--small button--wide" :disabled="!canDeleteRecordings || recordingBusy === 'loading' || recordingBusy === 'deleting' || recordingBusy === 'deleted'" :aria-describedby="isDemo || !auth.isRealSession ? 'recording-demo-note' : undefined" @click="openDeleteRecordings">
              <LoaderCircle v-if="recordingBusy === 'loading' || recordingBusy === 'deleting'" :size="15" class="spin" /><Trash2 v-else :size="15" /> {{ canDeleteRecordings ? deleteButtonLabel : '删除本次练习录音（演示不可用）' }}
            </button>
            <p v-if="recordingNotice" class="inline-status" role="status"><Check :size="14" /> {{ recordingNotice }}</p>
            <p v-if="recordingError && !recordingModalOpen" class="inline-error" role="alert"><CircleAlert :size="14" /> {{ recordingError }}</p>
          </section>

          <section class="version-note"><ShieldCheck :size="16" /><p>{{ versionText }}<br />{{ report?.model_version || '本地演示模型' }}</p></section>
        </aside>
      </div>

      <section class="report-feedback" aria-labelledby="report-feedback-title">
        <div v-if="!feedbackSent" class="feedback-form-row">
          <div class="feedback-intro">
            <span><Sparkles :size="20" /></span>
            <div><h3 id="report-feedback-title">这份反馈对你有帮助吗？</h3><p>{{ isDemo ? '本地演示评分只记录在页面中，不会发送到服务器。' : '你的评价会通过真实接口提交，只用于改进反馈质量。' }}</p></div>
          </div>
          <div class="feedback-controls">
            <div class="rating" role="group" aria-label="为报告评 1 到 5 分">
              <button v-for="value in 5" :key="value" type="button" :aria-label="`${value} 分`" :aria-pressed="rating >= value" :class="{ 'is-active': rating >= value }" @click="rating = value"><Star :size="20" :fill="rating >= value ? 'currentColor' : 'none'" /></button>
            </div>
            <button type="button" class="button button--secondary button--small" :disabled="!rating || feedbackSubmitting" @click="sendFeedback"><LoaderCircle v-if="feedbackSubmitting" :size="15" class="spin" />{{ feedbackSubmitting ? '正在提交…' : isDemo ? '记录演示评分' : '提交评价' }}</button>
          </div>
          <label v-if="!isDemo" class="feedback-comment"><span>可选评价说明（最多 2000 字）</span><textarea v-model="feedbackComment" rows="2" maxlength="2000" placeholder="哪些反馈最有用？还有哪里需要改进？" /></label>
        </div>
        <div v-else class="feedback-thanks" role="status">
          <Check :size="20" />
          <span><strong>{{ feedbackDemo ? '已记录本地演示评分' : '谢谢你的评价' }}</strong><p>{{ feedbackDemo ? '这是本地演示报告，评分没有发送到服务器。' : '我们会用它让下一次反馈更有帮助。' }}</p></span>
        </div>
      </section>
    </template>

    <section v-else class="report-state">
      <StateNotice v-if="loading" tone="loading" title="正在读取真实报告" message="正在从服务端读取维度、证据、引用与转写，请稍候。" />
      <StateNotice v-else-if="loadError" tone="danger" title="暂时无法读取这份报告" :message="`${loadError} 当前不会用本地演示内容代替真实数据。`">
        <template #actions>
          <button type="button" class="button button--primary" @click="loadReport"><RefreshCw :size="16" /> 重新读取</button>
          <RouterLink class="button button--secondary" to="/report/demo-report">查看本地演示报告</RouterLink>
          <RouterLink class="button button--secondary" to="/history">返回练习复盘</RouterLink>
        </template>
      </StateNotice>
      <StateNotice v-else tone="warning" title="报告不存在或暂不可用" message="请返回练习复盘确认报告状态，或重新完成一次练习。">
        <template #actions><RouterLink class="button button--primary" to="/history">返回练习复盘</RouterLink></template>
      </StateNotice>
    </section>

    <footer class="report-footer"><CircleAlert :size="14" /> AISpeak爱说提供 AI 练习反馈与训练建议，不承诺或预测官方考试成绩。</footer>

    <BaseModal :open="recordingModalOpen" labelledby="delete-recording-title" describedby="delete-recording-desc" size="sm" @close="closeDeleteModal">
      <div class="delete-dialog">
        <span class="delete-dialog__icon"><Trash2 :size="23" /></span>
        <h2 id="delete-recording-title">删除本次练习录音？</h2>
        <p id="delete-recording-desc">将删除本次练习的 {{ pendingDeleteCount }} 段录音。音频对象与访问链接会失效，文本报告和转写会继续保留；删除后不可恢复。</p>
        <p v-if="deleteError" class="inline-error" role="alert"><CircleAlert :size="14" /> {{ deleteError }}</p>
        <div class="delete-dialog__actions">
          <button type="button" class="button button--secondary" data-autofocus :disabled="recordingBusy === 'deleting'" @click="closeDeleteModal">取消</button>
          <button type="button" class="button button--danger-solid" :disabled="recordingBusy === 'deleting' || !pendingDeleteCount" @click="confirmDeleteRecordings"><LoaderCircle v-if="recordingBusy === 'deleting'" :size="16" class="spin" />{{ recordingBusy === 'deleting' ? '正在删除…' : deleteError ? '重试删除剩余录音' : '确认删除录音' }}</button>
        </div>
      </div>
    </BaseModal>
  </div>
</template>

<style scoped>
.report-page { max-width: 1190px; margin: 0 auto; }
.report-topline { display: flex; align-items: center; justify-content: space-between; margin-bottom: 25px; }
.back-link { display: inline-flex; align-items: center; gap: 4px; color: var(--muted); font-size: var(--text-xs); }
.report-topline > span { color: var(--muted); font-size: var(--text-2xs); }
.report-state { min-height: 46vh; display: flex; align-items: center; justify-content: center; }
.report-state > * { width: min(100%, 680px); }
.report-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 25px; margin-bottom: 22px; }
.report-badges { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; margin-bottom: 13px; }
.report-badges > span { padding: 4px 7px; border: 1px solid var(--line); border-radius: var(--radius-xs); color: var(--text-soft); background: var(--surface); font-size: var(--text-2xs); font-weight: 650; }
.report-badges > span:first-child { color: var(--forest); border-color: var(--mint-line-strong); background: var(--mint); font-weight: 800; letter-spacing: .5px; }
.report-badges .report-complete { display: inline-flex; align-items: center; gap: 3px; color: var(--success); border: 0; background: transparent; }
.report-heading h1 { max-width: 750px; font-family: var(--font-editorial); font-size: clamp(27px, 3.2vw, 38px); font-weight: 520; line-height: 1.2; letter-spacing: -.7px; }
.report-heading > div > p { margin-top: 8px; color: var(--muted); font-size: var(--text-xs); }
.report-heading__actions { display: flex; align-items: center; gap: 9px; flex: 0 0 auto; }
.expression-favorite { display: inline-flex; align-items: center; justify-content: center; min-width: 36px; min-height: 36px; margin-left: 4px; padding: 3px; border: 0; color: var(--star-ink); background: transparent; vertical-align: middle; cursor: pointer; }
.locate-link { margin-left: 4px; padding: 6px 2px; border: 0; color: var(--forest); background: transparent; font-family: var(--font-sans); font-size: var(--text-2xs); font-weight: 650; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap; }
.disclaimer { display: flex; align-items: flex-start; gap: 8px; margin-bottom: 20px; padding: 11px 14px; border: 1px solid var(--warning-line); border-radius: var(--radius-md); color: var(--warning-ink); background: var(--surface-warm-soft); font-size: var(--text-xs); line-height: 1.65; }
.disclaimer svg { flex: 0 0 auto; margin-top: 1px; }
.action-notice { margin-bottom: 14px; }
.summary-card { display: grid; grid-template-columns: 1fr 1.05fr; overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius-3xl); background: var(--surface); }
.summary-card__intro { padding: 32px; }
.summary-card__intro h2 { margin-top: 9px; font-size: 23px; line-height: 1.5; letter-spacing: -.5px; }
.summary-card__intro > p:not(.eyebrow) { margin-top: 12px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.9; }
.objective-metrics { display: flex; gap: 26px; margin-top: 28px; }
.objective-metrics > span { display: grid; grid-template-columns: auto auto; align-items: center; gap: 0 6px; }
.objective-metrics svg { grid-row: 1 / 3; color: var(--forest-light); }
.objective-metrics strong { font-size: 17px; font-variant-numeric: tabular-nums; }
.objective-metrics small { color: var(--muted); font-size: var(--text-2xs); }
.raw-score { color: var(--forest); font-size: var(--text-sm); }
.dimension-panel { padding: 30px 32px; border-left: 1px solid var(--line); background: var(--surface-muted); }
.dimension-panel__heading { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 19px; }
.dimension-panel__heading h3 { font-size: var(--text-sm); }
.dimension-panel__heading span { color: var(--muted); font-size: var(--text-2xs); }
.dimension-row { position: relative; margin-top: 15px; }
.dimension-row > div:first-child { display: flex; align-items: flex-start; justify-content: space-between; }
.dimension-row span { font-size: var(--text-xs); font-weight: 600; }
.dimension-row span small { display: block; margin-top: 2px; color: var(--muted); font-size: var(--text-2xs); font-weight: 400; }
.dimension-row strong { font-size: 17px; font-weight: 650; font-variant-numeric: tabular-nums; }
.dimension-track { height: 5px; margin-top: 8px; border-radius: var(--radius-md); background: var(--mint); overflow: hidden; }
.dimension-track i { display: block; height: 100%; border-radius: inherit; background: var(--forest-light); }
.dimension-row > p { position: absolute; right: 37px; bottom: 10px; color: var(--muted); font-size: var(--text-2xs); }
.dimension-empty { padding: 12px 14px; border: 1px dashed var(--line); border-radius: var(--radius-lg); color: var(--muted); font-size: var(--text-xs); line-height: 1.7; }
.unassessed { display: grid; grid-template-columns: 1fr auto; gap: 4px; margin-top: 19px; padding-top: 15px; border-top: 1px dashed var(--line); }
.unassessed span { color: var(--text-soft); font-size: var(--text-2xs); font-weight: 600; }
.unassessed strong { color: var(--muted); font-size: var(--text-2xs); }
.unassessed p { grid-column: 1 / -1; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.strength-card { display: flex; gap: 18px; margin-top: 20px; padding: 26px 30px; border: 1px solid var(--mint-line-soft); border-radius: var(--radius-2xl); background: var(--mint-soft); }
.strength-empty { margin-top: 20px; }
.strength-card__icon { display: inline-flex; align-items: center; justify-content: center; width: 43px; height: 43px; flex: 0 0 auto; border-radius: var(--radius-xl); color: var(--forest); background: var(--mint); }
.strength-card h2 { margin-top: 6px; font-size: 17px; }
.strength-card div > p:not(.eyebrow) { margin-top: 8px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.strength-card blockquote { display: flex; align-items: flex-start; flex-wrap: wrap; gap: 6px; margin: 13px 0 0; color: var(--forest); font-family: var(--font-editorial); font-size: var(--text-sm); line-height: 1.7; }
.strength-card blockquote svg { flex: 0 0 auto; margin-top: 2px; }
.report-layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 22px; margin-top: 25px; }
.feedback-panel { padding: 28px 30px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); }
.feedback-panel__heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; padding-bottom: 5px; border-bottom: 1px solid var(--line); }
.feedback-panel__heading h2 { margin-top: 6px; font-size: 19px; }
.feedback-panel__heading > span { padding-bottom: 14px; color: var(--muted); font-size: var(--text-2xs); }
.feedback-empty { margin-top: 18px; }
.report-aside { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.retry-card { padding: 25px; border: 1px solid var(--mint-line); border-radius: var(--radius-card); color: var(--forest); background: var(--mint-card); }
.retry-card__icon { display: inline-flex; padding: 10px; margin-bottom: 17px; border-radius: var(--radius-lg); color: var(--forest); background: var(--lime); }
.retry-card .eyebrow { color: var(--forest-light); }
.retry-card h2 { margin-top: 8px; color: var(--forest); font-size: 20px; line-height: 1.5; }
.retry-card > p:not(.eyebrow) { margin-top: 10px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.retry-card ul { display: grid; gap: 8px; margin: 18px 0 22px; padding: 16px 0; border-top: 1px solid var(--mint-line-strong); border-bottom: 1px solid var(--mint-line-strong); list-style: none; }
.retry-card li { display: flex; align-items: center; gap: 6px; color: var(--text-soft); font-size: var(--text-2xs); }
.retry-card li svg { color: var(--success); }
.compare-link { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 13px; color: var(--forest); font-size: var(--text-2xs); }
.report-details { border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--surface); }
.report-details > button { width: 100%; min-height: 48px; display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 15px; border: 0; color: var(--text-soft); background: transparent; font-size: var(--text-xs); text-align: left; cursor: pointer; }
.report-details > button span { display: flex; align-items: center; gap: 7px; }
.report-details > button svg { transition: transform var(--transition-fast); flex: 0 0 auto; }
.report-details > button svg.is-rotated { transform: rotate(180deg); }
.transcript-content, .citation-content { padding: 0 15px 15px; }
.transcript-legend { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 10px; color: var(--muted); font-size: var(--text-2xs); }
.transcript-legend span { display: inline-flex; align-items: center; gap: 5px; }
.transcript-legend i { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
.transcript-legend i.is-strength { background: var(--mint); border: 1px solid var(--forest-light); }
.transcript-legend i.is-improvement { background: var(--accent-soft); border: 1px solid var(--accent-dark); }
.transcript-text { color: var(--text-soft); font-family: var(--font-editorial); font-size: var(--text-sm); line-height: 1.85; white-space: pre-wrap; overflow-wrap: anywhere; }
.evidence-mark { padding: 1px 2px; border-radius: 3px; color: inherit; }
.evidence-mark.is-strength { background: var(--mint); border-bottom: 2px solid var(--forest-light); }
.evidence-mark.is-improvement { background: var(--accent-soft); border-bottom: 2px solid var(--accent-dark); }
.transcript-empty { color: var(--muted); font-size: var(--text-xs); }
.transcript-content small { display: block; margin-top: 10px; color: var(--muted); font-size: var(--text-2xs); }
.citation-content ol { margin: 0; padding-left: 0; list-style: none; }
.citation-content li { margin-top: 10px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.65; }
.citation-content li strong { display: block; color: var(--ink); font-size: var(--text-xs); font-weight: 600; }
.citation-content li span { display: block; margin-top: 3px; color: var(--muted); overflow-wrap: anywhere; }
.citation-content li a { color: var(--forest); text-decoration: underline; text-underline-offset: 2px; }
.citation-content > p { margin-top: 12px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.data-card { padding: 17px 15px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--surface); }
.data-card__heading { display: flex; align-items: center; gap: 7px; color: var(--forest); }
.data-card__heading h3 { font-size: var(--text-sm); }
.data-card > p { margin: 9px 0 12px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.7; }
.inline-status, .inline-error { display: flex; align-items: flex-start; gap: 5px; margin-top: 10px !important; font-size: var(--text-2xs) !important; line-height: 1.65 !important; }
.inline-status { color: var(--success); }
.inline-error { color: var(--danger); }
.inline-status svg, .inline-error svg { flex: 0 0 auto; margin-top: 2px; }
.version-note { display: flex; align-items: flex-start; gap: 7px; padding: 5px; color: var(--muted); }
.version-note p { font-size: var(--text-2xs); line-height: 1.7; overflow-wrap: anywhere; }
.report-feedback { margin-top: 24px; padding: 21px 25px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--surface); }
.feedback-form-row { display: flex; align-items: center; flex-wrap: wrap; gap: 14px; }
.feedback-intro { display: flex; align-items: center; gap: 12px; min-width: 240px; flex: 1; }
.feedback-intro > span { display: inline-flex; color: var(--accent-dark); }
.feedback-intro h3 { font-size: var(--text-sm); }
.feedback-intro p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.feedback-controls { display: flex; align-items: center; gap: 12px; margin-left: auto; }
.rating { display: flex; gap: 2px; }
.rating button { width: 40px; height: 40px; display: inline-flex; align-items: center; justify-content: center; padding: 0; border: 0; border-radius: var(--radius-md); color: var(--line-strong); background: transparent; cursor: pointer; }
.rating button.is-active { color: var(--star); }
.rating button:hover { background: var(--star-soft); }
.feedback-comment { flex: 1 0 100%; display: grid; gap: 6px; }
.feedback-comment span { color: var(--text-soft); font-size: var(--text-2xs); font-weight: 600; }
.feedback-comment textarea { width: 100%; padding: 10px 12px; border: 1px solid var(--line); border-radius: var(--radius-md); color: var(--ink); background: var(--surface-field); font-size: var(--text-xs); line-height: 1.7; resize: vertical; }
.feedback-thanks { display: flex; align-items: center; justify-content: center; gap: 10px; color: var(--success); }
.feedback-thanks > span { color: var(--ink); }
.feedback-thanks strong { display: block; font-size: var(--text-sm); }
.feedback-thanks p { margin-top: 3px; color: var(--muted); font-size: var(--text-2xs); }
.report-footer { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 28px; color: var(--muted); font-size: var(--text-2xs); text-align: center; }
.delete-dialog { text-align: center; }
.delete-dialog__icon { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: var(--danger-soft); }
.delete-dialog h2 { margin-top: 16px; font-size: 20px; }
.delete-dialog > p { margin-top: 9px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.delete-dialog__actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 23px; }
@media (max-width: 1050px) { .summary-card { grid-template-columns: 1fr; } .dimension-panel { border-top: 1px solid var(--line); border-left: 0; } .report-layout { grid-template-columns: minmax(0, 1fr) 285px; } }
@media (max-width: 800px) { .report-layout { grid-template-columns: 1fr; } .report-aside { display: grid; grid-template-columns: 1fr 1fr; } .retry-card { grid-row: span 3; } }
@media (max-width: 620px) {
  .report-heading { align-items: stretch; flex-direction: column; }
  .report-heading__actions { flex-direction: column; }
  .report-heading__actions .button { width: 100%; }
  .report-topline > span { display: none; }
  .summary-card__intro, .dimension-panel, .feedback-panel { padding: 23px 19px; }
  .summary-card__intro h2 { font-size: 20px; }
  .objective-metrics { justify-content: space-between; gap: 10px; }
  .objective-metrics svg { display: none; }
  .objective-metrics > span { display: flex; flex-direction: column; align-items: flex-start; }
  .strength-card { padding: 22px 18px; }
  .strength-card__icon { display: none; }
  .report-aside { grid-template-columns: 1fr; }
  .retry-card { grid-row: auto; }
  .feedback-controls { width: 100%; margin-left: 0; justify-content: space-between; }
  .report-feedback { padding: 20px 17px; }
  .delete-dialog__actions { grid-template-columns: 1fr; }
}
</style>
