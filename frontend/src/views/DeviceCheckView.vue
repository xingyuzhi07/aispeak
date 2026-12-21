<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Check, ChevronLeft, CircleAlert, Clock3, Headphones, LoaderCircle, Mic2, MonitorCheck, Play, Radio, RotateCcw, ShieldCheck, Square, Volume2, Wifi } from '@lucide/vue'
import StateNotice from '../components/StateNotice.vue'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'
import { normalizeActorEmail } from '../lib/localActor'
import { clearDeviceReadiness, detectRecordingMimeType, getDeviceReadiness, isDeviceReady, saveDeviceReadiness } from '../lib/deviceReadiness'

type CheckStatus = 'waiting' | 'checking' | 'passed' | 'failed'
const router = useRouter()
const practice = usePracticeStore()
const activity = useActivityStore()
const auth = useAuthStore()
const checks = ref([
  { id: 'browser', label: '浏览器与安全环境', description: 'Chrome / Edge · 本地安全连接', icon: MonitorCheck, status: 'waiting' as CheckStatus },
  { id: 'microphone', label: '麦克风权限与输入', description: '等待授权与真实音量检测', icon: Mic2, status: 'waiting' as CheckStatus },
  { id: 'speaker', label: '扬声器与语音输出', description: '确认可以听清题目与追问', icon: Headphones, status: 'waiting' as CheckStatus },
  { id: 'network', label: '网络与录音格式', description: '等待连接与格式检测', icon: Wifi, status: 'waiting' as CheckStatus },
])
const running = ref(false)
const recordState = ref<'idle' | 'recording' | 'recorded' | 'playing'>('idle')
const startingTest = ref(false)
const countdown = ref(5)
const helpOpen = ref(false)
const speakerPlaying = ref(false)
const testStream = ref<MediaStream | null>(null)
const testRecorder = ref<MediaRecorder | null>(null)
const testChunks = ref<Blob[]>([])
const audioUrl = ref('')
const audioElement = ref<HTMLAudioElement | null>(null)
const volumeBars = ref<number[]>(Array.from({ length: 30 }, () => 1))
const measuredDb = ref<number | null>(null)
const measuredPeak = ref(0)
const microphoneFailure = ref('')
const testError = ref('')
const speakerError = ref('')
const announcement = ref('')
const restoredReady = ref(false)
const restoredPassedAt = ref<number | null>(null)
const restoredPeakDb = ref<number | null>(null)
let recordInterval: ReturnType<typeof setInterval> | undefined
let alive = true
const allPassed = computed(() => checks.value.every((item) => item.status === 'passed'))
const anyChecked = computed(() => checks.value.some((item) => item.status !== 'waiting'))
const canStart = computed(() => allPassed.value || restoredReady.value)
const checkButtonLabel = computed(() => running.value ? '正在检测…' : anyChecked.value || restoredReady.value ? '重新检测' : '开始检测')
const restoredLabel = computed(() => {
  if (!restoredPassedAt.value) return '上次检测已通过'
  const when = new Date(restoredPassedAt.value).toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  return restoredPeakDb.value === null ? when : `${when} · 峰值 ${restoredPeakDb.value} dBFS`
})
function actorKey() {
  return normalizeActorEmail(auth.user?.email)
}
async function restoreSavedReadiness() {
  const saved = getDeviceReadiness(actorKey())
  if (!saved || !(await isDeviceReady(actorKey())) || !alive) return
  restoredReady.value = true
  restoredPassedAt.value = saved.passedAt
  restoredPeakDb.value = saved.peakDb
}
onMounted(() => { void restoreSavedReadiness() })
const volumeStatus = computed(() => {
  if (checks.value[1].status === 'passed') return measuredDb.value === null ? '检测到真实输入' : `检测到真实输入 · 峰值 ${measuredDb.value} dBFS`
  if (checks.value[1].status === 'failed') return measuredPeak.value > 0 ? `峰值 ${measuredDb.value ?? ''} dBFS，低于有效输入阈值` : '未检测到有效音量（接近静音）'
  if (checks.value[1].status === 'checking') return '正在真实采样…'
  return '等待检测'
})

function announce(message: string) {
  announcement.value = message
}
function stopTestStream() {
  testStream.value?.getTracks().forEach((track) => track.stop())
  testStream.value = null
}
function clearRecordInterval() {
  if (recordInterval) clearInterval(recordInterval)
  recordInterval = undefined
}
function stopTestRecording() {
  clearRecordInterval()
  if (testRecorder.value && testRecorder.value.state !== 'inactive') testRecorder.value.stop()
}
function describeMicError(error: unknown) {
  const name = error instanceof DOMException || error instanceof Error ? error.name : ''
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError') return '麦克风未授权或不可用，请按下方方法修复（浏览器拒绝了麦克风权限）'
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') return '麦克风未授权或不可用，请按下方方法修复（未检测到麦克风设备）'
  if (name === 'NotReadableError' || name === 'TrackStartError') return '麦克风未授权或不可用，请按下方方法修复（设备被占用或无法读取）'
  return '麦克风未授权或不可用，请按下方方法修复'
}
async function runChecks() {
  if (running.value) return
  running.value = true
  activity.start('device')
  announce('开始设备检测')
  restoredReady.value = false
  checks.value.forEach((item) => { item.status = 'waiting' })
  measuredDb.value = null
  measuredPeak.value = 0
  microphoneFailure.value = ''
  testError.value = ''
  speakerError.value = ''
  try {
    const browser = checks.value[0]
    browser.status = 'checking'
    const hasRecorder = typeof MediaRecorder !== 'undefined' && typeof MediaRecorder.isTypeSupported === 'function'
    const browserOk = window.isSecureContext && Boolean(navigator.mediaDevices?.getUserMedia) && hasRecorder
    browser.status = browserOk ? 'passed' : 'failed'
    browser.description = browserOk ? '安全上下文、媒体采集与录音格式接口均可用' : '请使用 localhost 或 HTTPS，并启用支持 MediaRecorder 的 Chrome / Edge'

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
        if (context.state === 'suspended') void context.resume().catch(() => undefined)
        const source = context.createMediaStreamSource(stream)
        const analyser = context.createAnalyser()
        analyser.fftSize = 512
        source.connect(analyser)
        const samples = new Uint8Array(analyser.fftSize)
        const started = performance.now()
        volumeBars.value = Array.from({ length: 30 }, () => 1)
        while (alive && performance.now() - started < 1000) {
          analyser.getByteTimeDomainData(samples)
          let framePeak = 0
          for (const sample of samples) framePeak = Math.max(framePeak, Math.abs(sample - 128) / 128)
          peak = Math.max(peak, framePeak)
          volumeBars.value = [...volumeBars.value.slice(1), Math.max(1, Math.round(framePeak * 40))]
          await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
        }
        source.disconnect()
        await context.close()
        context = null
      }
      measuredPeak.value = peak
      measuredDb.value = peak > 0 ? Math.round(20 * Math.log10(peak)) : null
      microphone.status = live && peak >= 0.01 ? 'passed' : 'failed'
      microphone.description = !live
        ? '未检测到可用的音频输入'
        : peak >= 0.01
          ? `麦克风已授权，检测到真实输入音量（峰值 ${measuredDb.value} dBFS）`
          : '麦克风未授权、已静音或没有有效输入音量，请确认设备未静音后重新检测'
      if (microphone.status === 'failed' && live) microphoneFailure.value = '检测到麦克风设备，但音量过低或接近静音；请确认系统未静音、选择了正确的输入设备后再重新检测。'
    } catch (error) {
      microphone.status = 'failed'
      microphone.description = describeMicError(error)
      microphoneFailure.value = '检测未通过：请确认浏览器已允许麦克风权限，并检查系统输入设备后重新检测。'
    } finally {
      stream?.getTracks().forEach((track) => track.stop())
      if (context && context.state !== 'closed') await context.close().catch(() => undefined)
    }

    const speaker = checks.value[2]
    speaker.status = 'checking'
    speaker.status = 'speechSynthesis' in window ? 'passed' : 'failed'
    speaker.description = speaker.status === 'passed'
      ? '浏览器提供语音合成能力；请点击下方播放测试音并确认能听到声音'
      : '当前浏览器不支持语音播放'

    const network = checks.value[3]
    network.status = 'checking'
    let supported = false
    try {
      supported = typeof MediaRecorder !== 'undefined' && ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].some((type) => MediaRecorder.isTypeSupported(type))
    } catch {
      supported = false
    }
    network.status = navigator.onLine && supported ? 'passed' : 'failed'
    network.description = network.status === 'passed'
      ? '浏览器在线，支持 WebM/OGG 录音（在线不代表后端已就绪，提交时会真实验证）'
      : '网络离线或浏览器不支持所需录音格式'
    const passed = checks.value.filter((item) => item.status === 'passed').length
    if (passed === checks.value.length) {
      const mimeType = detectRecordingMimeType()
      if (mimeType) saveDeviceReadiness(actorKey(), { peakDb: measuredDb.value, mimeType })
    } else {
      clearDeviceReadiness(actorKey())
    }
    announce(`设备检测完成：${passed} / ${checks.value.length} 项通过`)
  } finally {
    activity.stop('device')
    running.value = false
  }
}
async function startTestRecording() {
  if (recordState.value === 'recording' || startingTest.value) return
  startingTest.value = true
  testError.value = ''
  try {
    if (typeof MediaRecorder === 'undefined') throw new Error('当前浏览器不支持录音')
    if (audioUrl.value) {
      URL.revokeObjectURL(audioUrl.value)
      audioUrl.value = ''
    }
    stopTestStream()
    testStream.value = await navigator.mediaDevices.getUserMedia({ audio: true })
    if (!alive) {
      stopTestStream()
      return
    }
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].find((type) => MediaRecorder.isTypeSupported(type))
    if (!mimeType) throw new Error('当前浏览器不支持 WebM 或 OGG 录音格式')
    testChunks.value = []
    testRecorder.value = new MediaRecorder(testStream.value, { mimeType })
    testRecorder.value.ondataavailable = (event) => { if (event.data.size) testChunks.value.push(event.data) }
    testRecorder.value.onerror = () => {
      clearRecordInterval()
      stopTestStream()
      recordState.value = 'idle'
      testError.value = '试录过程出错，请检查麦克风后重试。'
      activity.stop('device')
    }
    testRecorder.value.onstop = () => {
      clearRecordInterval()
      stopTestStream()
      if (!alive) return
      if (!testChunks.value.length) {
        recordState.value = 'idle'
        testError.value = '没有录到有效音频，请重新试录。'
        activity.stop('device')
        return
      }
      audioUrl.value = URL.createObjectURL(new Blob(testChunks.value, { type: mimeType }))
      recordState.value = 'recorded'
      activity.stop('device')
      announce('5 秒试录完成，可以回放试听')
    }
    testRecorder.value.start()
    recordState.value = 'recording'
    activity.start('device')
    countdown.value = 5
    announce('开始 5 秒试录')
    recordInterval = setInterval(() => {
      countdown.value -= 1
      if (countdown.value <= 0) stopTestRecording()
    }, 1000)
  } catch (error) {
    clearRecordInterval()
    stopTestStream()
    recordState.value = 'idle'
    activity.stop('device')
    checks.value[1].status = 'failed'
    checks.value[1].description = describeMicError(error)
    microphoneFailure.value = '试录失败：请检查麦克风权限与输入设备后重新检测。'
    testError.value = error instanceof Error && error.message ? error.message : '试录失败，请检查麦克风权限与设备。'
  } finally {
    startingTest.value = false
  }
}
function playTestRecording() {
  if (!audioUrl.value || recordState.value === 'playing') return
  recordState.value = 'playing'
  testError.value = ''
  activity.start('device')
  const audio = new Audio(audioUrl.value)
  audioElement.value = audio
  const finish = () => {
    if (recordState.value === 'playing') recordState.value = 'recorded'
    activity.stop('device')
  }
  audio.onended = finish
  audio.onerror = () => {
    testError.value = '回放失败，请重新试录。'
    finish()
  }
  void audio.play().catch(() => {
    testError.value = '浏览器阻止了回放，请检查权限或重新试录。'
    finish()
  })
}
function playSpeaker() {
  if (speakerPlaying.value) return
  if (!('speechSynthesis' in window)) {
    speakerError.value = '当前浏览器不支持语音合成，无法播放测试音。'
    return
  }
  speakerError.value = ''
  speakerPlaying.value = true
  activity.start('device')
  const finish = () => {
    speakerPlaying.value = false
    activity.stop('device')
  }
  try {
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance('This is a sound check.')
    utterance.lang = 'en-US'
    utterance.onend = finish
    utterance.onerror = () => {
      speakerError.value = '测试音播放失败，请检查系统声音输出或浏览器语音设置。'
      finish()
    }
    window.speechSynthesis.speak(utterance)
  } catch {
    speakerError.value = '测试音播放失败，请检查系统声音输出或浏览器语音设置。'
    finish()
  }
}
function startPractice() {
  if (!canStart.value || running.value) return
  practice.deviceReady = true
  router.push('/practice/new')
}
onUnmounted(() => {
  alive = false
  activity.stop('device')
  clearRecordInterval()
  if (testRecorder.value && testRecorder.value.state !== 'inactive') {
    testRecorder.value.onstop = null
    testRecorder.value.stop()
  }
  stopTestStream()
  audioElement.value?.pause()
  audioElement.value = null
  if (audioUrl.value) URL.revokeObjectURL(audioUrl.value)
  if ('speechSynthesis' in window) window.speechSynthesis.cancel()
})
</script>

<template>
  <div class="device-page page-enter">
    <p class="sr-only" aria-live="polite" role="status">{{ announcement }}</p>
    <RouterLink to="/questions" class="back-link"><ChevronLeft :size="16" /> 返回学习空间</RouterLink>
    <section class="device-heading"><p class="eyebrow">开始前的 30 秒</p><h1>先让设备做好准备</h1><p>首次练习确认麦克风、声音与网络；通过后会记住本机授权，后续题目无需重复检测。</p></section>
    <div class="flow-steps" aria-label="练习流程"><span class="is-active"><i>1</i>设备检测</span><b /><span><i>2</i>专注作答</span><b /><span><i>3</i>查看反馈</span></div>

    <StateNotice v-if="restoredReady && !anyChecked" class="restored-ready" tone="success" inline role="status" title="设备已就绪，无需重复检测" :message="`上次检测已通过（${restoredLabel}）；本机已记住检测结果，浏览器允许麦克风时可直接进入练习，无需再次同意。更换了麦克风或想重新确认时，再点击“重新检测”。`">
      <template #actions><button type="button" class="button button--secondary button--small" :disabled="running" @click="runChecks"><RotateCcw :size="14" /> 重新检测</button></template>
    </StateNotice>

    <div class="device-layout">
      <section class="device-panel">
        <div class="device-panel__heading"><div><h2>环境检测</h2><p>首次练习需全部通过；通过后会记住设备状态</p></div><span v-if="allPassed" class="pass-badge"><Check :size="14" /> 全部通过</span><span v-else-if="restoredReady" class="pass-badge"><Check :size="14" /> 已记住</span></div>
        <div class="check-list" aria-live="polite">
          <div v-for="item in checks" :key="item.id" class="check-row">
            <span class="check-row__icon"><component :is="item.icon" :size="20" /></span>
            <div><strong>{{ item.label }}</strong><p>{{ item.description }}</p></div>
            <span class="check-row__status" :class="`is-${item.status}`"><LoaderCircle v-if="item.status === 'checking'" :size="17" class="spin" /><Check v-else-if="item.status === 'passed'" :size="17" /><i v-else />{{ item.status === 'checking' ? '检测中' : item.status === 'passed' ? '正常' : item.status === 'failed' ? '未通过' : '待检测' }}</span>
          </div>
        </div>
        <button type="button" class="button button--secondary button--wide" :disabled="running" :aria-busy="running" @click="runChecks"><RotateCcw v-if="anyChecked && !running" :size="16" /><Radio v-else :size="16" />{{ checkButtonLabel }}</button>

        <div class="volume-test" :class="{ 'is-live': checks[1].status !== 'waiting' || recordState === 'recording' }">
          <div class="volume-test__heading"><span><Mic2 :size="15" /> 输入音量（实时采样）</span><small :class="{ 'is-failed': checks[1].status === 'failed' }">{{ volumeStatus }}</small></div>
          <div class="volume-bars" aria-hidden="true"><i v-for="(height, index) in volumeBars" :key="index" :style="{ '--bar-height': `${height}px` }" /></div>
          <div class="volume-scale"><span>过低</span><span>有效阈值 ≥ -40 dBFS</span><span>过高</span></div>
          <StateNotice v-if="microphoneFailure" class="mic-failure" tone="warning" inline role="status" :message="microphoneFailure">
            <template #actions><button type="button" class="button button--secondary button--small" :disabled="running" @click="runChecks"><RotateCcw :size="14" /> 重新检测</button></template>
          </StateNotice>
        </div>

        <div class="test-recording">
          <div><strong>5 秒试录与回放</strong><p>说一句 “I’m ready to practice.”，确认声音清晰。</p></div>
          <div class="test-recording__action">
            <span v-if="recordState === 'recording'" class="record-countdown" role="timer" aria-live="polite"><i /> {{ countdown }}s</span>
            <button v-if="recordState === 'idle'" type="button" class="button button--small button--secondary" :disabled="!allPassed || startingTest" @click="startTestRecording"><Mic2 :size="15" /> 开始试录</button>
            <button v-else-if="recordState === 'recording'" type="button" class="button button--small button--danger" @click="stopTestRecording"><Square :size="13" fill="currentColor" /> 停止</button>
            <button v-else type="button" class="button button--small button--secondary" :disabled="recordState === 'playing'" @click="playTestRecording"><Play :size="14" />{{ recordState === 'playing' ? '正在回放…' : '回放试录' }}</button>
            <button v-if="recordState === 'recorded'" type="button" class="text-button" @click="startTestRecording">重新试录</button>
          </div>
        </div>
        <StateNotice v-if="testError" class="device-inline-error" tone="danger" inline role="alert" :message="testError" />
        <button type="button" class="speaker-test" :disabled="!allPassed || speakerPlaying" @click="playSpeaker"><Volume2 :size="16" />{{ speakerPlaying ? '正在播放测试音…' : '播放测试音，检查扬声器' }}<span>“This is a sound check.”</span></button>
        <StateNotice v-if="speakerError" class="device-inline-error" tone="warning" inline role="alert" :message="speakerError" />
      </section>

      <aside class="device-aside">
        <section class="selected-task">
          <p class="eyebrow">本次练习</p><div class="selected-task__exam"><span>{{ practice.selectedQuestion.exam }}</span>{{ practice.selectedQuestion.task }}</div>
          <h2>{{ practice.selectedQuestion.title }}</h2><p>{{ practice.selectedQuestion.titleZh }}</p>
          <div class="selected-task__facts"><span><Clock3 :size="14" />{{ practice.selectedQuestion.duration }}</span><span><ShieldCheck :size="14" />{{ practice.mode === 'strict' ? '严格模式' : '引导模式' }}</span></div>
          <RouterLink to="/questions" class="text-link">更换题目 <ArrowRight :size="14" /></RouterLink>
        </section>
        <section class="privacy-note"><ShieldCheck :size="20" /><div><strong>你的声音，由你掌控</strong><p>{{ auth.isRealSession ? '录音仅用于本次练习分析，存入私有存储，默认保留 30 天，可随时提前删除。' : '录音仅用于本次练习分析，默认保留 30 天。当前为本地演示/未连接真实服务，不会实际上传音频。' }}</p></div></section>
        <button type="button" class="help-toggle" :aria-expanded="helpOpen" aria-controls="device-help" @click="helpOpen = !helpOpen"><CircleAlert :size="16" /> 麦克风无法使用？<span>{{ helpOpen ? '收起' : '查看修复方法' }}</span></button>
        <div v-if="helpOpen" id="device-help" class="help-content"><ol><li>点击浏览器地址栏左侧的锁形图标。</li><li>将“麦克风”权限改为“允许”。</li><li>确认系统没有禁用输入设备或静音，再重新检测。</li></ol><p>首次允许后浏览器会记住本站授权，之后无需每道题重复同意；若浏览器仍弹出提示，请选择“允许”（Firefox 可勾选“记住此决定”，Safari 可选“允许每次访问”）。你仍可浏览题目，但设备未通过前不能进入正式计时。若输入设备本身静音，系统会把录音判为无法可靠分析，不会给出虚假评分。</p></div>
      </aside>
    </div>
    <div class="device-footer"><p><Check :size="14" /> 我已了解{{ practice.mode === 'strict' ? '严格模式下不可暂停或重录' : '引导模式下可按提示完成作答' }}</p><button type="button" class="button button--primary" :disabled="!canStart || running" @click="startPractice">进入练习 <ArrowRight :size="17" /></button></div>
  </div>
</template>

<style scoped>
.device-page { max-width: 1080px; margin: 0 auto; }
.back-link { display: inline-flex; align-items: center; gap: 4px; min-height: 44px; margin-bottom: 16px; color: var(--muted); font-size: var(--text-xs); }
.back-link:hover { color: var(--forest); }
.device-heading { text-align: center; }
.device-heading h1 { margin-top: 8px; font-size: 34px; letter-spacing: -1px; }
.device-heading > p:last-child { margin-top: 9px; color: var(--text-soft); font-size: var(--text-sm); }
.flow-steps { display: flex; align-items: center; justify-content: center; gap: 13px; margin: 27px 0 32px; }
.flow-steps span { display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: var(--text-xs); }
.flow-steps i { width: 22px; height: 22px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--line); border-radius: 50%; font-style: normal; font-size: var(--text-2xs); }
.flow-steps span.is-active { color: var(--forest); font-weight: 650; }
.flow-steps span.is-active i { color: var(--on-dark); border-color: var(--forest); background: var(--forest); }
.flow-steps b { width: 50px; height: 1px; background: var(--line); }
.restored-ready { margin-bottom: 18px; }
.device-layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 22px; }
.device-panel { padding: 28px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); }
.device-panel__heading { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 18px; }
.device-panel__heading h2 { font-size: var(--text-lg); }
.device-panel__heading p { margin-top: 5px; color: var(--muted); font-size: var(--text-xs); }
.pass-badge { display: inline-flex; align-items: center; gap: 4px; padding: 5px 8px; border-radius: var(--radius-pill); color: var(--success); background: var(--mint); font-size: var(--text-2xs); font-weight: 650; }
.check-list { margin-bottom: 18px; }
.check-row { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; padding: 14px 0; border-bottom: 1px solid var(--line-soft); }
.check-row__icon { display: inline-flex; padding: 9px; border-radius: var(--radius-lg); color: var(--forest-light); background: var(--canvas); }
.check-row strong { display: block; font-size: var(--text-xs); }
.check-row p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.check-row__status { display: inline-flex; align-items: center; gap: 5px; color: var(--muted); font-size: var(--text-2xs); white-space: nowrap; }
.check-row__status i { width: 6px; height: 6px; border-radius: 50%; background: #c5cdc8; }
.check-row__status.is-passed { color: var(--success); }
.check-row__status.is-checking { color: var(--forest-light); }
.check-row__status.is-failed { color: var(--danger); }
.volume-test { margin-top: 22px; padding: 16px; border-radius: var(--radius-xl); background: var(--canvas); }
.volume-test__heading { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.volume-test__heading > span { display: inline-flex; align-items: center; gap: 6px; font-size: var(--text-xs); font-weight: 650; }
.volume-test__heading small { color: var(--muted); font-size: var(--text-2xs); }
.volume-test__heading small.is-failed { color: var(--warning); }
.volume-bars { height: 37px; display: flex; align-items: center; gap: 3px; margin-top: 12px; }
.volume-bars i { height: 4px; flex: 1; border-radius: 2px; background: #cdd6d0; transition: height .2s; }
.volume-test.is-live .volume-bars i { height: var(--bar-height); max-height: 30px; background: #6a9d82; }
.volume-scale { display: flex; justify-content: space-between; margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); }
.mic-failure { margin-top: 12px; }
.test-recording { display: flex; align-items: center; justify-content: space-between; gap: 15px; margin-top: 20px; }
.test-recording strong { font-size: var(--text-xs); }
.test-recording p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); }
.test-recording__action { display: flex; align-items: center; gap: 8px; flex: 0 0 auto; }
.text-button { min-height: 44px; padding: 0 4px; border: 0; color: var(--forest); background: transparent; font-size: var(--text-2xs); cursor: pointer; text-decoration: underline; text-underline-offset: 3px; }
.record-countdown { display: inline-flex; align-items: center; gap: 4px; color: var(--danger); font-size: var(--text-xs); font-variant-numeric: tabular-nums; }
.record-countdown i { width: 6px; height: 6px; border-radius: 50%; background: var(--danger); animation: pulse 1s infinite; }
.device-inline-error { margin-top: 12px; }
.speaker-test { width: 100%; min-height: 44px; display: flex; align-items: center; gap: 7px; margin-top: 18px; padding: 12px; border: 0; border-radius: var(--radius-md); color: var(--forest-light); background: var(--mint-soft); font-size: var(--text-xs); cursor: pointer; text-align: left; }
.speaker-test:disabled { opacity: .55; cursor: not-allowed; }
.speaker-test span { margin-left: auto; color: var(--muted); font-family: var(--font-editorial); font-size: var(--text-2xs); }
.device-aside { display: flex; flex-direction: column; gap: 14px; }
.selected-task { padding: 25px; border: 1px solid var(--mint-line); border-radius: var(--radius-card); color: var(--forest); background: var(--mint-card); }
.selected-task .eyebrow { color: var(--forest-light); }
.selected-task__exam { display: flex; align-items: center; gap: 8px; margin-top: 20px; color: var(--text-soft); font-size: var(--text-2xs); }
.selected-task__exam span { padding: 4px 6px; border-radius: var(--radius-xs); color: var(--forest); background: var(--primary); font-size: var(--text-2xs); font-weight: 800; }
.selected-task h2 { margin-top: 14px; color: var(--forest); font-family: var(--font-editorial); font-size: 23px; font-weight: 500; line-height: 1.3; }
.selected-task > p:not(.eyebrow) { margin-top: 7px; color: var(--text-soft); font-size: var(--text-2xs); }
.selected-task__facts { display: flex; flex-direction: column; gap: 8px; margin: 22px 0; padding: 16px 0; border-top: 1px solid var(--mint-line-strong); border-bottom: 1px solid var(--mint-line-strong); color: var(--text-soft); font-size: var(--text-2xs); }
.selected-task__facts span { display: flex; align-items: center; gap: 6px; }
.selected-task .text-link { display: inline-flex; align-items: center; gap: 4px; min-height: 44px; color: var(--forest); font-size: var(--text-xs); }
.privacy-note { display: flex; gap: 10px; padding: 17px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--surface); }
.privacy-note > svg { flex: 0 0 auto; color: var(--forest-light); }
.privacy-note strong { display: block; font-size: var(--text-xs); }
.privacy-note p { margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.75; }
.help-toggle { display: flex; align-items: center; gap: 6px; min-height: 44px; padding: 5px; border: 0; color: var(--text-soft); background: transparent; font-size: var(--text-xs); cursor: pointer; text-align: left; }
.help-toggle span { margin-left: auto; color: var(--forest); }
.help-content { padding: 15px; border-radius: var(--radius-lg); background: var(--warning-soft); color: var(--warning-ink); font-size: var(--text-xs); line-height: 1.8; }
.help-content ol { margin: 0; padding-left: 16px; }
.help-content p { margin-top: 8px; }
.device-footer { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 24px; }
.device-footer p { display: flex; align-items: center; gap: 5px; color: var(--muted); font-size: var(--text-xs); }
.device-footer p svg { color: var(--success); }
@keyframes pulse { 50% { opacity: .35; } }
@media (max-width: 800px) { .device-layout { grid-template-columns: 1fr; } .device-aside { display: grid; grid-template-columns: 1fr 1fr; } .help-toggle, .help-content { grid-column: 1 / -1; } }
@media (max-width: 560px) { .device-heading h1 { font-size: 28px; } .flow-steps b { width: 18px; } .device-panel { padding: 20px 16px; } .check-row { grid-template-columns: auto 1fr; } .check-row__status { grid-column: 2; } .test-recording { align-items: flex-start; flex-direction: column; } .test-recording__action { width: 100%; flex-wrap: wrap; } .speaker-test span { display: none; } .device-aside { grid-template-columns: 1fr; } .device-footer { align-items: stretch; flex-direction: column; } .device-footer .button { width: 100%; } }
@media (prefers-reduced-motion: reduce) { .record-countdown i { animation: none; } }
</style>
