<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Check, ChevronLeft, CircleAlert, Clock3, Headphones, LoaderCircle, Mic2, MonitorCheck, Play, Radio, RotateCcw, ShieldCheck, Square, Volume2, Wifi } from '@lucide/vue'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'

type CheckStatus = 'waiting' | 'checking' | 'passed' | 'failed'
const router = useRouter()
const practice = usePracticeStore()
const activity = useActivityStore()
const auth = useAuthStore()
const checks = ref([
  { id: 'browser', label: '浏览器与安全环境', description: 'Chrome / Edge · 本地安全连接', icon: MonitorCheck, status: 'waiting' as CheckStatus },
  { id: 'microphone', label: '麦克风权限与输入', description: '等待授权与音量检测', icon: Mic2, status: 'waiting' as CheckStatus },
  { id: 'speaker', label: '扬声器与音频输出', description: '确认可以听清题目与追问', icon: Headphones, status: 'waiting' as CheckStatus },
  { id: 'network', label: '网络与录音格式', description: '等待连接与格式检测', icon: Wifi, status: 'waiting' as CheckStatus },
])
const running = ref(false)
const recordState = ref<'idle' | 'recording' | 'recorded' | 'playing'>('idle')
const countdown = ref(5)
const helpOpen = ref(false)
const speakerPlaying = ref(false)
const testStream = ref<MediaStream | null>(null)
const testRecorder = ref<MediaRecorder | null>(null)
const testChunks = ref<Blob[]>([])
const audioUrl = ref('')
const audioElement = ref<HTMLAudioElement | null>(null)
let recordInterval: ReturnType<typeof setInterval> | undefined
const allPassed = computed(() => checks.value.every((item) => item.status === 'passed'))
const volumeBars = ref<number[]>(Array.from({ length: 30 }, () => 1))

function stopTestStream() {
  testStream.value?.getTracks().forEach((track) => track.stop())
  testStream.value = null
}
async function runChecks() {
  if (running.value) return
  running.value = true
  activity.start('device')
  checks.value.forEach((item) => { item.status = 'waiting' })
  const browser = checks.value[0]
  browser.status = 'checking'
  browser.status = window.isSecureContext && Boolean(navigator.mediaDevices?.getUserMedia) ? 'passed' : 'failed'
  browser.description = browser.status === 'passed' ? '安全上下文与媒体采集均可用' : '请使用 localhost 或 HTTPS，并启用浏览器媒体权限'
  const microphone = checks.value[1]
  microphone.status = 'checking'
  let stream: MediaStream | null = null
  let context: AudioContext | null = null
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    const live = stream.getAudioTracks().some((track) => track.readyState === 'live')
    let peak = 0
    if (live) {
      context = new AudioContext()
      const source = context.createMediaStreamSource(stream)
      const analyser = context.createAnalyser()
      analyser.fftSize = 512
      source.connect(analyser)
      const samples = new Uint8Array(analyser.fftSize)
      const started = performance.now()
      volumeBars.value = Array.from({ length: 30 }, () => 1)
      while (performance.now() - started < 1000) {
        analyser.getByteTimeDomainData(samples)
        let framePeak = 0
        for (const sample of samples) framePeak = Math.max(framePeak, Math.abs(sample - 128) / 128)
        peak = Math.max(peak, framePeak)
        volumeBars.value = [...volumeBars.value.slice(1), Math.max(1, Math.round(framePeak * 40))]
        await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
      }
      source.disconnect()
      await context.close()
    }
    microphone.status = live && peak >= 0.01 ? 'passed' : 'failed'
    microphone.description = !live ? '未检测到可用的音频输入' : peak >= 0.01 ? '麦克风已授权，检测到真实输入音量' : '麦克风未授权、已静音或没有有效输入音量'
  } catch {
    microphone.status = 'failed'
    microphone.description = '麦克风未授权或不可用，请按下方方法修复'
  } finally {
    stream?.getTracks().forEach((track) => track.stop())
    if (context && context.state !== 'closed') await context.close().catch(() => undefined)
  }
  const speaker = checks.value[2]
  speaker.status = 'checking'
  speaker.status = 'speechSynthesis' in window ? 'passed' : 'failed'
  speaker.description = speaker.status === 'passed' ? '系统语音输出可用，可继续试听' : '当前浏览器不支持语音播放'
  const network = checks.value[3]
  network.status = 'checking'
  const supported = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].some((type) => MediaRecorder.isTypeSupported(type))
  network.status = navigator.onLine && supported ? 'passed' : 'failed'
  network.description = network.status === 'passed' ? '网络在线，支持 WebM/OGG 录音' : '网络离线或浏览器不支持所需录音格式'
  running.value = false
  activity.stop('device')
}
async function startTestRecording() {
  if (recordState.value === 'recording') return
  try {
    if (audioUrl.value) URL.revokeObjectURL(audioUrl.value)
    testStream.value = await navigator.mediaDevices.getUserMedia({ audio: true })
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].find((type) => MediaRecorder.isTypeSupported(type))
    if (!mimeType) throw new Error('不支持录音格式')
    testChunks.value = []
    testRecorder.value = new MediaRecorder(testStream.value, { mimeType })
    testRecorder.value.ondataavailable = (event) => { if (event.data.size) testChunks.value.push(event.data) }
    testRecorder.value.onstop = () => {
      audioUrl.value = URL.createObjectURL(new Blob(testChunks.value, { type: mimeType }))
      stopTestStream()
      recordState.value = 'recorded'
      activity.stop('device')
    }
    testRecorder.value.start()
    recordState.value = 'recording'
    activity.start('device')
    countdown.value = 5
    recordInterval = setInterval(() => {
      countdown.value -= 1
      if (countdown.value <= 0) {
        if (recordInterval) clearInterval(recordInterval)
        testRecorder.value?.stop()
      }
    }, 1000)
  } catch {
    recordState.value = 'idle'
    activity.stop('device')
    checks.value[1].status = 'failed'
    checks.value[1].description = '试录失败，请检查麦克风权限与设备'
  }
}
function playTestRecording() {
  if (!audioUrl.value) return
  recordState.value = 'playing'
  activity.start('device')
  audioElement.value = new Audio(audioUrl.value)
  audioElement.value.onended = () => { recordState.value = 'recorded'; activity.stop('device') }
  void audioElement.value.play()
}
function playSpeaker() {
  speakerPlaying.value = true
  activity.start('device')
  const utterance = new SpeechSynthesisUtterance('This is a sound check.')
  utterance.lang = 'en-US'
  utterance.onend = () => { speakerPlaying.value = false; activity.stop('device') }
  window.speechSynthesis.speak(utterance)
}
function startPractice() {
  practice.deviceReady = true
  router.push('/practice/new')
}
onUnmounted(() => {
  activity.stop('device')
  if (recordInterval) clearInterval(recordInterval)
  if (testRecorder.value && testRecorder.value.state !== 'inactive') testRecorder.value.stop()
  stopTestStream()
  if (audioUrl.value) URL.revokeObjectURL(audioUrl.value)
})
</script>

<template>
  <div class="device-page page-enter">
    <RouterLink to="/questions" class="back-link"><ChevronLeft :size="16" /> 返回学习空间</RouterLink>
    <section class="device-heading"><p class="eyebrow">开始前的 30 秒</p><h1>先让设备做好准备</h1><p>确认麦克风、声音与网络都正常，再进入正式计时。</p></section>
    <div class="flow-steps" aria-label="练习流程"><span class="is-active"><i>1</i>设备检测</span><b /><span><i>2</i>专注作答</span><b /><span><i>3</i>查看反馈</span></div>

    <div class="device-layout">
      <section class="device-panel">
        <div class="device-panel__heading"><div><h2>环境检测</h2><p>只有全部通过，才能开始正式练习</p></div><span v-if="allPassed" class="pass-badge"><Check :size="14" /> 全部通过</span></div>
        <div class="check-list">
          <div v-for="item in checks" :key="item.id" class="check-row">
            <span class="check-row__icon"><component :is="item.icon" :size="20" /></span>
            <div><strong>{{ item.label }}</strong><p>{{ item.description }}</p></div>
            <span class="check-row__status" :class="`is-${item.status}`"><LoaderCircle v-if="item.status === 'checking'" :size="17" class="spin" /><Check v-else-if="item.status === 'passed'" :size="17" /><i v-else />{{ item.status === 'checking' ? '检测中' : item.status === 'passed' ? '正常' : item.status === 'failed' ? '未通过' : '待检测' }}</span>
          </div>
        </div>
        <button class="button button--secondary button--wide" :disabled="running" @click="runChecks"><RotateCcw v-if="allPassed" :size="16" /><Radio v-else :size="16" />{{ running ? '正在检测…' : allPassed ? '重新检测' : '开始检测' }}</button>

        <div class="volume-test" :class="{ 'is-live': allPassed || recordState === 'recording' }">
          <div class="volume-test__heading"><span><Mic2 :size="15" /> 输入音量</span><small>{{ allPassed ? '已检测到输入' : checks[1].status === 'failed' ? '未检测到有效音量' : '等待检测' }}</small></div>
          <div class="volume-bars" aria-hidden="true"><i v-for="(height, index) in volumeBars" :key="index" :style="{ '--bar-height': `${height}px` }" /></div>
          <div class="volume-scale"><span>过低</span><span>理想范围</span><span>过高</span></div>
        </div>

        <div class="test-recording">
          <div><strong>5 秒试录与回放</strong><p>说一句 “I’m ready to practice.”，确认声音清晰。</p></div>
          <div class="test-recording__action">
            <span v-if="recordState === 'recording'" class="record-countdown"><i /> {{ countdown }}s</span>
            <button v-if="recordState === 'idle'" class="button button--small button--secondary" :disabled="!allPassed" @click="startTestRecording"><Mic2 :size="15" /> 开始试录</button>
            <button v-else-if="recordState === 'recording'" class="button button--small button--danger" @click="countdown = 1"><Square :size="13" fill="currentColor" /> 停止</button>
            <button v-else class="button button--small button--secondary" @click="playTestRecording"><Play :size="14" />{{ recordState === 'playing' ? '正在回放…' : '回放试录' }}</button>
            <button v-if="recordState === 'recorded'" class="text-button" @click="startTestRecording">重新试录</button>
          </div>
        </div>
        <button class="speaker-test" :disabled="!allPassed" @click="playSpeaker"><Volume2 :size="16" />{{ speakerPlaying ? '正在播放测试音…' : '播放测试音，检查扬声器' }}<span>“This is a sound check.”</span></button>
      </section>

      <aside class="device-aside">
        <section class="selected-task">
          <p class="eyebrow">本次练习</p><div class="selected-task__exam"><span>{{ practice.selectedQuestion.exam }}</span>{{ practice.selectedQuestion.task }}</div>
          <h2>{{ practice.selectedQuestion.title }}</h2><p>{{ practice.selectedQuestion.titleZh }}</p>
          <div class="selected-task__facts"><span><Clock3 :size="14" />{{ practice.selectedQuestion.duration }}</span><span><ShieldCheck :size="14" />{{ practice.mode === 'strict' ? '严格模式' : '引导模式' }}</span></div>
          <RouterLink to="/questions" class="text-link">更换题目 <ArrowRight :size="14" /></RouterLink>
        </section>
        <section class="privacy-note"><ShieldCheck :size="20" /><div><strong>你的声音，由你掌控</strong><p>{{ auth.isRealSession ? '录音仅用于本次练习分析，默认保留 30 天，可随时提前删除。真实服务会创建私有录音对象。' : '录音仅用于本次练习分析，默认保留 30 天。本前端演示不会实际上传音频。' }}</p></div></section>
        <button class="help-toggle" @click="helpOpen = !helpOpen"><CircleAlert :size="16" /> 麦克风无法使用？<span>{{ helpOpen ? '收起' : '查看修复方法' }}</span></button>
        <div v-if="helpOpen" class="help-content"><ol><li>点击浏览器地址栏左侧的锁形图标。</li><li>将“麦克风”权限改为“允许”。</li><li>确认系统没有禁用输入设备，再重新检测。</li></ol><p>你仍可浏览题目，但设备未通过前不能进入正式计时。</p></div>
      </aside>
    </div>
    <div class="device-footer"><p><Check :size="14" /> 我已了解{{ practice.mode === 'strict' ? '严格模式下不可暂停或重录' : '引导模式下可按提示完成作答' }}</p><button class="button button--primary" :disabled="!allPassed || running" @click="startPractice">进入练习 <ArrowRight :size="17" /></button></div>
  </div>
</template>

<style scoped>
.device-page { max-width: 1080px; margin: 0 auto; }
.back-link { display: inline-flex; align-items: center; gap: 4px; margin-bottom: 25px; color: var(--muted); font-size: 11px; }
.back-link:hover { color: var(--forest); }
.device-heading { text-align: center; }
.device-heading h1 { margin-top: 8px; font-size: 34px; letter-spacing: -1px; }
.device-heading > p:last-child { margin-top: 9px; color: var(--text-soft); font-size: 12px; }
.flow-steps { display: flex; align-items: center; justify-content: center; gap: 13px; margin: 27px 0 32px; }
.flow-steps span { display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 10px; }
.flow-steps i { width: 22px; height: 22px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--line); border-radius: 50%; font-style: normal; font-size: 9px; }
.flow-steps span.is-active { color: var(--forest); font-weight: 650; }
.flow-steps span.is-active i { color: white; border-color: var(--forest); background: var(--forest); }
.flow-steps b { width: 50px; height: 1px; background: var(--line); }
.device-layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 22px; }
.device-panel { padding: 28px; border: 1px solid var(--line); border-radius: 17px; background: var(--surface); }
.device-panel__heading { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 18px; }
.device-panel__heading h2 { font-size: 16px; }
.device-panel__heading p { margin-top: 5px; color: var(--muted); font-size: 10px; }
.pass-badge { display: inline-flex; align-items: center; gap: 4px; padding: 5px 8px; border-radius: 99px; color: var(--success); background: var(--mint); font-size: 9px; font-weight: 650; }
.check-list { margin-bottom: 18px; }
.check-row { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; padding: 14px 0; border-bottom: 1px solid var(--line-soft); }
.check-row__icon { display: inline-flex; padding: 9px; border-radius: 9px; color: var(--forest-light); background: var(--canvas); }
.check-row strong { display: block; font-size: 11px; }
.check-row p { margin-top: 4px; color: var(--muted); font-size: 9px; }
.check-row__status { display: inline-flex; align-items: center; gap: 5px; color: var(--muted); font-size: 9px; }
.check-row__status i { width: 6px; height: 6px; border-radius: 50%; background: #c5cdc8; }
.check-row__status.is-passed { color: var(--success); }
.check-row__status.is-checking { color: var(--forest-light); }
.check-row__status.is-failed { color: var(--danger); }
.volume-test { margin-top: 22px; padding: 16px; border-radius: 11px; background: var(--canvas); }
.volume-test__heading { display: flex; align-items: center; justify-content: space-between; }
.volume-test__heading > span { display: inline-flex; align-items: center; gap: 6px; font-size: 10px; font-weight: 650; }
.volume-test__heading small { color: var(--muted); font-size: 9px; }
.volume-bars { height: 37px; display: flex; align-items: center; gap: 3px; margin-top: 12px; }
.volume-bars i { height: 4px; flex: 1; border-radius: 2px; background: #cdd6d0; transition: height .2s; }
.volume-test.is-live .volume-bars i { height: var(--bar-height); max-height: 30px; background: #6a9d82; }
.volume-scale { display: flex; justify-content: space-between; margin-top: 5px; color: var(--muted); font-size: 8px; }
.test-recording { display: flex; align-items: center; justify-content: space-between; gap: 15px; margin-top: 20px; }
.test-recording strong { font-size: 11px; }
.test-recording p { margin-top: 4px; color: var(--muted); font-size: 9px; }
.test-recording__action { display: flex; align-items: center; gap: 8px; flex: 0 0 auto; }
.text-button { padding: 0; border: 0; color: var(--forest); background: transparent; font-size: 9px; cursor: pointer; }
.record-countdown { display: inline-flex; align-items: center; gap: 4px; color: var(--danger); font-size: 10px; }
.record-countdown i { width: 6px; height: 6px; border-radius: 50%; background: var(--danger); animation: pulse 1s infinite; }
.speaker-test { width: 100%; display: flex; align-items: center; gap: 7px; margin-top: 18px; padding: 12px; border: 0; border-radius: 8px; color: var(--forest-light); background: var(--mint-soft); font-size: 10px; cursor: pointer; }
.speaker-test span { margin-left: auto; color: var(--muted); font-family: var(--font-editorial); font-size: 10px; }
.device-aside { display: flex; flex-direction: column; gap: 14px; }
.selected-task { padding: 25px; border: 1px solid #cfe1d1; border-radius: 17px; color: var(--forest); background: #e5f1e5; }
.selected-task .eyebrow { color: var(--forest-light); }
.selected-task__exam { display: flex; align-items: center; gap: 8px; margin-top: 20px; color: var(--text-soft); font-size: 10px; }
.selected-task__exam span { padding: 4px 6px; border-radius: 4px; color: var(--forest); background: var(--primary); font-size: 8px; font-weight: 800; }
.selected-task h2 { margin-top: 14px; color: var(--forest); font-family: var(--font-editorial); font-size: 23px; font-weight: 500; line-height: 1.3; }
.selected-task > p:not(.eyebrow) { margin-top: 7px; color: var(--text-soft); font-size: 10px; }
.selected-task__facts { display: flex; flex-direction: column; gap: 8px; margin: 22px 0; padding: 16px 0; border-top: 1px solid #c2d8c5; border-bottom: 1px solid #c2d8c5; color: var(--text-soft); font-size: 9px; }
.selected-task__facts span { display: flex; align-items: center; gap: 6px; }
.selected-task .text-link { color: var(--forest); }
.privacy-note { display: flex; gap: 10px; padding: 17px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); }
.privacy-note > svg { flex: 0 0 auto; color: var(--forest-light); }
.privacy-note strong { display: block; font-size: 10px; }
.privacy-note p { margin-top: 5px; color: var(--muted); font-size: 9px; line-height: 1.75; }
.help-toggle { display: flex; align-items: center; gap: 6px; padding: 5px; border: 0; color: var(--text-soft); background: transparent; font-size: 10px; cursor: pointer; }
.help-toggle span { margin-left: auto; color: var(--forest); }
.help-content { padding: 15px; border-radius: 10px; background: #fff7e9; color: #715d36; font-size: 9px; line-height: 1.8; }
.help-content ol { margin: 0; padding-left: 16px; }
.help-content p { margin-top: 8px; }
.device-footer { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 24px; }
.device-footer p { display: flex; align-items: center; gap: 5px; color: var(--muted); font-size: 10px; }
.device-footer p svg { color: var(--success); }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes pulse { 50% { opacity: .35; } }
@media (max-width: 800px) { .device-layout { grid-template-columns: 1fr; } .device-aside { display: grid; grid-template-columns: 1fr 1fr; } .help-toggle, .help-content { grid-column: 1 / -1; } }
@media (max-width: 560px) { .device-heading h1 { font-size: 28px; } .flow-steps b { width: 18px; } .device-panel { padding: 20px 16px; } .check-row { grid-template-columns: auto 1fr; } .check-row__status { grid-column: 2; } .test-recording { align-items: flex-start; flex-direction: column; } .test-recording__action { width: 100%; } .speaker-test span { display: none; } .device-aside { grid-template-columns: 1fr; } .device-footer { align-items: stretch; flex-direction: column; } .device-footer .button { width: 100%; } }
@media (prefers-reduced-motion: reduce) { .spin, .record-countdown i { animation: none; } }
</style>
