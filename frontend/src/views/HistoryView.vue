<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowRight, BarChart3, Check, ChevronDown, ChevronRight, CircleAlert, Clock3, FileText, Filter, RotateCcw, Search, TrendingUp } from '@lucide/vue'
import { history } from '../data/mock'
import { useAuthStore } from '../stores/auth'
import { fetchReports, type PracticeReportListItem } from '../api/practice'
import type { HistoryItem } from '../types'

const route = useRoute()
const auth = useAuthStore()
const exam = ref('全部考试')
const task = ref('全部题型')
const search = ref('')
const showCompare = ref(route.query.compare === '1')
const items = ref<HistoryItem[]>(history)
const loading = ref(false)
const loadError = ref('')
const taskNames: Record<string, string> = { ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3', listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview' }
const dimensionNames: Record<string, string> = { fluency_coherence: '流利度与连贯性', lexical_resource: '词汇资源', grammatical_range_accuracy: '语法范围与准确性', pronunciation: '发音' }

function formatDuration(milliseconds: number) {
  const seconds = Math.max(0, Math.round(milliseconds / 1000))
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}
function mapReport(item: PracticeReportListItem): HistoryItem {
  const created = new Date(item.created_at)
  const firstImprovement = item.improvements[0]
  return {
    id: item.id,
    exam: item.exam.toUpperCase() as HistoryItem['exam'],
    task: taskNames[item.task_type] ?? item.task_type,
    title: item.title,
    date: created.toLocaleDateString('zh-CN'),
    time: created.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false }),
    mode: item.mode,
    duration: formatDuration(item.metrics.duration_ms),
    wpm: item.metrics.wpm ?? 0,
    focus: dimensionNames[firstImprovement?.dimension ?? ''] ?? '综合表达',
    score: item.raw_score_estimate == null ? '未评分' : String(item.raw_score_estimate),
    status: '已完成',
    retry: Boolean(item.retry_of_session_id),
  }
}
const completedCount = computed(() => auth.isRealSession ? items.value.length : 12)
const retryCount = computed(() => auth.isRealSession ? items.value.filter((item) => item.retry).length : 5)
const monthDurationMs = ref(0)
const monthMinutes = computed(() => auth.isRealSession ? Math.round(monthDurationMs.value / 60000) : 48)
const filtered = computed(() => items.value.filter((item) => {
  const keyword = search.value.trim().toLowerCase()
  return (exam.value === '全部考试' || item.exam === exam.value)
    && (task.value === '全部题型' || item.task === task.value)
    && (!keyword || item.title.toLowerCase().includes(keyword))
}))
onMounted(async () => {
  if (!auth.isRealSession) return
  loading.value = true
  loadError.value = ''
  try {
    const response = await fetchReports()
    const now = new Date()
    monthDurationMs.value = response.reports.filter((item) => {
      const created = new Date(item.created_at)
      return created.getFullYear() === now.getFullYear() && created.getMonth() === now.getMonth()
    }).reduce((total, item) => total + item.metrics.duration_ms, 0)
    items.value = response.reports.map(mapReport)
  } catch {
    items.value = []
    loadError.value = '真实历史读取失败，未使用演示数据替代。'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="history-page page-enter">
    <section class="page-heading-row"><div><p class="eyebrow">YOUR PRACTICE JOURNEY · {{ auth.isRealSession ? '真实记录 · Supabase' : '演示记录 · 本地数据' }}</p><h1>练习复盘</h1><p class="page-subtitle">回到任意报告，或比较同题型、同维度的前后变化。</p></div><RouterLink to="/questions" class="button button--primary">开始新练习 <ArrowRight :size="16" /></RouterLink></section>

    <section class="history-stats"><div><span class="stat-icon"><FileText :size="19" /></span><p>累计完成<strong>{{ completedCount }}<small>次练习</small></strong></p></div><div><span class="stat-icon stat-icon--orange"><RotateCcw :size="19" /></span><p>完成改进闭环<strong>{{ retryCount }}<small>次复练</small></strong></p></div><div><span class="stat-icon stat-icon--lime"><Clock3 :size="19" /></span><p>本月开口时长<strong>{{ monthMinutes }}<small>分钟</small></strong></p></div><div class="history-stats__note"><TrendingUp :size="18" /><p>{{ auth.isRealSession ? '来自真实报告记录' : '本周比上周多练习 1 次' }}<small>{{ auth.isRealSession ? '不按演示数据推断趋势' : '持续，比单次完美更重要' }}</small></p></div></section>

    <section v-if="showCompare && !auth.isRealSession" class="compare-panel">
      <div class="compare-panel__heading"><div><p class="eyebrow">针对复练对比</p><h2>流利度与连贯性，有哪些具体变化？</h2><p>Describe a skill you learned from someone · IELTS Part 2</p></div><button class="button button--secondary button--small" @click="showCompare = false">收起对比 <ChevronDown :size="15" /></button></div>
      <div class="compare-version"><Check :size="13" /> 同题型 · 同维度 · 同一 Rubric v1 <span>2 次有效样本</span></div>
      <div class="compare-content">
        <div class="compare-attempts"><div class="attempt attempt--before"><p>上一次 · 12月13日</p><span>流利度与连贯性</span><strong>5.5</strong><small>113 WPM · 6 次明显停顿</small></div><ArrowRight :size="23" class="compare-arrow" /><div class="attempt attempt--after"><p>本次 · 今天</p><span>流利度与连贯性</span><strong>6.0 <small>+0.5</small></strong><small>126 WPM · 3 次明显停顿</small></div></div>
        <div class="compare-observations"><h3>这次发生了什么</h3><ul><li><Check :size="14" /><span>故事线更完整，转折前少了重复修正。</span></li><li><Check :size="14" /><span>语速更接近自然表达，没有明显赶句。</span></li><li><CircleAlert :size="14" /><span>过去时态仍有 2 处不一致，建议继续复练。</span></li></ul></div>
      </div>
      <div class="sample-warning"><CircleAlert :size="15" /><p><strong>样本不足，不判断长期趋势。</strong>这里只比较这两次同版本练习，变化不等于官方提分，也不能据此推断未来表现。</p><RouterLink to="/report/demo-report">查看本次报告 <ChevronRight :size="14" /></RouterLink></div>
    </section>
    <button v-else-if="!auth.isRealSession" class="open-compare" @click="showCompare = true"><span><BarChart3 :size="19" /></span><div><strong>你有一组新的复练对比</strong><p>查看“流利度与连贯性”在两次同版本练习中的具体变化</p></div><span class="open-compare__action">查看对比 <ChevronRight :size="15" /></span></button>

    <section class="history-list-section">
      <div class="history-list-heading"><div><h2>全部练习记录</h2><span>{{ filtered.length }} 条</span></div><div class="history-filters"><label class="history-search"><Search :size="15" /><input v-model="search" type="search" placeholder="搜索练习" aria-label="搜索练习复盘" /></label><label class="select-wrap"><Filter :size="14" /><select v-model="exam" aria-label="按考试筛选"><option>全部考试</option><option>IELTS</option><option>TOEFL</option></select><ChevronDown :size="13" /></label><label class="select-wrap"><select v-model="task" aria-label="按题型筛选"><option>全部题型</option><option>Part 1</option><option>Part 2</option><option>Part 3</option><option>Take an Interview</option></select><ChevronDown :size="13" /></label></div></div>
      <div v-if="loading" class="history-empty"><h3>正在读取真实练习记录…</h3><p>不会用演示历史替代真实数据。</p></div>
      <div v-else-if="loadError" class="history-empty" role="alert"><CircleAlert :size="24" /><h3>暂时无法读取真实记录</h3><p>{{ loadError }}</p></div>
      <div v-else-if="filtered.length" class="history-table-wrap"><table class="history-table"><thead><tr><th>练习内容</th><th>模式与时长</th><th>重点维度</th><th>练习估计</th><th>状态</th><th><span class="sr-only">操作</span></th></tr></thead><tbody><tr v-for="item in filtered" :key="item.id"><td><div class="history-title"><span :class="{ 'is-toefl': item.exam === 'TOEFL' }">{{ item.exam }}</span><div><strong>{{ item.title }}</strong><p>{{ item.task }} · {{ item.date }} {{ item.time }} <i v-if="item.retry">针对复练</i></p></div></div></td><td><strong class="cell-regular">{{ item.mode === 'strict' ? '严格模式' : '引导模式' }}</strong><p>{{ item.duration }} · {{ item.wpm }} WPM</p></td><td><span class="focus-tag">{{ item.focus }}</span></td><td><strong class="score-cell">{{ item.score }}</strong></td><td><span class="status-cell"><i />{{ item.status }}</span></td><td><RouterLink :to="`/report/${item.id}`" class="row-action" :aria-label="`查看报告：${item.title}`"><ChevronRight :size="17" /></RouterLink></td></tr></tbody></table></div>
      <div v-else class="history-empty"><Search :size="24" /><h3>没有找到相关记录</h3><p>换一个关键词或清除筛选再试试。</p><button class="button button--secondary button--small" @click="exam = '全部考试'; task = '全部题型'; search = ''">清除筛选</button></div>
    </section>
    <p class="history-footnote"><CircleAlert :size="13" /> 趋势只在同题型、同维度、同评分版本下比较；样本不足时不会给出提升结论。</p>
  </div>
</template>

<style scoped>
.page-heading-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; margin-bottom: 28px; }
.page-heading-row h1 { margin-top: 8px; font-size: clamp(28px, 3vw, 38px); letter-spacing: -1px; }
.page-subtitle { margin-top: 9px; color: var(--text-soft); font-size: 12px; }
.history-stats { display: grid; grid-template-columns: repeat(3, 1fr) 1.25fr; margin-bottom: 24px; border: 1px solid var(--line); border-radius: 15px; background: var(--surface); }
.history-stats > div { display: flex; align-items: center; gap: 12px; padding: 20px; }
.history-stats > div + div { border-left: 1px solid var(--line); }
.stat-icon { display: inline-flex; padding: 10px; border-radius: 10px; color: var(--forest); background: var(--mint); }
.stat-icon--orange { color: var(--accent-dark); background: var(--accent-soft); }
.stat-icon--lime { color: #617329; background: #eff3dc; }
.history-stats p { color: var(--muted); font-size: 9px; }
.history-stats strong { display: flex; align-items: baseline; gap: 5px; margin-top: 4px; color: var(--ink); font-size: 23px; font-variant-numeric: tabular-nums; }
.history-stats strong small { color: var(--text-soft); font-size: 9px; font-weight: 500; }
.history-stats__note { color: var(--forest); background: var(--mint-soft); border-radius: 0 15px 15px 0; }
.history-stats__note p { color: var(--forest); font-size: 10px; font-weight: 650; }
.history-stats__note small { display: block; margin-top: 5px; color: var(--muted); font-size: 8px; font-weight: 400; }
.compare-panel { margin-bottom: 24px; padding: 27px; border: 1px solid #cdddcf; border-radius: 17px; background: var(--surface); }
.compare-panel__heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; }
.compare-panel__heading h2 { margin-top: 6px; font-size: 19px; }
.compare-panel__heading > div > p:last-child { margin-top: 6px; color: var(--muted); font-size: 9px; }
.compare-version { display: flex; align-items: center; gap: 5px; margin-top: 18px; padding: 9px 11px; border-radius: 7px; color: var(--forest-light); background: var(--mint-soft); font-size: 9px; }
.compare-version span { margin-left: auto; color: var(--muted); }
.compare-content { display: grid; grid-template-columns: 1.1fr 1fr; gap: 28px; margin-top: 23px; }
.compare-attempts { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 16px; }
.attempt { padding: 19px; border: 1px solid var(--line); border-radius: 12px; background: var(--canvas); }
.attempt > p { color: var(--muted); font-size: 8px; }
.attempt > span { display: block; margin-top: 13px; color: var(--text-soft); font-size: 9px; }
.attempt > strong { display: block; margin-top: 4px; font-size: 32px; font-weight: 600; }
.attempt > strong small { color: var(--success); font-size: 11px; }
.attempt > small { display: block; margin-top: 7px; color: var(--muted); font-size: 8px; }
.attempt--after { border-color: #bfd6c5; background: var(--mint-soft); }
.compare-arrow { color: var(--muted); }
.compare-observations { padding: 4px 0; }
.compare-observations h3 { font-size: 11px; }
.compare-observations ul { display: grid; gap: 11px; margin: 14px 0 0; padding: 0; list-style: none; }
.compare-observations li { display: flex; align-items: flex-start; gap: 7px; color: var(--text-soft); font-size: 9px; line-height: 1.65; }
.compare-observations li svg { flex: 0 0 auto; margin-top: 1px; color: var(--success); }
.compare-observations li:last-child svg { color: #ad8a47; }
.sample-warning { display: flex; align-items: center; gap: 8px; margin-top: 22px; padding-top: 16px; border-top: 1px solid var(--line); }
.sample-warning > svg { flex: 0 0 auto; color: #a08750; }
.sample-warning p { color: var(--muted); font-size: 8px; line-height: 1.7; }
.sample-warning p strong { color: var(--text-soft); }
.sample-warning a { display: inline-flex; align-items: center; gap: 2px; flex: 0 0 auto; margin-left: auto; color: var(--forest); font-size: 9px; font-weight: 650; }
.open-compare { width: 100%; display: flex; align-items: center; gap: 12px; margin-bottom: 24px; padding: 17px 20px; border: 1px solid #cdddcf; border-radius: 13px; color: var(--ink); background: var(--mint-soft); text-align: left; cursor: pointer; }
.open-compare > span:first-child { display: inline-flex; padding: 9px; border-radius: 9px; color: var(--forest); background: #d9e9dc; }
.open-compare strong { display: block; font-size: 11px; }
.open-compare p { margin-top: 4px; color: var(--muted); font-size: 9px; }
.open-compare__action { display: flex; align-items: center; gap: 3px; margin-left: auto; color: var(--forest); font-size: 10px; font-weight: 650; }
.history-list-section { border: 1px solid var(--line); border-radius: 15px; background: var(--surface); }
.history-list-heading { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 18px 20px; border-bottom: 1px solid var(--line); }
.history-list-heading > div:first-child { display: flex; align-items: center; gap: 8px; }
.history-list-heading h2 { font-size: 14px; }
.history-list-heading > div:first-child > span { padding: 2px 6px; border-radius: 99px; color: var(--muted); background: var(--canvas); font-size: 8px; }
.history-filters { display: flex; align-items: center; gap: 8px; }
.history-search { display: flex; align-items: center; gap: 6px; padding: 7px 9px; border: 1px solid var(--line); border-radius: 7px; color: var(--muted); }
.history-search input { width: 130px; border: 0; outline: 0; background: transparent; font-size: 9px; }
.select-wrap { position: relative; display: flex; align-items: center; gap: 5px; padding-left: 8px; border: 1px solid var(--line); border-radius: 7px; color: var(--muted); }
.select-wrap select { max-width: 125px; padding: 7px 25px 7px 0; border: 0; outline: 0; appearance: none; color: var(--text-soft); background: transparent; font-size: 9px; }
.select-wrap > svg:last-child { position: absolute; right: 7px; pointer-events: none; }
.history-table-wrap { overflow-x: auto; }
.history-table { width: 100%; border-collapse: collapse; text-align: left; }
.history-table th { padding: 12px 16px; color: var(--muted); background: var(--canvas); font-size: 8px; font-weight: 550; }
.history-table th:first-child, .history-table td:first-child { padding-left: 20px; }
.history-table td { padding: 17px 16px; border-top: 1px solid var(--line-soft); vertical-align: middle; }
.history-table tbody tr:hover { background: var(--canvas); }
.history-title { display: flex; align-items: flex-start; gap: 10px; min-width: 290px; }
.history-title > span { margin-top: 2px; padding: 4px 5px; border-radius: 4px; color: var(--forest); background: var(--mint); font-size: 7px; font-weight: 800; }
.history-title > span.is-toefl { color: #6d5b29; background: #f2ecd9; }
.history-title strong { display: block; max-width: 300px; font-size: 10px; font-weight: 600; }
.history-title p, .history-table td > p { margin-top: 5px; color: var(--muted); font-size: 8px; }
.history-title p i { margin-left: 5px; padding: 2px 4px; border-radius: 3px; color: var(--accent-dark); background: var(--accent-soft); font-style: normal; }
.cell-regular { font-size: 9px; font-weight: 550; }
.focus-tag { display: inline-block; padding: 5px 7px; border-radius: 5px; color: var(--text-soft); background: var(--canvas); font-size: 8px; white-space: nowrap; }
.score-cell { font-size: 10px; font-weight: 650; white-space: nowrap; }
.status-cell { display: inline-flex; align-items: center; gap: 5px; color: var(--success); font-size: 8px; white-space: nowrap; }
.status-cell i { width: 5px; height: 5px; border-radius: 50%; background: var(--success); }
.row-action { display: inline-flex; padding: 6px; border-radius: 6px; color: var(--muted); }
.row-action:hover { color: var(--forest); background: var(--mint); }
.history-empty { padding: 50px 20px; color: var(--muted); text-align: center; }
.history-empty h3 { margin-top: 12px; color: var(--ink); font-size: 14px; }
.history-empty p { margin: 7px 0 17px; font-size: 10px; }
.history-footnote { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 18px; color: var(--muted); font-size: 8px; }
@media (max-width: 1100px) { .history-stats { grid-template-columns: repeat(3, 1fr); } .history-stats__note { display: none !important; } .compare-content { grid-template-columns: 1fr; } .history-list-heading { align-items: flex-start; flex-direction: column; } }
@media (max-width: 650px) { .page-heading-row > .button { display: none; } .history-stats { grid-template-columns: 1fr 1fr; } .history-stats > div { padding: 16px; } .history-stats > div:nth-child(3) { display: none; } .history-stats > div:nth-child(3) { border-left: 0; } .compare-panel { padding: 20px 16px; } .compare-panel__heading > .button { display: none; } .compare-attempts { gap: 7px; } .attempt { padding: 14px 10px; } .attempt > strong { font-size: 27px; } .sample-warning { align-items: flex-start; flex-wrap: wrap; } .sample-warning a { margin-left: 23px; } .open-compare__action { display: none; } .history-filters { width: 100%; flex-wrap: wrap; } .history-search { width: 100%; box-sizing: border-box; } .history-search input { width: 100%; } .history-table th:nth-child(2), .history-table td:nth-child(2), .history-table th:nth-child(3), .history-table td:nth-child(3), .history-table th:nth-child(5), .history-table td:nth-child(5) { display: none; } .history-title { min-width: 230px; } .history-title strong { max-width: 220px; line-height: 1.5; } .history-footnote { align-items: flex-start; line-height: 1.6; } }
</style>
