<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowRight, BarChart3, Check, ChevronDown, ChevronRight, CircleAlert, Clock3, FileText, Filter, LoaderCircle, RefreshCw, RotateCcw, Search, Trash2, TrendingUp } from '@lucide/vue'
import BaseModal from '../components/BaseModal.vue'
import StateNotice from '../components/StateNotice.vue'
import { history } from '../data/mock'
import { useAuthStore } from '../stores/auth'
import { deleteRecording, fetchReports, getPracticeSession, type PracticeReportListItem, type PracticeSession } from '../api/practice'
import { activeRecordingIds, deleteSessionRecordings, deletedRecordingCount } from '../lib/recordings'
import type { HistoryItem } from '../types'

const route = useRoute()
const auth = useAuthStore()
const isReal = computed(() => auth.isRealSession)
const exam = ref('全部考试')
const task = ref('全部题型')
const search = ref('')
const showCompare = ref(route.query.compare === '1')
const items = ref<HistoryItem[]>(auth.isRealSession ? [] : history)
const loading = ref(auth.isRealSession)
const loadError = ref('')
const loadingMore = ref(false)
const loadMoreError = ref('')
const nextCursor = ref<string | null>(null)
const monthDurationMs = ref(0)
const rowNotice = ref('')

const deleteModalOpen = ref(false)
const deleteTarget = ref<HistoryItem | null>(null)
const deletePhase = ref<'loading' | 'confirm' | 'deleting' | 'error' | 'done' | 'empty'>('loading')
const deleteResponses = ref<PracticeSession['responses']>([])
const deleteCount = ref(0)
const deleteError = ref('')

const taskNames: Record<string, string> = { ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3', listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview' }
const dimensionNames: Record<string, string> = { fluency_coherence: '流利度与连贯性', lexical_resource: '词汇资源', grammatical_range_accuracy: '语法范围与准确性', pronunciation: '发音' }
const taskOptions = computed(() => ['全部题型', ...new Set(['Part 1', 'Part 2', 'Part 3', 'Listen and Repeat', 'Take an Interview', ...items.value.map((item) => item.task)])])

function formatDuration(milliseconds: number) {
  const seconds = Math.max(0, Math.round(milliseconds / 1000))
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}
function mapReport(item: PracticeReportListItem): HistoryItem {
  const created = new Date(item.created_at)
  const firstImprovement = item.improvements?.[0]
  const validDate = !Number.isNaN(created.getTime())
  return {
    id: item.id,
    reportId: item.id,
    sessionId: item.session_id,
    exam: (item.exam ?? 'ielts').toUpperCase() as HistoryItem['exam'],
    task: taskNames[item.task_type] ?? item.task_type,
    title: item.title,
    date: validDate ? created.toLocaleDateString('zh-CN') : '时间未知',
    time: validDate ? created.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false }) : '',
    mode: item.mode,
    duration: formatDuration(item.metrics?.duration_ms ?? 0),
    wpm: item.metrics?.wpm ?? 0,
    focus: dimensionNames[firstImprovement?.dimension ?? ''] ?? '综合表达',
    score: item.raw_score_estimate == null ? '未评分' : String(item.raw_score_estimate),
    status: '已完成',
    retry: Boolean(item.retry_of_session_id),
    recordingDeleted: false,
  }
}
function monthDuration(reports: PracticeReportListItem[]) {
  const now = new Date()
  return reports.filter((item) => {
    const created = new Date(item.created_at)
    return !Number.isNaN(created.getTime()) && created.getFullYear() === now.getFullYear() && created.getMonth() === now.getMonth()
  }).reduce((total, item) => total + (item.metrics?.duration_ms ?? 0), 0)
}
const completedCount = computed(() => isReal.value ? items.value.length : 12)
const retryCount = computed(() => isReal.value ? items.value.filter((item) => item.retry).length : 5)
const monthMinutes = computed(() => isReal.value ? Math.round(monthDurationMs.value / 60000) : 48)
const hasMore = computed(() => isReal.value && Boolean(nextCursor.value))
const filtered = computed(() => items.value.filter((item) => {
  const keyword = search.value.trim().toLowerCase()
  return (exam.value === '全部考试' || item.exam === exam.value)
    && (task.value === '全部题型' || item.task === task.value)
    && (!keyword || `${item.title} ${item.task} ${item.date}`.toLowerCase().includes(keyword))
}))
watch(taskOptions, (options) => {
  if (!options.includes(task.value)) task.value = '全部题型'
})

async function loadFirstPage() {
  loading.value = true
  loadError.value = ''
  loadMoreError.value = ''
  rowNotice.value = ''
  try {
    const response = await fetchReports()
    items.value = response.reports.map(mapReport)
    monthDurationMs.value = monthDuration(response.reports)
    nextCursor.value = response.next_cursor
  } catch {
    items.value = []
    monthDurationMs.value = 0
    nextCursor.value = null
    loadError.value = '真实历史读取失败，未使用演示数据替代。'
  } finally {
    loading.value = false
  }
}
async function loadMore() {
  if (!nextCursor.value || loadingMore.value || loading.value) return
  loadingMore.value = true
  loadMoreError.value = ''
  try {
    const response = await fetchReports(nextCursor.value)
    const seen = new Set(items.value.map((item) => item.id))
    const mapped = response.reports.map(mapReport).filter((item) => !seen.has(item.id))
    items.value = [...items.value, ...mapped]
    monthDurationMs.value += monthDuration(response.reports)
    nextCursor.value = response.next_cursor
  } catch {
    loadMoreError.value = '加载更多真实记录失败，已加载内容保留；请稍后重试。'
  } finally {
    loadingMore.value = false
  }
}
function resetFilters() {
  exam.value = '全部考试'
  task.value = '全部题型'
  search.value = ''
}

const deleteTitle = computed(() => ({
  loading: '正在读取录音信息',
  confirm: '删除这条记录的录音？',
  deleting: '正在删除录音',
  error: '录音删除未完成',
  done: '录音已删除',
  empty: '没有可删除的录音',
}[deletePhase.value]))

async function loadDeleteSession(item: HistoryItem) {
  if (!item.sessionId) {
    deletePhase.value = 'empty'
    return
  }
  deletePhase.value = 'loading'
  deleteError.value = ''
  try {
    const session = await getPracticeSession(item.sessionId)
    deleteResponses.value = session.responses
    const active = activeRecordingIds(session.responses)
    if (!active.length) {
      if (deletedRecordingCount(session.responses) > 0) item.recordingDeleted = true
      deletePhase.value = 'empty'
      return
    }
    deleteCount.value = active.length
    deletePhase.value = 'confirm'
  } catch (error) {
    deleteError.value = error instanceof Error && error.message ? error.message : '无法读取这条记录的录音信息，请重试。'
    deletePhase.value = 'error'
  }
}
async function openDelete(item: HistoryItem) {
  if (!isReal.value || !item.sessionId) return
  deleteTarget.value = item
  deleteResponses.value = []
  deleteCount.value = 0
  deleteError.value = ''
  rowNotice.value = ''
  deleteModalOpen.value = true
  if (item.recordingDeleted) {
    deletePhase.value = 'empty'
    return
  }
  await loadDeleteSession(item)
}
async function confirmDelete() {
  if (deletePhase.value === 'deleting') return
  const responses = deleteResponses.value
  const active = activeRecordingIds(responses)
  if (!active.length) {
    deletePhase.value = 'empty'
    return
  }
  deletePhase.value = 'deleting'
  deleteError.value = ''
  deleteCount.value = active.length
  const result = await deleteSessionRecordings(responses, deleteRecording)
  if (result.deleted.length) {
    const deleted = new Set(result.deleted)
    deleteResponses.value = responses.map((response) => (
      response.recording_id && deleted.has(response.recording_id)
        ? { ...response, recording_status: 'deleted' }
        : response
    ))
  }
  if (result.failed.length) {
    deleteCount.value = activeRecordingIds(deleteResponses.value).length
    deleteError.value = `有 ${result.failed.length} 段录音删除失败：${result.failed[0].message}。`
    deletePhase.value = 'error'
    return
  }
  if (deleteTarget.value) deleteTarget.value.recordingDeleted = true
  rowNotice.value = `已删除“${deleteTarget.value?.title ?? '本次练习'}”的 ${result.deleted.length} 段录音，文本报告继续保留。`
  deletePhase.value = 'done'
}
function retryDelete() {
  if (!deleteTarget.value) return
  if (deleteResponses.value.length) void confirmDelete()
  else void loadDeleteSession(deleteTarget.value)
}
function closeDeleteModal() {
  if (deletePhase.value === 'deleting') return
  deleteModalOpen.value = false
}

onMounted(async () => {
  if (!auth.isRealSession) return
  await loadFirstPage()
})
</script>

<template>
  <div class="history-page page-enter">
    <section class="page-heading-row">
      <div><p class="eyebrow">YOUR PRACTICE JOURNEY · {{ isReal ? '真实记录 · Supabase' : '演示记录 · 本地数据' }}</p><h1>练习复盘</h1><p class="page-subtitle">回到任意报告，或比较同题型、同维度的前后变化。</p></div>
      <RouterLink to="/questions" class="button button--primary">开始新练习 <ArrowRight :size="16" /></RouterLink>
    </section>

    <section class="history-stats">
      <div><span class="stat-icon"><FileText :size="19" /></span><p>累计完成<strong>{{ completedCount }}<small>次练习</small></strong></p></div>
      <div><span class="stat-icon stat-icon--orange"><RotateCcw :size="19" /></span><p>完成改进闭环<strong>{{ retryCount }}<small>次复练</small></strong></p></div>
      <div><span class="stat-icon stat-icon--lime"><Clock3 :size="19" /></span><p>本月开口时长<strong>{{ monthMinutes }}<small>分钟</small></strong></p></div>
      <div class="history-stats__note"><TrendingUp :size="18" /><p>{{ isReal ? (hasMore ? '基于已加载的真实报告' : '来自真实报告记录') : '本周比上周多练习 1 次' }}<small>{{ isReal ? '不按演示数据推断趋势' : '持续，比单次完美更重要' }}</small></p></div>
    </section>

    <section v-if="showCompare && !isReal" class="compare-panel">
      <div class="compare-panel__heading"><div><p class="eyebrow">针对复练对比</p><h2>流利度与连贯性，有哪些具体变化？</h2><p>Describe a skill you learned from someone · IELTS Part 2</p></div><button type="button" class="button button--secondary button--small" @click="showCompare = false">收起对比 <ChevronDown :size="15" /></button></div>
      <div class="compare-version"><Check :size="13" /> 同题型 · 同维度 · 同一 Rubric v1 <span>2 次有效样本</span></div>
      <div class="compare-content">
        <div class="compare-attempts"><div class="attempt attempt--before"><p>上一次 · 12月13日</p><span>流利度与连贯性</span><strong>5.5</strong><small>113 WPM · 6 次明显停顿</small></div><ArrowRight :size="23" class="compare-arrow" /><div class="attempt attempt--after"><p>本次 · 今天</p><span>流利度与连贯性</span><strong>6.0 <small>+0.5</small></strong><small>126 WPM · 3 次明显停顿</small></div></div>
        <div class="compare-observations"><h3>这次发生了什么</h3><ul><li><Check :size="14" /><span>故事线更完整，转折前少了重复修正。</span></li><li><Check :size="14" /><span>语速更接近自然表达，没有明显赶句。</span></li><li><CircleAlert :size="14" /><span>过去时态仍有 2 处不一致，建议继续复练。</span></li></ul></div>
      </div>
      <div class="sample-warning"><CircleAlert :size="15" /><p><strong>样本不足，不判断长期趋势。</strong>这里只比较这两次同版本练习，变化不等于官方提分，也不能据此推断未来表现。</p><RouterLink to="/report/demo-report">查看本次报告 <ChevronRight :size="14" /></RouterLink></div>
    </section>
    <button v-else-if="!isReal" type="button" class="open-compare" @click="showCompare = true"><span><BarChart3 :size="19" /></span><div><strong>你有一组新的复练对比</strong><p>查看“流利度与连贯性”在两次同版本练习中的具体变化</p></div><span class="open-compare__action">查看对比 <ChevronRight :size="15" /></span></button>

    <section class="history-list-section">
      <div class="history-list-heading">
        <div><h2>全部练习记录</h2><span>{{ filtered.length }} 条{{ hasMore ? ' · 已加载' : '' }}</span></div>
        <div class="history-filters">
          <label class="history-search"><Search :size="15" /><input v-model="search" type="search" placeholder="搜索练习" aria-label="搜索练习复盘" /></label>
          <label class="select-wrap"><Filter :size="14" /><select v-model="exam" aria-label="按考试筛选"><option>全部考试</option><option>IELTS</option><option>TOEFL</option></select><ChevronDown :size="13" /></label>
          <label class="select-wrap"><select v-model="task" aria-label="按题型筛选"><option v-for="option in taskOptions" :key="option">{{ option }}</option></select><ChevronDown :size="13" /></label>
        </div>
      </div>

      <StateNotice v-if="rowNotice" class="history-notice" tone="success" inline role="status" :message="rowNotice" />

      <StateNotice v-if="loading" class="history-empty-state" tone="loading" centered title="正在读取真实练习记录…" message="不会用演示历史替代真实数据。" />
      <StateNotice v-else-if="loadError" class="history-empty-state" tone="danger" centered title="暂时无法读取真实记录" :message="loadError">
        <template #actions><button type="button" class="button button--primary" @click="loadFirstPage"><RefreshCw :size="16" /> 重试读取</button></template>
      </StateNotice>
      <template v-else>
      <div v-if="filtered.length" class="history-table-wrap">
        <table class="history-table">
          <caption class="sr-only">练习记录列表，包含考试、题型、模式、时长、重点维度、练习估计与状态</caption>
          <thead><tr><th>练习内容</th><th>模式与时长</th><th>重点维度</th><th>练习估计</th><th>状态</th><th><span class="sr-only">操作</span></th></tr></thead>
          <tbody>
            <tr v-for="item in filtered" :key="item.id">
              <td><div class="history-title"><span :class="{ 'is-toefl': item.exam === 'TOEFL' }">{{ item.exam }}</span><div><strong>{{ item.title }}</strong><p>{{ item.task }} · {{ item.date }} {{ item.time }} <i v-if="item.retry">针对复练</i> <i v-if="item.recordingDeleted" class="is-deleted">录音已删除</i></p></div></div></td>
              <td><strong class="cell-regular">{{ item.mode === 'strict' ? '严格模式' : item.mode === 'guided' ? '引导模式' : '自由对话' }}</strong><p>{{ item.duration }} · {{ item.wpm }} WPM</p></td>
              <td><span class="focus-tag">{{ item.focus }}</span></td>
              <td><strong class="score-cell">{{ item.score }}</strong></td>
              <td><span class="status-cell"><i />{{ item.status }}</span></td>
              <td>
                <div class="row-actions">
                  <RouterLink :to="`/report/${item.reportId ?? item.id}`" class="row-action" :aria-label="`查看报告：${item.title}`"><ChevronRight :size="17" /></RouterLink>
                  <button v-if="isReal" type="button" class="row-action row-action--danger" :disabled="item.recordingDeleted || !item.sessionId" :aria-label="item.recordingDeleted ? `录音已删除：${item.title}` : `删除录音：${item.title}`" :title="item.recordingDeleted ? '录音已删除' : '删除录音'" @click="openDelete(item)">
                    <Check v-if="item.recordingDeleted" :size="16" /><Trash2 v-else :size="16" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="isReal && (nextCursor || loadMoreError)" class="history-more">
        <StateNotice v-if="loadMoreError" tone="warning" inline class="load-more-error" :message="loadMoreError">
          <template #actions><button type="button" class="button button--secondary button--small" :disabled="loadingMore" @click="loadMore">重试</button></template>
        </StateNotice>
        <button v-else type="button" class="button button--secondary" :disabled="loadingMore" @click="loadMore"><LoaderCircle v-if="loadingMore" :size="15" class="spin" />{{ loadingMore ? '正在加载更多…' : '加载更多记录' }}</button>
      </div>
      <StateNotice v-if="!filtered.length && items.length" class="history-empty-state" tone="neutral" centered title="当前已加载记录中没有匹配项" :message="hasMore ? '还有更多真实记录尚未加载，可继续加载后再筛选，或清除筛选条件。' : '换一个关键词或清除筛选再试试。'">
        <template #actions><button type="button" class="button button--secondary button--small" @click="resetFilters">清除筛选</button></template>
      </StateNotice>
      <StateNotice v-if="!filtered.length && !items.length" class="history-empty-state" tone="neutral" centered title="还没有真实练习记录" message="完成第一次练习并生成报告后，会出现在这里；本机演示记录不会混入真实账号。">
        <template #actions><RouterLink to="/questions" class="button button--primary">开始新练习 <ArrowRight :size="15" /></RouterLink></template>
      </StateNotice>
      </template>
    </section>

    <p class="history-footnote"><CircleAlert :size="13" /> 趋势只在同题型、同维度、同评分版本下比较；样本不足时不会给出提升结论。{{ isReal ? '真实记录可逐条提前删除录音，文本报告继续保留。' : '演示记录不含真实录音，录音删除仅在真实账号记录中可用。' }}</p>

    <BaseModal :open="deleteModalOpen" labelledby="history-delete-title" describedby="history-delete-desc" size="sm" @close="closeDeleteModal">
      <div class="delete-dialog">
        <span class="delete-dialog__icon" :class="{ 'is-success': deletePhase === 'done' }">
          <Check v-if="deletePhase === 'done'" :size="23" />
          <LoaderCircle v-else-if="deletePhase === 'loading' || deletePhase === 'deleting'" :size="23" class="spin" />
          <Trash2 v-else :size="23" />
        </span>
        <h2 id="history-delete-title">{{ deleteTitle }}</h2>
        <p id="history-delete-desc" v-if="deletePhase === 'confirm'">将删除“{{ deleteTarget?.title }}”的 {{ deleteCount }} 段录音。音频对象与访问链接会失效，文本报告与转写继续保留；删除后不可恢复。</p>
        <p v-else-if="deletePhase === 'loading'">正在读取这条记录的录音状态…</p>
        <p v-else-if="deletePhase === 'deleting'">正在删除 {{ deleteCount }} 段录音，请保持页面打开。</p>
        <p v-else-if="deletePhase === 'done'">录音已删除，访问链接已失效，文本报告继续保留。</p>
        <p v-else-if="deletePhase === 'empty'">这条记录没有可删除的录音，可能已经删除或尚未上传。</p>
        <p v-else>{{ deleteError }}</p>
        <div class="delete-dialog__actions">
          <template v-if="deletePhase === 'confirm'">
            <button type="button" class="button button--secondary" data-autofocus @click="closeDeleteModal">取消</button>
            <button type="button" class="button button--danger-solid" @click="confirmDelete">确认删除录音</button>
          </template>
          <template v-else-if="deletePhase === 'error'">
            <button type="button" class="button button--secondary" data-autofocus @click="closeDeleteModal">关闭</button>
            <button type="button" class="button button--primary" @click="retryDelete">重试</button>
          </template>
          <template v-else-if="deletePhase === 'deleting'">
            <button type="button" class="button button--secondary" disabled>请稍候…</button>
          </template>
          <template v-else>
            <button type="button" class="button button--primary" data-autofocus @click="closeDeleteModal">完成</button>
          </template>
        </div>
      </div>
    </BaseModal>
  </div>
</template>

<style scoped>
.page-heading-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; margin-bottom: 28px; }
.page-heading-row h1 { margin-top: 8px; font-size: clamp(28px, 3vw, 38px); letter-spacing: -1px; }
.page-subtitle { margin-top: 9px; color: var(--text-soft); font-size: var(--text-sm); }
.history-stats { display: grid; grid-template-columns: repeat(3, 1fr) 1.25fr; margin-bottom: 24px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); overflow: hidden; }
.history-stats > div { display: flex; align-items: center; gap: 12px; padding: 20px; }
.history-stats > div + div { border-left: 1px solid var(--line); }
.stat-icon { display: inline-flex; padding: 10px; border-radius: var(--radius-lg); color: var(--forest); background: var(--mint); }
.stat-icon--orange { color: var(--accent-dark); background: var(--accent-soft); }
.stat-icon--lime { color: var(--gold-ink); background: var(--warm-cream); }
.history-stats p { color: var(--muted); font-size: var(--text-2xs); }
.history-stats strong { display: flex; align-items: baseline; gap: 5px; margin-top: 4px; color: var(--ink); font-size: 23px; font-variant-numeric: tabular-nums; }
.history-stats strong small { color: var(--text-soft); font-size: var(--text-2xs); font-weight: 500; }
.history-stats__note { color: var(--forest); background: var(--mint-soft); }
.history-stats__note p { color: var(--forest); font-size: var(--text-xs); font-weight: 650; }
.history-stats__note small { display: block; margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); font-weight: 400; }
.compare-panel { margin-bottom: 24px; padding: 27px; border: 1px solid var(--mint-line); border-radius: var(--radius-card); background: var(--surface); }
.compare-panel__heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; }
.compare-panel__heading h2 { margin-top: 6px; font-size: 19px; }
.compare-panel__heading > div > p:last-child { margin-top: 6px; color: var(--muted); font-size: var(--text-2xs); }
.compare-version { display: flex; align-items: center; gap: 5px; margin-top: 18px; padding: 9px 11px; border-radius: var(--radius-sm); color: var(--forest-light); background: var(--mint-soft); font-size: var(--text-2xs); }
.compare-version span { margin-left: auto; color: var(--muted); }
.compare-content { display: grid; grid-template-columns: 1.1fr 1fr; gap: 28px; margin-top: 23px; }
.compare-attempts { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 16px; }
.attempt { padding: 19px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--canvas); }
.attempt > p { color: var(--muted); font-size: var(--text-2xs); }
.attempt > span { display: block; margin-top: 13px; color: var(--text-soft); font-size: var(--text-2xs); }
.attempt > strong { display: block; margin-top: 4px; font-size: 32px; font-weight: 600; }
.attempt > strong small { color: var(--success); font-size: var(--text-2xs); }
.attempt > small { display: block; margin-top: 7px; color: var(--muted); font-size: var(--text-2xs); }
.attempt--after { border-color: var(--success-line); background: var(--mint-soft); }
.compare-arrow { color: var(--muted); }
.compare-observations { padding: 4px 0; }
.compare-observations h3 { font-size: var(--text-xs); }
.compare-observations ul { display: grid; gap: 11px; margin: 14px 0 0; padding: 0; list-style: none; }
.compare-observations li { display: flex; align-items: flex-start; gap: 7px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.65; }
.compare-observations li svg { flex: 0 0 auto; margin-top: 1px; color: var(--success); }
.compare-observations li:last-child svg { color: var(--warning); }
.sample-warning { display: flex; align-items: center; gap: 8px; margin-top: 22px; padding-top: 16px; border-top: 1px solid var(--line); }
.sample-warning > svg { flex: 0 0 auto; color: var(--warning); }
.sample-warning p { color: var(--muted); font-size: var(--text-2xs); line-height: 1.7; }
.sample-warning p strong { color: var(--text-soft); }
.sample-warning a { display: inline-flex; align-items: center; gap: 2px; flex: 0 0 auto; margin-left: auto; color: var(--forest); font-size: var(--text-2xs); font-weight: 650; }
.open-compare { width: 100%; display: flex; align-items: center; gap: 12px; margin-bottom: 24px; padding: 17px 20px; border: 1px solid var(--mint-line); border-radius: var(--radius-xl); color: var(--ink); background: var(--mint-soft); text-align: left; cursor: pointer; }
.open-compare > span:first-child { display: inline-flex; padding: 9px; border-radius: var(--radius-lg); color: var(--forest); background: var(--mint); }
.open-compare strong { display: block; font-size: var(--text-xs); }
.open-compare p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); }
.open-compare__action { display: flex; align-items: center; gap: 3px; margin-left: auto; color: var(--forest); font-size: var(--text-2xs); font-weight: 650; }
.history-list-section { border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); overflow: hidden; }
.history-list-heading { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 18px 20px; border-bottom: 1px solid var(--line); }
.history-list-heading > div:first-child { display: flex; align-items: center; gap: 8px; }
.history-list-heading h2 { font-size: var(--text-md); }
.history-list-heading > div:first-child > span { padding: 2px 6px; border-radius: var(--radius-pill); color: var(--muted); background: var(--canvas); font-size: var(--text-2xs); white-space: nowrap; }
.history-filters { display: flex; align-items: center; gap: 8px; }
.history-search { display: flex; align-items: center; gap: 6px; padding: 7px 9px; border: 1px solid var(--line); border-radius: var(--radius-md); color: var(--muted); }
.history-search input { width: 130px; border: 0; outline: 0; background: transparent; font-size: var(--text-xs); }
.select-wrap { position: relative; display: flex; align-items: center; gap: 5px; padding-left: 8px; border: 1px solid var(--line); border-radius: var(--radius-md); color: var(--muted); }
.select-wrap select { max-width: 140px; min-height: 34px; padding: 7px 25px 7px 0; border: 0; outline: 0; appearance: none; color: var(--text-soft); background: transparent; font-size: var(--text-xs); }
.select-wrap > svg:last-child { position: absolute; right: 7px; pointer-events: none; }
.history-notice { margin: 14px 16px 0; width: calc(100% - 32px); }
.history-empty-state { margin: 18px; }
.history-table-wrap { overflow-x: auto; }
.history-table { width: 100%; border-collapse: collapse; text-align: left; }
.history-table th { padding: 12px 16px; color: var(--muted); background: var(--canvas); font-size: var(--text-2xs); font-weight: 550; white-space: nowrap; }
.history-table th:first-child, .history-table td:first-child { padding-left: 20px; }
.history-table td { padding: 17px 16px; border-top: 1px solid var(--line-soft); vertical-align: middle; }
.history-table tbody tr:hover { background: var(--canvas); }
.history-title { display: flex; align-items: flex-start; gap: 10px; min-width: 290px; }
.history-title > span { margin-top: 2px; padding: 4px 5px; border-radius: var(--radius-xs); color: var(--forest); background: var(--mint); font-size: var(--text-2xs); font-weight: 800; }
.history-title > span.is-toefl { color: var(--gold-ink); background: var(--warm-cream); }
.history-title strong { display: block; max-width: 300px; font-size: var(--text-xs); font-weight: 600; }
.history-title p, .history-table td > p { margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); }
.history-title p i { margin-left: 5px; padding: 2px 4px; border-radius: 3px; color: var(--accent-dark); background: var(--accent-soft); font-style: normal; }
.history-title p i.is-deleted { color: var(--success); background: var(--success-soft); }
.cell-regular { font-size: var(--text-xs); font-weight: 550; }
.focus-tag { display: inline-block; padding: 5px 7px; border-radius: var(--radius-sm); color: var(--text-soft); background: var(--canvas); font-size: var(--text-2xs); white-space: nowrap; }
.score-cell { font-size: var(--text-xs); font-weight: 650; white-space: nowrap; }
.status-cell { display: inline-flex; align-items: center; gap: 5px; color: var(--success); font-size: var(--text-2xs); white-space: nowrap; }
.status-cell i { width: 5px; height: 5px; border-radius: 50%; background: var(--success); }
.row-actions { display: flex; align-items: center; gap: 2px; }
.row-action { width: 40px; height: 40px; display: inline-flex; align-items: center; justify-content: center; padding: 0; border: 0; border-radius: var(--radius-md); color: var(--muted); background: transparent; cursor: pointer; }
.row-action:hover:not(:disabled) { color: var(--forest); background: var(--mint); }
.row-action--danger:hover:not(:disabled) { color: var(--danger); background: var(--danger-soft); }
.row-action:disabled { opacity: .5; cursor: not-allowed; }
.history-more { display: flex; justify-content: center; padding: 16px; border-top: 1px solid var(--line-soft); }
.load-more-error { width: 100%; }
.history-footnote { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 18px; color: var(--muted); font-size: var(--text-2xs); text-align: center; line-height: 1.6; }
.delete-dialog { text-align: center; }
.delete-dialog__icon { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: var(--danger-soft); }
.delete-dialog__icon.is-success { color: var(--success); background: var(--success-soft); }
.delete-dialog h2 { margin-top: 16px; font-size: 20px; }
.delete-dialog > p { margin-top: 9px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; overflow-wrap: anywhere; }
.delete-dialog__actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 23px; }
.delete-dialog__actions > :only-child { grid-column: 1 / -1; }
@media (max-width: 1100px) { .history-stats { grid-template-columns: repeat(2, 1fr); } .history-stats__note { grid-column: 1 / -1; border-left: 0 !important; border-top: 1px solid var(--line); } .compare-content { grid-template-columns: 1fr; } .history-list-heading { align-items: flex-start; flex-direction: column; } }
@media (max-width: 650px) {
  .page-heading-row { align-items: flex-start; flex-direction: column; }
  .page-heading-row > .button { display: none; }
  .history-stats { grid-template-columns: 1fr 1fr; }
  .history-stats > div { padding: 16px; }
  .history-stats > div:nth-child(3) { display: none; }
  .history-stats__note { grid-column: 1 / -1; }
  .compare-panel { padding: 20px 16px; }
  .compare-panel__heading > .button { display: none; }
  .compare-attempts { gap: 7px; }
  .attempt { padding: 14px 10px; }
  .attempt > strong { font-size: 27px; }
  .sample-warning { align-items: flex-start; flex-wrap: wrap; }
  .sample-warning a { margin-left: 23px; }
  .open-compare__action { display: none; }
  .history-filters { width: 100%; flex-wrap: wrap; }
  .history-search { width: 100%; box-sizing: border-box; }
  .history-search input { width: 100%; }
  .history-table th:nth-child(2), .history-table td:nth-child(2), .history-table th:nth-child(3), .history-table td:nth-child(3), .history-table th:nth-child(5), .history-table td:nth-child(5) { display: none; }
  .history-title { min-width: 220px; }
  .history-title strong { max-width: 200px; line-height: 1.5; }
  .row-action { width: 44px; height: 44px; }
  .history-footnote { align-items: flex-start; }
  .delete-dialog__actions { grid-template-columns: 1fr; }
}
</style>
