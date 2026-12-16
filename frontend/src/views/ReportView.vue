<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, BookMarked, Check, ChevronDown, ChevronLeft, CircleAlert, Clock3, FileText, Gauge, Info, MessageSquareText, Quote, RotateCcw, ShieldCheck, Sparkles, Star, ThumbsUp, TrendingUp } from '@lucide/vue'
import FeedbackItem from '../components/FeedbackItem.vue'
import { improvements, transcript } from '../data/mock'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const favorites = useFavoritesStore()
const reportId = String(route.params.reportId)
const reportTitle = 'Describe a skill you learned from someone'
const practice = usePracticeStore()
const activity = useActivityStore()
let readingIdleTimer: ReturnType<typeof setTimeout> | undefined
function noteReadingActivity() {
  if (document.hidden) return
  activity.start('report')
  if (readingIdleTimer) clearTimeout(readingIdleTimer)
  readingIdleTimer = setTimeout(() => activity.stop('report'), 60000)
}
onMounted(() => {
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
const showTranscript = ref(false)
const showCitations = ref(false)
const rating = ref(0)
const feedbackSent = ref(false)
const dimensions = [
  { name: 'Fluency & Coherence', zh: '流利度与连贯性', score: '6.0', width: 67, change: '+0.5' },
  { name: 'Lexical Resource', zh: '词汇资源', score: '6.0', width: 67, change: '稳定' },
  { name: 'Grammar Range & Accuracy', zh: '语法范围与准确性', score: '5.5', width: 61, change: '待加强' },
]
function retry(dimension = '流利度与连贯性') {
  practice.startRetry(dimension)
  practice.deviceReady = true
  router.push('/practice/retry-demo')
}
function toggleReportFavorite() {
  favorites.toggleFavorite({ id: `report:${reportId}`, type: 'report', targetId: reportId, title: reportTitle, subtitle: `IELTS · Part 2 · 今天 14:32`, exam: 'IELTS', route: `/report/${reportId}`, createdAt: Date.now() })
}
function toggleStrengthFavorite() {
  const expression = 'Now I can prepare a meal for my family, and that makes me feel proud.'
  favorites.toggleFavorite({ id: `expression:${reportId}:strength`, type: 'expression', targetId: `${reportId}:strength`, title: expression, subtitle: `${reportTitle} · 亮点原话`, exam: 'IELTS', route: `/report/${reportId}`, createdAt: Date.now() })
}
function sendFeedback() {
  if (rating.value) feedbackSent.value = true
}
</script>

<template>
  <div class="report-page page-enter">
    <div class="report-topline"><RouterLink to="/history" class="back-link"><ChevronLeft :size="16" /> 返回练习复盘</RouterLink><span>报告编号 · AS-20261215-014</span></div>
    <section class="report-heading">
      <div><div class="report-badges"><span>IELTS</span><span>Part 2</span><span>严格模式</span><span class="report-complete"><Check :size="12" /> 分析完成</span></div><h1>Describe a skill you learned from someone</h1><p>今天 14:32 完成 · 单题练习报告 · Rubric v1</p></div>
      <div class="report-heading__actions"><button v-if="auth.isLoggedIn" class="button button--secondary" :aria-pressed="favorites.isFavorite('report', reportId)" @click="toggleReportFavorite"><Star :size="16" :fill="favorites.isFavorite('report', reportId) ? 'currentColor' : 'none'" />{{ favorites.isFavorite('report', reportId) ? '已收藏报告' : '收藏报告' }}</button><button class="button button--primary" @click="retry()"><RotateCcw :size="16" /> 开始针对复练</button></div>
    </section>

    <div class="disclaimer"><Info :size="15" /><p><strong>AI 练习反馈，非官方成绩。</strong>以下分数仅为本题练习估计，不代表完整 IELTS 口语分数或官方考试结果。</p></div>

    <section class="summary-card">
      <div class="summary-card__intro"><p class="eyebrow">这次表现</p><h2>表达已经有清楚的骨架，<br />下一步让它更自然、更具体。</h2><p>你能够完整讲完学习技能的经历，也有真实的细节。优先减少重复修正，再让词汇和过去时态更稳定。</p><div class="objective-metrics"><span><Clock3 :size="16" /><strong>1:46</strong><small>作答时长</small></span><span><FileText :size="16" /><strong>214</strong><small>有效词数</small></span><span><Gauge :size="16" /><strong>126</strong><small>WPM 语速</small></span></div></div>
      <div class="dimension-panel"><div class="dimension-panel__heading"><h3>本题维度练习估计</h3><span>0–9 · 0.5 步长</span></div><div v-for="item in dimensions" :key="item.name" class="dimension-row"><div><span>{{ item.zh }}<small>{{ item.name }}</small></span><strong>{{ item.score }}</strong></div><div class="dimension-track"><i :style="{ width: `${item.width}%` }" /></div><p :class="{ 'is-up': item.change.startsWith('+') }">{{ item.change }}</p></div><div class="unassessed"><span>Pronunciation · 发音</span><strong>未评估</strong><p>本次没有声学评估依据，不从文本推断发音分数。</p></div></div>
    </section>

    <section class="strength-card"><span class="strength-card__icon"><ThumbsUp :size="22" /></span><div><p class="eyebrow">这次最值得保留的亮点</p><h2>你用真实细节让经历变得可信</h2><p>“每个周末练习”和“为家人做一顿饭”让回答不再只是笼统描述，而是有具体场景的个人故事。</p><blockquote><Quote :size="15" /> “Now I can prepare a meal for my family, and that makes me feel proud.” <button v-if="auth.isLoggedIn" class="expression-favorite" :aria-pressed="favorites.isFavorite('expression', `${reportId}:strength`)" :aria-label="favorites.isFavorite('expression', `${reportId}:strength`) ? '取消收藏亮点表达' : '收藏亮点表达'" @click="toggleStrengthFavorite"><Star :size="16" :fill="favorites.isFavorite('expression', `${reportId}:strength`) ? 'currentColor' : 'none'" /></button></blockquote></div></section>

    <div class="report-layout">
      <main class="feedback-panel"><div class="feedback-panel__heading"><div><p class="eyebrow">优先改进</p><h2>下一次，只聚焦这 3 件事</h2></div><span>按影响力排序</span></div><FeedbackItem v-for="(item, index) in improvements" :key="item.dimension" :item="item" :index="index" :report-id="reportId" :report-title="reportTitle" /></main>
      <aside class="report-aside">
        <section class="retry-card"><span class="retry-card__icon"><RotateCcw :size="21" /></span><p class="eyebrow">把建议变成肌肉记忆</p><h2>围绕“连贯表达”<br />立即复练一次</h2><p>同一道题、同一个薄弱维度。用 60 秒重讲“困难—行动—变化”，不覆盖本次报告。</p><ul><li><Check :size="13" /> 只保留 3 个关键词提示</li><li><Check :size="13" /> 加入一个具体个人细节</li><li><Check :size="13" /> 完成后查看同维度对比</li></ul><button class="button button--lime button--wide" @click="retry()">开始针对复练 <ArrowRight :size="16" /></button><RouterLink to="/history?compare=1" class="compare-link"><TrendingUp :size="14" /> 先看看前后对比</RouterLink></section>
        <section class="report-details"><button @click="showTranscript = !showTranscript" :aria-expanded="showTranscript"><span><MessageSquareText :size="16" /> 查看本次完整转写</span><ChevronDown :size="16" :class="{ 'is-rotated': showTranscript }" /></button><div v-if="showTranscript" class="transcript-content"><p>{{ transcript }}</p><small>ASR 原始转写 · 未预先修正语法</small></div></section>
        <section class="report-details"><button @click="showCitations = !showCitations" :aria-expanded="showCitations"><span><BookMarked :size="16" /> 教学依据与版本</span><ChevronDown :size="16" :class="{ 'is-rotated': showCitations }" /></button><div v-if="showCitations" class="citation-content"><ol><li>IELTS Speaking Band Descriptors <span>官方评分标准 · v1</span></li><li>IELTS Part 2 答题策略 <span>自建教学文档 · v1</span></li><li>Coaching Playbook <span>自建教学文档 · v1</span></li></ol><p>引用仅来自本次检索白名单，未使用无依据引用。</p></div></section>
        <section class="version-note"><ShieldCheck :size="16" /><p>报告 schema v1 · Prompt v1<br />生成于 2026-12-15 14:34</p></section>
      </aside>
    </div>

    <section class="report-feedback"><div v-if="!feedbackSent"><span><Sparkles :size="20" /></span><div><h3>这份反馈对你有帮助吗？</h3><p>你的评价只用于改进反馈质量。</p></div><div class="rating" role="group" aria-label="为报告评 1 到 5 分"><button v-for="value in 5" :key="value" :aria-label="`${value} 分`" :class="{ 'is-active': rating >= value }" @click="rating = value"><Star :size="20" :fill="rating >= value ? 'currentColor' : 'none'" /></button></div><button class="button button--secondary button--small" :disabled="!rating" @click="sendFeedback">提交评价</button></div><div v-else class="feedback-thanks"><Check :size="20" /><span><strong>谢谢你的评价</strong><p>我们会用它让下一次反馈更有帮助。</p></span></div></section>
    <footer class="report-footer"><CircleAlert :size="14" /> AISpeak爱说提供 AI 练习反馈与训练建议，不承诺或预测官方考试成绩。</footer>
  </div>
</template>

<style scoped>
.report-page { max-width: 1190px; margin: 0 auto; }
.report-topline { display: flex; align-items: center; justify-content: space-between; margin-bottom: 25px; }
.back-link { display: inline-flex; align-items: center; gap: 4px; color: var(--muted); font-size: 10px; }
.report-topline > span { color: var(--muted); font-size: 9px; }
.report-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 25px; margin-bottom: 22px; }
.report-badges { display: flex; align-items: center; gap: 7px; margin-bottom: 13px; }
.report-badges > span { padding: 4px 7px; border: 1px solid var(--line); border-radius: 5px; color: var(--text-soft); background: var(--surface); font-size: 8px; font-weight: 650; }
.report-badges > span:first-child { color: var(--forest); border-color: #c6d9cc; background: var(--mint); font-weight: 800; letter-spacing: .5px; }
.report-badges .report-complete { display: inline-flex; align-items: center; gap: 3px; color: var(--success); border: 0; background: transparent; }
.report-heading h1 { max-width: 750px; font-family: var(--font-editorial); font-size: clamp(27px, 3.2vw, 38px); font-weight: 520; line-height: 1.2; letter-spacing: -.7px; }
.report-heading__actions { display: flex; align-items: center; gap: 9px; flex: 0 0 auto; }
.expression-favorite { display: inline-flex; align-items: center; justify-content: center; margin-left: 6px; padding: 3px; border: 0; color: #8a5a20; background: transparent; vertical-align: middle; cursor: pointer; }
.report-heading > div > p { margin-top: 8px; color: var(--muted); font-size: 10px; }
.disclaimer { display: flex; align-items: flex-start; gap: 8px; margin-bottom: 20px; padding: 11px 14px; border: 1px solid #e6e1c9; border-radius: 9px; color: #756a45; background: #fffdf3; font-size: 9px; line-height: 1.65; }
.disclaimer svg { flex: 0 0 auto; margin-top: 1px; }
.summary-card { display: grid; grid-template-columns: 1fr 1.05fr; overflow: hidden; border: 1px solid var(--line); border-radius: 18px; background: var(--surface); }
.summary-card__intro { padding: 32px; }
.summary-card__intro h2 { margin-top: 9px; font-size: 23px; line-height: 1.5; letter-spacing: -.5px; }
.summary-card__intro > p:not(.eyebrow) { margin-top: 12px; color: var(--text-soft); font-size: 11px; line-height: 1.9; }
.objective-metrics { display: flex; gap: 26px; margin-top: 28px; }
.objective-metrics > span { display: grid; grid-template-columns: auto auto; align-items: center; gap: 0 6px; }
.objective-metrics svg { grid-row: 1 / 3; color: var(--forest-light); }
.objective-metrics strong { font-size: 17px; font-variant-numeric: tabular-nums; }
.objective-metrics small { color: var(--muted); font-size: 8px; }
.dimension-panel { padding: 30px 32px; border-left: 1px solid var(--line); background: #fafbf8; }
.dimension-panel__heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 19px; }
.dimension-panel__heading h3 { font-size: 12px; }
.dimension-panel__heading span { color: var(--muted); font-size: 8px; }
.dimension-row { position: relative; margin-top: 15px; }
.dimension-row > div:first-child { display: flex; align-items: flex-start; justify-content: space-between; }
.dimension-row span { font-size: 10px; font-weight: 600; }
.dimension-row span small { display: block; margin-top: 2px; color: var(--muted); font-size: 7px; font-weight: 400; }
.dimension-row strong { font-size: 17px; font-weight: 650; font-variant-numeric: tabular-nums; }
.dimension-track { height: 5px; margin-top: 8px; border-radius: 8px; background: #e5ebe6; }
.dimension-track i { display: block; height: 100%; border-radius: inherit; background: var(--forest-light); }
.dimension-row > p { position: absolute; right: 37px; bottom: 10px; color: var(--muted); font-size: 8px; }
.dimension-row > p.is-up { color: var(--success); }
.unassessed { display: grid; grid-template-columns: 1fr auto; gap: 4px; margin-top: 19px; padding-top: 15px; border-top: 1px dashed var(--line); }
.unassessed span { color: var(--text-soft); font-size: 9px; }
.unassessed strong { color: var(--muted); font-size: 9px; }
.unassessed p { grid-column: 1 / -1; color: var(--muted); font-size: 8px; line-height: 1.6; }
.strength-card { display: flex; gap: 18px; margin-top: 20px; padding: 26px 30px; border: 1px solid #d7e4d9; border-radius: 16px; background: var(--mint-soft); }
.strength-card__icon { display: inline-flex; align-items: center; justify-content: center; width: 43px; height: 43px; flex: 0 0 auto; border-radius: 12px; color: var(--forest); background: #d6eadb; }
.strength-card h2 { margin-top: 6px; font-size: 17px; }
.strength-card div > p:not(.eyebrow) { margin-top: 8px; color: var(--text-soft); font-size: 11px; line-height: 1.8; }
.strength-card blockquote { display: flex; align-items: flex-start; gap: 6px; margin: 13px 0 0; color: var(--forest); font-family: var(--font-editorial); font-size: 12px; line-height: 1.7; }
.strength-card blockquote svg { flex: 0 0 auto; margin-top: 2px; }
.report-layout { display: grid; grid-template-columns: minmax(0, 1fr) 310px; gap: 22px; margin-top: 25px; }
.feedback-panel { padding: 28px 30px; border: 1px solid var(--line); border-radius: 17px; background: var(--surface); }
.feedback-panel__heading { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 5px; border-bottom: 1px solid var(--line); }
.feedback-panel__heading h2 { margin-top: 6px; font-size: 19px; }
.feedback-panel__heading > span { padding-bottom: 14px; color: var(--muted); font-size: 9px; }
.report-aside { display: flex; flex-direction: column; gap: 12px; }
.retry-card { padding: 25px; border: 1px solid #cfe1d1; border-radius: 17px; color: var(--forest); background: #e5f1e5; }
.retry-card__icon { display: inline-flex; padding: 10px; margin-bottom: 17px; border-radius: 10px; color: var(--forest); background: var(--lime); }
.retry-card .eyebrow { color: var(--forest-light); }
.retry-card h2 { margin-top: 8px; color: var(--forest); font-size: 20px; line-height: 1.5; }
.retry-card > p:not(.eyebrow) { margin-top: 10px; color: var(--text-soft); font-size: 10px; line-height: 1.8; }
.retry-card ul { display: grid; gap: 8px; margin: 18px 0 22px; padding: 16px 0; border-top: 1px solid #c2d8c5; border-bottom: 1px solid #c2d8c5; list-style: none; }
.retry-card li { display: flex; align-items: center; gap: 6px; color: var(--text-soft); font-size: 9px; }
.retry-card li svg { color: var(--success); }
.compare-link { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 13px; color: var(--forest); font-size: 9px; }
.report-details { border: 1px solid var(--line); border-radius: 11px; background: var(--surface); }
.report-details > button { width: 100%; display: flex; align-items: center; justify-content: space-between; padding: 15px; border: 0; color: var(--text-soft); background: transparent; font-size: 10px; cursor: pointer; }
.report-details > button span { display: flex; align-items: center; gap: 7px; }
.report-details > button svg { transition: transform .2s; }
.report-details > button svg.is-rotated { transform: rotate(180deg); }
.transcript-content, .citation-content { padding: 0 15px 15px; }
.transcript-content p { color: var(--text-soft); font-family: var(--font-editorial); font-size: 11px; line-height: 1.8; }
.transcript-content small { display: block; margin-top: 10px; color: var(--muted); font-size: 8px; }
.citation-content ol { margin: 0; padding-left: 16px; }
.citation-content li { margin-top: 8px; color: var(--text-soft); font-size: 9px; line-height: 1.6; }
.citation-content li span { display: block; color: var(--muted); font-size: 8px; }
.citation-content > p { margin-top: 12px; color: var(--muted); font-size: 8px; line-height: 1.6; }
.version-note { display: flex; align-items: flex-start; gap: 7px; padding: 5px; color: var(--muted); }
.version-note p { font-size: 8px; line-height: 1.7; }
.report-feedback { margin-top: 24px; padding: 21px 25px; border: 1px solid var(--line); border-radius: 14px; background: var(--surface); }
.report-feedback > div { display: flex; align-items: center; gap: 13px; }
.report-feedback > div > span:first-child { display: inline-flex; color: var(--accent-dark); }
.report-feedback h3 { font-size: 12px; }
.report-feedback p { margin-top: 4px; color: var(--muted); font-size: 9px; }
.rating { display: flex; gap: 2px; margin-left: auto; }
.rating button { padding: 3px; border: 0; color: #c4cdc7; background: transparent; cursor: pointer; }
.rating button.is-active { color: #e5a645; }
.feedback-thanks { justify-content: center; color: var(--success); }
.feedback-thanks > span { color: var(--ink); }
.report-footer { display: flex; align-items: center; justify-content: center; gap: 5px; margin-top: 28px; color: var(--muted); font-size: 9px; text-align: center; }
@media (max-width: 1050px) { .summary-card { grid-template-columns: 1fr; } .dimension-panel { border-top: 1px solid var(--line); border-left: 0; } .report-layout { grid-template-columns: minmax(0, 1fr) 275px; } }
@media (max-width: 800px) { .report-layout { grid-template-columns: 1fr; } .report-aside { display: grid; grid-template-columns: 1fr 1fr; } .retry-card { grid-row: span 3; } }
@media (max-width: 620px) { .report-heading { align-items: stretch; flex-direction: column; } .report-heading__actions { flex-direction: column; } .report-heading__actions .button { width: 100%; } .report-topline > span { display: none; } .summary-card__intro, .dimension-panel, .feedback-panel { padding: 23px 19px; } .summary-card__intro h2 { font-size: 20px; } .objective-metrics { justify-content: space-between; gap: 10px; } .objective-metrics svg { display: none; } .objective-metrics > span { display: flex; flex-direction: column; align-items: flex-start; } .strength-card { padding: 22px 18px; } .strength-card__icon { display: none; } .report-aside { grid-template-columns: 1fr; } .retry-card { grid-row: auto; } .report-feedback > div { align-items: flex-start; flex-wrap: wrap; } .rating { margin-left: 0; } }
</style>
