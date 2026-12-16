<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, BookOpenCheck, Check, CircleAlert, Clock3, FileAudio, FileText, LoaderCircle, RefreshCw, ShieldCheck, Sparkles } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import { getPracticeSession, retryAnalysis, type PracticeSession } from '../api/practice'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const sessionId = String(route.params.sessionId)
const session = ref<PracticeSession | null>(null)
const loadError = ref('')
const retrying = ref(false)
let pollTimer: ReturnType<typeof setTimeout> | undefined
let delay = 2000
const steps = [
  { title: '录音提交完成', description: '文件完整性与格式检查通过', icon: FileAudio },
  { title: 'worker 正在处理', description: '按真实任务执行转写、指标、检索与分析', icon: FileText },
  { title: '计算客观表现指标', description: '分析时长、有效词数、语速与停顿', icon: Clock3 },
  { title: '生成有依据的反馈', description: '结合评分标准与教学依据提炼建议', icon: BookOpenCheck },
  { title: '整理你的练习报告', description: '校验原话证据与引用来源', icon: Sparkles },
]
const currentStep = computed(() => {
  if (!session.value) return 0
  if (session.value.status === 'completed') return steps.length - 1
  if (session.value.status === 'processing') return 1
  return 0
})
const statusText = computed(() => session.value ? session.value.status : 'submitted')
const failed = computed(() => session.value?.status === 'failed' || Boolean(loadError.value))
const unscorable = computed(() => session.value?.status === 'unscorable' || session.value?.status === 'cancelled')

async function poll() {
  try {
    session.value = await getPracticeSession(sessionId)
    loadError.value = ''
    if (session.value.status === 'completed' && session.value.report) {
      await router.push(`/report/${session.value.report.id}`)
      return
    }
    if (failed.value || unscorable.value) return
    delay = Math.min(10000, Math.round(delay * 1.35))
    pollTimer = setTimeout(poll, delay)
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : '暂时无法读取分析状态。'
  }
}
async function retry() {
  retrying.value = true
  loadError.value = ''
  try {
    await retryAnalysis(sessionId)
    delay = 2000
    void poll()
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : '重新入队失败，请稍后重试。'
  } finally {
    retrying.value = false
  }
}
onMounted(poll)
onUnmounted(() => { if (pollTimer) clearTimeout(pollTimer) })
</script>

<template>
  <div class="analysis-page">
    <header><BrandLogo /><span class="analysis-demo"><i /> {{ auth.isRealSession ? '真实异步分析' : '演示分析流程' }}</span></header>
    <main>
      <section class="analysis-intro"><span class="analysis-symbol"><Sparkles :size="25" /></span><p class="eyebrow">YOUR FEEDBACK IS ON THE WAY</p><h1>{{ failed ? '这次分析没有顺利完成' : unscorable ? '这次录音暂时无法可靠分析' : '正在把你的表达，变成可执行的反馈' }}</h1><p>{{ failed ? '录音和已确认的转写都已保留，重新分析不会重复扣除额度。' : unscorable ? '请检查录音时长、音量和英语表达，再重新录制。系统不会把技术问题硬算成 0 分。' : '我们不只找一个分数，更会定位原话、解释原因，并为你准备下一次复练。' }}</p></section>

      <section v-if="!failed && !unscorable" class="analysis-card">
        <div class="analysis-steps">
          <div v-for="(step, index) in steps" :key="step.title" class="analysis-step" :class="{ 'is-active': currentStep === index, 'is-done': currentStep > index }">
            <div class="analysis-step__rail"><span><Check v-if="currentStep > index" :size="16" /><LoaderCircle v-else-if="currentStep === index" :size="17" class="spin" /><component :is="step.icon" v-else :size="16" /></span><i v-if="index < steps.length - 1" /></div>
            <div><strong>{{ step.title }}</strong><p>{{ step.description }}</p></div>
            <small>{{ currentStep > index ? '已完成' : currentStep === index ? '进行中' : '等待中' }}</small>
          </div>
        </div>
        <div class="analysis-status"><span><i /> 当前状态：{{ statusText }}</span><p>这里只展示数据库中的真实会话状态，不使用虚假的百分比进度。</p></div>
      </section>

      <section v-else-if="unscorable" class="failure-card" role="alert"><CircleAlert :size="28" /><h2>当前为 unscorable</h2><p>请重新录制更清楚、更长一些的英语回答，或返回题库重新选择任务。</p><RouterLink class="button button--primary" to="/questions">返回题库 <ArrowRight :size="15" /></RouterLink></section>
      <section v-else class="failure-card" role="alert"><CircleAlert :size="28" /><h2>分析服务暂时不可用</h2><p>{{ loadError || session?.failure_code || '任务暂时失败。你可以一键重新入队，或稍后从练习复盘继续。' }}</p><button class="button button--primary" :disabled="retrying" @click="retry"><RefreshCw :size="16" /> {{ retrying ? '正在重新入队…' : '重新分析' }}</button></section>

      <div class="leave-note"><ShieldCheck :size="19" /><div><strong>可以先去忙别的</strong><p>报告完成后会保留在“练习复盘”中，无需停留在当前页面。</p><RouterLink to="/history">查看练习复盘 <ArrowRight :size="14" /></RouterLink></div></div>
    </main>
    <footer>AISpeak爱说 · AI 练习反馈，非官方成绩</footer>
  </div>
</template>

<style scoped>
.analysis-page { min-height: 100vh; display: flex; flex-direction: column; background: var(--canvas); }
.analysis-page > header { height: 74px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(22px, 5vw, 64px); border-bottom: 1px solid var(--line); }
.analysis-demo { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: 10px; }
.analysis-demo i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); }
.analysis-page main { width: min(100% - 40px, 690px); flex: 1; margin: 0 auto; padding: 48px 0 35px; }
.analysis-intro { text-align: center; }
.analysis-symbol { display: inline-flex; padding: 16px; margin-bottom: 20px; border: 1px solid #d6e2b6; border-radius: 15px; color: var(--forest); background: #edf4d7; transform: rotate(-4deg); }
.analysis-intro h1 { max-width: 570px; margin: 10px auto 0; font-size: clamp(25px, 4vw, 34px); line-height: 1.35; letter-spacing: -.9px; }
.analysis-intro > p:last-child { max-width: 530px; margin: 12px auto 0; color: var(--text-soft); font-size: 12px; line-height: 1.8; }
.analysis-card { margin-top: 32px; padding: 27px 29px 0; border: 1px solid var(--line); border-radius: 18px; background: var(--surface); box-shadow: 0 14px 45px rgba(27,60,48,.05); }
.analysis-step { display: grid; grid-template-columns: 33px 1fr auto; gap: 12px; min-height: 68px; color: var(--muted); }
.analysis-step__rail { display: flex; flex-direction: column; align-items: center; }
.analysis-step__rail > span { width: 29px; height: 29px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; border: 1px solid var(--line); border-radius: 50%; background: var(--canvas); }
.analysis-step__rail > i { width: 1px; flex: 1; min-height: 30px; background: var(--line); }
.analysis-step strong { display: block; padding-top: 4px; font-size: 11px; font-weight: 550; }
.analysis-step p { margin-top: 4px; font-size: 9px; }
.analysis-step > small { padding-top: 6px; font-size: 8px; }
.analysis-step.is-active { color: var(--forest); }
.analysis-step.is-active .analysis-step__rail > span { border-color: #b9d2c3; color: var(--forest); background: var(--mint); box-shadow: 0 0 0 4px #f0f6f2; }
.analysis-step.is-active strong { font-weight: 700; }
.analysis-step.is-active > small { color: var(--forest-light); }
.analysis-step.is-done { color: var(--text-soft); }
.analysis-step.is-done .analysis-step__rail > span { color: white; border-color: var(--forest-light); background: var(--forest-light); }
.analysis-step.is-done .analysis-step__rail > i { background: #a9c7b6; }
.analysis-status { margin: 7px -29px 0; padding: 16px 29px; border-top: 1px solid var(--line); border-radius: 0 0 18px 18px; background: var(--canvas); }
.analysis-status > span { display: flex; align-items: center; gap: 6px; color: var(--forest); font-size: 10px; font-weight: 650; }
.analysis-status > span i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); animation: pulse 1.5s infinite; }
.analysis-status p { margin-top: 5px; color: var(--muted); font-size: 8px; }
.leave-note { display: flex; gap: 11px; margin-top: 18px; padding: 18px 20px; border-radius: 12px; background: var(--mint-soft); }
.leave-note > svg { flex: 0 0 auto; color: var(--forest-light); }
.leave-note strong { display: block; font-size: 11px; }
.leave-note p { margin-top: 4px; color: var(--text-soft); font-size: 10px; }
.leave-note a { display: inline-flex; align-items: center; gap: 4px; margin-top: 9px; color: var(--forest); font-size: 10px; font-weight: 650; }
.failure-card { margin-top: 32px; padding: 35px; border: 1px solid #ead4ca; border-radius: 18px; background: #fffaf7; text-align: center; }
.failure-card > svg { color: var(--danger); }
.failure-card h2 { margin-top: 13px; font-size: 18px; }
.failure-card p { max-width: 400px; margin: 9px auto 20px; color: var(--text-soft); font-size: 11px; line-height: 1.8; }
.analysis-page > footer { padding: 20px; color: var(--muted); font-size: 9px; text-align: center; }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes pulse { 50% { opacity: .35; } }
@media (max-width: 560px) { .analysis-page main { padding-top: 32px; } .analysis-card { padding: 22px 18px 0; } .analysis-status { margin-left: -18px; margin-right: -18px; padding-left: 18px; padding-right: 18px; } .analysis-step { grid-template-columns: 31px 1fr; } .analysis-step > small { display: none; } }
@media (prefers-reduced-motion: reduce) { .spin, .analysis-status > span i { animation: none; } }
</style>
