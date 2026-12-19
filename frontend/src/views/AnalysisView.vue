<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Check, CircleAlert, Clock3, FileAudio, FileText, LoaderCircle, RefreshCw, ShieldCheck, Sparkles } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import StateNotice from '../components/StateNotice.vue'
import { getPracticeSession, retryAnalysis, type PracticeSession } from '../api/practice'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const sessionId = String(route.params.sessionId)
const session = ref<PracticeSession | null>(null)
const loading = ref(true)
const pollError = ref('')
const readRetrying = ref(false)
const retrying = ref(false)
const retryError = ref('')
let pollTimer: ReturnType<typeof setTimeout> | undefined
let delay = 2000
let disposed = false
let generation = 0
let navigating = false

const steps = [
  { title: '录音提交完成', description: '文件完整性、格式与会话状态检查通过', icon: FileAudio },
  { title: 'worker 正在分析', description: '音频质检、转写、客观指标、教学检索与报告生成', icon: FileText },
  { title: '整理并保存报告', description: '校验原话证据与引用白名单后写入报告', icon: Sparkles },
]
const terminalStatuses = ['failed', 'unscorable', 'cancelled', 'interrupted']
const statusNames: Record<string, string> = {
  ready: '已准备',
  preparing: '准备中',
  recording: '录音中',
  uploading: '上传中',
  submitted: '已提交，等待 worker',
  processing: '分析处理中（异步 worker）',
  completed: '已完成，正在整理报告',
  failed: '分析失败',
  unscorable: '无法可靠评分（unscorable）',
  cancelled: '已取消',
  interrupted: '已中断',
}
const failureNames: Record<string, string> = {
  RetryableUpstreamError: '分析服务暂时繁忙或网络异常，请稍后重试。',
  ValueError: '分析结果未通过证据或引用校验，系统已阻止保存不可靠报告，可以重新分析。',
  TimeoutError: '分析服务响应超时，请稍后重试。',
  empty_transcript: '没有识别到有效英语语音，可能是静音、音量过低或麦克风未采集到声音。',
  '无法解码音频': '上传的录音无法解码为有效音频。',
  '无法确定音频时长': '无法确定录音时长，文件可能已损坏。',
  '有效语音过短': '有效语音过短，无法形成可靠分析。',
  '音量过低，无法可靠分析': '录音音量过低，无法可靠分析。',
}

const kind = computed<'loading' | 'processing' | 'failed' | 'unscorable' | 'cancelled' | 'interrupted' | 'read-error'>(() => {
  if (session.value) {
    if (session.value.status === 'failed') return 'failed'
    if (session.value.status === 'unscorable') return 'unscorable'
    if (session.value.status === 'cancelled') return 'cancelled'
    if (session.value.status === 'interrupted') return 'interrupted'
    if (session.value.status === 'completed' && !session.value.report) return 'read-error'
    return 'processing'
  }
  if (pollError.value) return 'read-error'
  if (loading.value) return 'loading'
  return 'read-error'
})
const currentStep = computed(() => {
  if (!session.value) return 0
  if (session.value.status === 'completed') return steps.length
  if (session.value.status === 'processing' || session.value.status === 'submitted') return 1
  return 0
})
const statusText = computed(() => session.value ? statusNames[session.value.status] ?? session.value.status : '读取中')
const failureText = computed(() => {
  const code = session.value?.failure_code ?? ''
  return failureNames[code] ?? (code ? `失败原因代码：${code}` : '任务暂时失败，可以重新入队或稍后从练习复盘继续。')
})
const readErrorText = computed(() => {
  if (session.value?.status === 'completed' && !session.value.report) return '分析状态显示已完成，但暂时没有返回报告编号；请重试读取或前往练习复盘查看。'
  return pollError.value || '暂时无法读取分析状态。'
})
const heading = computed(() => {
  switch (kind.value) {
    case 'failed': return '这次分析没有顺利完成'
    case 'unscorable': return '这次录音暂时无法可靠分析'
    case 'cancelled': return '本次练习已取消'
    case 'interrupted': return '本次会话已中断'
    case 'read-error': return '暂时无法读取分析状态'
    case 'loading': return '正在读取分析状态'
    default: return '正在把你的表达，变成可执行的反馈'
  }
})
const intro = computed(() => {
  switch (kind.value) {
    case 'failed': return '录音与已确认的转写会保留；重新分析不会重复扣除已完成的分析额度。'
    case 'unscorable': return `${failureText.value} 系统不会把技术问题硬算成 0 分，请检查录音音量与表达后重新练习。`
    case 'cancelled': return '会话在生成报告前被取消，因此没有产生评分；这不代表 0 分。可以返回题库重新练习。'
    case 'interrupted': return '严格模式会话在刷新或中途离开后中断，本次不会生成报告；请返回题库重新开始。'
    case 'read-error': return '会话可能仍在后台处理；请重试读取，不要重复提交录音或重复创建会话。'
    case 'loading': return '正在从服务端读取真实会话状态，不使用虚假的百分比进度。'
    default: return '我们不只找一个分数，更会定位原话、解释原因，并为你准备下一次复练。'
  }
})
const isFailed = computed(() => kind.value === 'failed')
const isUnscorable = computed(() => kind.value === 'unscorable')
const isEnded = computed(() => kind.value === 'unscorable' || kind.value === 'cancelled' || kind.value === 'interrupted')

function schedule(ms: number, token = generation) {
  if (disposed || token !== generation) return
  if (pollTimer) clearTimeout(pollTimer)
  pollTimer = setTimeout(() => {
    pollTimer = undefined
    void poll(token)
  }, ms)
}
function nextDelay() {
  delay = Math.min(10000, Math.round(delay * 1.35))
  return delay
}
function errorText(error: unknown) {
  const message = error instanceof Error && error.message ? error.message : ''
  if (message === 'UNAUTHENTICATED') return '登录状态已失效，请重新登录后查看分析状态。'
  return message || '暂时无法读取分析状态。'
}
async function poll(token = generation) {
  if (disposed || token !== generation) return
  try {
    const next = await getPracticeSession(sessionId)
    if (disposed || token !== generation) return
    session.value = next
    pollError.value = ''
    loading.value = false
    if (next.status === 'completed') {
      if (next.report) {
        if (!navigating) {
          navigating = true
          await router.push(`/report/${next.report.id}`)
        }
        return
      }
      pollError.value = '分析状态为 completed，但暂未返回报告信息。'
      return
    }
    if (terminalStatuses.includes(next.status)) return
    schedule(nextDelay(), token)
  } catch (error) {
    if (disposed || token !== generation) return
    loading.value = false
    pollError.value = errorText(error)
    // Keep polling automatically for transient read errors; stop for unauthenticated.
    if (!pollError.value.includes('登录状态已失效')) {
      schedule(Math.max(5000, nextDelay()), token)
    }
  }
}
async function refreshStatus() {
  if (disposed || readRetrying.value) return
  readRetrying.value = true
  generation += 1
  const token = generation
  if (pollTimer) clearTimeout(pollTimer)
  pollTimer = undefined
  pollError.value = ''
  delay = 2000
  if (!session.value) loading.value = true
  try {
    await poll(token)
  } finally {
    readRetrying.value = false
  }
}
async function retry() {
  if (!session.value || session.value.status !== 'failed' || retrying.value) return
  retrying.value = true
  retryError.value = ''
  try {
    await retryAnalysis(sessionId)
    if (disposed) return
    session.value = { ...session.value, status: 'processing', failure_code: null }
    delay = 2000
    await refreshStatus()
  } catch (error) {
    retryError.value = error instanceof Error && error.message ? error.message : '重新入队失败，请稍后重试。'
  } finally {
    retrying.value = false
  }
}
onMounted(() => { void poll(generation) })
onUnmounted(() => {
  disposed = true
  generation += 1
  if (pollTimer) clearTimeout(pollTimer)
})
</script>

<template>
  <div class="analysis-page">
    <header><BrandLogo /><span class="analysis-demo"><i /> {{ auth.isRealSession ? '真实异步分析' : '本地演示 / 服务未连接' }}</span></header>
    <main>
      <section class="analysis-intro">
        <span class="analysis-symbol"><Sparkles :size="25" /></span>
        <p class="eyebrow">YOUR FEEDBACK IS ON THE WAY</p>
        <h1>{{ heading }}</h1>
        <p>{{ intro }}</p>
      </section>

      <section v-if="kind === 'processing' || kind === 'loading'" class="analysis-card" aria-live="polite">
        <StateNotice v-if="kind === 'loading'" tone="loading" inline title="正在读取分析状态" message="正在从服务端读取真实会话状态，请稍候。" />
        <template v-else>
          <StateNotice v-if="pollError" class="poll-warning" tone="warning" inline role="status" :title="'状态读取暂时失败，正在自动重试'" :message="pollError">
            <template #actions><button type="button" class="button button--secondary button--small" :disabled="readRetrying" @click="refreshStatus"><RefreshCw :size="14" :class="{ spin: readRetrying }" /> 立即重试</button></template>
          </StateNotice>
          <ol class="analysis-steps">
            <li v-for="(step, index) in steps" :key="step.title" class="analysis-step" :class="{ 'is-active': currentStep === index, 'is-done': currentStep > index }" :aria-current="currentStep === index ? 'step' : undefined">
              <div class="analysis-step__rail"><span><Check v-if="currentStep > index" :size="16" /><LoaderCircle v-else-if="currentStep === index" :size="17" class="spin" /><component :is="step.icon" v-else :size="16" /></span><i v-if="index < steps.length - 1" /></div>
              <div><strong>{{ step.title }}</strong><p>{{ step.description }}</p></div>
              <small>{{ currentStep > index ? '已完成' : currentStep === index ? '进行中' : '等待中' }}</small>
            </li>
          </ol>
          <div class="analysis-status">
            <span role="status"><i /> 当前状态：{{ statusText }}</span>
            <p>这里只展示数据库中的真实会话状态，不使用虚假的百分比进度；报告生成后可离开本页，结果会保存在练习复盘中。</p>
          </div>
        </template>
      </section>

      <section v-else-if="isEnded" class="failure-card" role="alert">
        <Clock3 v-if="kind !== 'unscorable'" :size="28" /><CircleAlert v-else :size="28" />
        <h2>{{ kind === 'unscorable' ? '当前为 unscorable' : kind === 'cancelled' ? '练习已取消' : '严格模式会话已中断' }}</h2>
        <p>{{ isUnscorable ? failureText : intro }}</p>
        <div class="failure-actions">
          <RouterLink class="button button--primary" to="/questions">返回题库重新练习 <ArrowRight :size="15" /></RouterLink>
          <RouterLink class="button button--secondary" to="/history">查看练习复盘</RouterLink>
        </div>
      </section>

      <section v-else-if="isFailed" class="failure-card" role="alert">
        <CircleAlert :size="28" />
        <h2>分析服务暂时不可用</h2>
        <p>{{ failureText }}</p>
        <StateNotice v-if="retryError" class="retry-error" tone="danger" inline role="alert" :message="retryError" />
        <div class="failure-actions">
          <button type="button" class="button button--primary" :disabled="retrying" @click="retry"><LoaderCircle v-if="retrying" :size="16" class="spin" /><RefreshCw v-else :size="16" /> {{ retrying ? '正在重新入队…' : '重新分析' }}</button>
          <RouterLink class="button button--secondary" to="/history">查看练习复盘</RouterLink>
        </div>
      </section>

      <section v-else class="failure-card failure-card--read" role="alert">
        <CircleAlert :size="28" />
        <h2>读取分析状态失败</h2>
        <p>{{ readErrorText }}</p>
        <div class="failure-actions">
          <button type="button" class="button button--primary" :disabled="readRetrying" @click="refreshStatus"><LoaderCircle v-if="readRetrying" :size="16" class="spin" /><RefreshCw v-else :size="16" /> {{ readRetrying ? '正在重新读取…' : '重试读取' }}</button>
          <RouterLink class="button button--secondary" to="/history">查看练习复盘</RouterLink>
          <RouterLink class="button button--secondary" to="/questions">返回题库</RouterLink>
        </div>
      </section>

      <div class="leave-note"><ShieldCheck :size="19" /><div><strong>可以先去忙别的</strong><p>报告完成后会保留在“练习复盘”中，无需停留在当前页面。</p><RouterLink to="/history">查看练习复盘 <ArrowRight :size="14" /></RouterLink></div></div>
    </main>
    <footer>AISpeak爱说 · AI 练习反馈，非官方成绩</footer>
  </div>
</template>

<style scoped>
.analysis-page { min-height: 100vh; display: flex; flex-direction: column; background: var(--canvas); }
.analysis-page > header { height: 74px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(22px, 5vw, 64px); border-bottom: 1px solid var(--line); }
.analysis-demo { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: var(--text-2xs); }
.analysis-demo i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); }
.analysis-page main { width: min(100% - 40px, 690px); flex: 1; margin: 0 auto; padding: 48px 0 35px; }
.analysis-intro { text-align: center; }
.analysis-symbol { display: inline-flex; padding: 16px; margin-bottom: 20px; border: 1px solid var(--mint-line); border-radius: var(--radius-2xl); color: var(--forest); background: var(--mint-soft); transform: rotate(-4deg); }
.analysis-intro h1 { max-width: 570px; margin: 10px auto 0; font-size: clamp(25px, 4vw, 34px); line-height: 1.35; letter-spacing: -.9px; }
.analysis-intro > p:last-child { max-width: 550px; margin: 12px auto 0; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; }
.analysis-card { margin-top: 32px; padding: 27px 29px 0; border: 1px solid var(--line); border-radius: var(--radius-3xl); background: var(--surface); box-shadow: 0 14px 45px rgba(27, 60, 48, .05); }
.analysis-card > .state-notice { margin-bottom: 18px; }
.poll-warning { margin-bottom: 16px; }
.analysis-steps { margin: 0; padding: 0; list-style: none; }
.analysis-step { display: grid; grid-template-columns: 33px 1fr auto; gap: 12px; min-height: 68px; color: var(--muted); }
.analysis-step__rail { display: flex; flex-direction: column; align-items: center; }
.analysis-step__rail > span { width: 29px; height: 29px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; border: 1px solid var(--line); border-radius: 50%; background: var(--canvas); }
.analysis-step__rail > i { width: 1px; flex: 1; min-height: 30px; background: var(--line); }
.analysis-step strong { display: block; padding-top: 4px; font-size: var(--text-xs); font-weight: 550; }
.analysis-step p { margin-top: 4px; font-size: var(--text-2xs); line-height: 1.6; }
.analysis-step > small { padding-top: 6px; font-size: var(--text-2xs); }
.analysis-step.is-active { color: var(--forest); }
.analysis-step.is-active .analysis-step__rail > span { border-color: var(--mint-line-strong); color: var(--forest); background: var(--mint); box-shadow: 0 0 0 4px var(--mint-soft); }
.analysis-step.is-active strong { font-weight: 700; }
.analysis-step.is-active > small { color: var(--forest-light); }
.analysis-step.is-done { color: var(--text-soft); }
.analysis-step.is-done .analysis-step__rail > span { color: var(--on-dark); border-color: var(--forest-light); background: var(--forest-light); }
.analysis-step.is-done .analysis-step__rail > i { background: #a9c7b6; }
.analysis-status { margin: 7px -29px 0; padding: 16px 29px; border-top: 1px solid var(--line); border-radius: 0 0 var(--radius-3xl) var(--radius-3xl); background: var(--canvas); }
.analysis-status > span { display: flex; align-items: center; gap: 6px; color: var(--forest); font-size: var(--text-xs); font-weight: 650; }
.analysis-status > span i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); animation: pulse 1.5s infinite; }
.analysis-status p { margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.leave-note { display: flex; gap: 11px; margin-top: 18px; padding: 18px 20px; border-radius: var(--radius-xl); background: var(--mint-soft); }
.leave-note > svg { flex: 0 0 auto; color: var(--forest-light); }
.leave-note strong { display: block; font-size: var(--text-xs); }
.leave-note p { margin-top: 4px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.65; }
.leave-note a { display: inline-flex; align-items: center; gap: 4px; margin-top: 9px; color: var(--forest); font-size: var(--text-2xs); font-weight: 650; }
.failure-card { margin-top: 32px; padding: 35px; border: 1px solid var(--danger-line); border-radius: var(--radius-3xl); background: var(--danger-soft-2); text-align: center; }
.failure-card--read { border-color: var(--warning-line); background: var(--surface-warm-soft); }
.failure-card > svg { color: var(--danger); }
.failure-card h2 { margin-top: 13px; font-size: 18px; }
.failure-card > p { max-width: 480px; margin: 9px auto 20px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; overflow-wrap: anywhere; }
.failure-actions { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; }
.retry-error { max-width: 480px; margin: 0 auto 16px; text-align: left; }
.analysis-page > footer { padding: 20px; color: var(--muted); font-size: var(--text-2xs); text-align: center; }
@keyframes pulse { 50% { opacity: .35; } }
@media (max-width: 560px) {
  .analysis-page main { padding-top: 32px; }
  .analysis-card { padding: 22px 18px 0; }
  .analysis-status { margin-left: -18px; margin-right: -18px; padding-left: 18px; padding-right: 18px; }
  .analysis-step { grid-template-columns: 31px 1fr; }
  .analysis-step > small { display: none; }
  .failure-card { padding: 26px 18px; }
  .failure-actions .button { width: 100%; }
}
@media (prefers-reduced-motion: reduce) { .analysis-status > span i { animation: none; } }
</style>
