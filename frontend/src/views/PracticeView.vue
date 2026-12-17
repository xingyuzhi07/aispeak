<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Check, CircleAlert, Clock3, Headphones, LoaderCircle, Mic2, ShieldCheck, Square, Wifi, X } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import AvatarScene from '../components/AvatarScene.vue'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'
import { createPracticeSession, getPracticeSession, uploadAndSubmit, cancelPracticeSession, type PracticeRules, type PracticeSession } from '../api/practice'
import { openRealtimeSession, RealtimeReconnect, replacePcmPlayer } from '../audio/realtime'
import { startCapture } from '../audio/startCapture'
import { PcmPlayer } from '../audio/PcmPlayer'

const route = useRoute()
const router = useRouter()
const practice = usePracticeStore()
const activity = useActivityStore()
const auth = useAuthStore()
const stage = ref<'preparing' | 'recording' | 'review' | 'uploading' | 'error'>('preparing')
const remaining = ref(practice.selectedQuestion.prepSeconds || 3)
const elapsed = ref(0)
const showExit = ref(false)
const sessionId = ref('')
const currentItemIndex = ref(0)
const sessionResponses = ref<PracticeSession['responses']>([])
const rules = ref<PracticeRules | null>(null)
const questionMeta = ref<PracticeSession['question'] | null>(null)
const errorMessage = ref('')
const sessionTerminal = ref(false)
const sessionReady = ref(false)
const stream = ref<MediaStream | null>(null)
const recorder = ref<MediaRecorder | null>(null)
const chunks = ref<Blob[]>([])
const recordedBlob = ref<Blob | null>(null)
const recordingUrl = ref('')
const recordingAttempt = ref(1)
const realtimeSocket = ref<WebSocket | null>(null)
const realtimeReconnect = ref<RealtimeReconnect | null>(null)
const realtimeClosed = ref(false)
const pcmPlayer = ref<PcmPlayer | null>(null)
const capture = ref<{ stop: () => Promise<void> } | null>(null)
const realtimeError = ref('')
const coachState = ref('正在倾听')
const subtitleLines = ref<string[]>([])
let timer: ReturnType<typeof setInterval> | undefined
const currentRule = computed(() => rules.value?.items[currentItemIndex.value])
const responseId = computed(() => sessionResponses.value[currentItemIndex.value]?.id ?? '')
const itemPosition = computed(() => `${currentItemIndex.value + 1} / ${rules.value?.items.length ?? 1}`)
const totalSeconds = computed(() => stage.value === 'preparing' ? (currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds) : (currentRule.value?.speak_seconds ?? practice.selectedQuestion.responseSeconds))
const timeLabel = computed(() => `${String(Math.floor(remaining.value / 60)).padStart(2, '0')}:${String(remaining.value % 60).padStart(2, '0')}`)
const progress = computed(() => Math.max(0, Math.min(100, ((totalSeconds.value - remaining.value) / Math.max(1, totalSeconds.value)) * 100)))
const ringStyle = computed(() => ({ background: `conic-gradient(var(--lime) ${progress.value * 3.6}deg, rgba(255,255,255,.1) 0deg)` }))
const promptText = computed(() => currentRule.value?.prompt_text ?? practice.selectedQuestion.title)
const promptAudioUrl = computed(() => {
  const path = currentRule.value?.prompt_audio_path
  if (!path) return ''
  const base = String(import.meta.env.VITE_SUPABASE_URL ?? '').replace(/\/$/, '')
  return `${base}/storage/v1/object/public/${path}`
})
const promptPlayed = ref(false)
const promptPlaying = ref(false)
const promptAudio = ref<HTMLAudioElement | null>(null)
const sessionMode = computed(() => rules.value?.mode ?? practice.mode)
const strictMonologue = computed(() => sessionMode.value === 'strict' && ['ielts_part_2', 'listen_and_repeat'].includes(rules.value?.task_type ?? ''))
const sessionExam = computed(() => questionMeta.value?.exam.toUpperCase() ?? practice.selectedQuestion.exam)
const sessionTask = computed(() => {
  const names: Record<string, string> = { ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3', listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview' }
  return questionMeta.value ? names[questionMeta.value.task_type] ?? questionMeta.value.task_type : practice.selectedQuestion.task
})
const sessionTopic = computed(() => questionMeta.value?.topic ?? practice.selectedQuestion.titleZh)
const sessionCues = computed(() => questionMeta.value?.scoring_points ?? practice.selectedQuestion.cue)

function stopTimer() {
  if (timer) clearInterval(timer)
  timer = undefined
}
function stopTracks() {
  stream.value?.getTracks().forEach((track) => track.stop())
  stream.value = null
}
function stopPromptAudio() {
  promptAudio.value?.pause()
  promptAudio.value = null
  promptPlaying.value = false
}
function clearRecording() {
  if (recordingUrl.value) URL.revokeObjectURL(recordingUrl.value)
  recordingUrl.value = ''
  recordedBlob.value = null
}
function playPromptAudio() {
  if (!promptAudioUrl.value || promptPlaying.value || (rules.value?.task_type === 'listen_and_repeat' && promptPlayed.value)) return
  stopPromptAudio()
  const audio = new Audio(promptAudioUrl.value)
  promptAudio.value = audio
  promptPlaying.value = true
  promptPlayed.value = true
  audio.onended = stopPromptAudio
  audio.onerror = () => {
    stopPromptAudio()
    errorMessage.value = '题目音频播放失败，请检查网络后重试。'
  }
  void audio.play().catch(() => {
    stopPromptAudio()
    errorMessage.value = '浏览器阻止了音频播放，请再次点击播放。'
  })
}
function startTimer() {
  stopTimer()
  timer = setInterval(() => {
    if (remaining.value > 0) remaining.value -= 1
    if (stage.value === 'recording') elapsed.value += 1
    if (remaining.value <= 0) {
      if (stage.value === 'preparing') void beginRecording()
      else if (stage.value === 'recording') void finishPractice()
    }
  }, 1000)
}
async function loadSession() {
  stopTimer()
  stopPromptAudio()
  clearRecording()
  recordingAttempt.value = 1
  promptPlayed.value = false
  stage.value = 'preparing'
  errorMessage.value = ''
  sessionTerminal.value = false
  sessionReady.value = false
  try {
    const id = String(route.params.sessionId)
    const isExisting = id !== 'new' && /^[0-9a-f-]{36}$/i.test(id)
    const session = isExisting
      ? await getPracticeSession(id)
      : await createPracticeSession(practice.selectedQuestion.id, practice.mode)
    if (!isExisting) window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}#/practice/${session.id}`)
    sessionId.value = session.id
    sessionResponses.value = session.responses
    currentItemIndex.value = Math.max(0, session.responses.findIndex((response) => response.status !== 'submitted'))
    rules.value = session.rules_snapshot
    questionMeta.value = session.question
    const activeStatuses = ['ready', 'preparing', 'recording', 'uploading']
    if (isExisting && session.mode === 'strict' && activeStatuses.includes(session.status)) {
      await cancelPracticeSession(session.id, 'refresh')
      sessionTerminal.value = true
      stage.value = 'error'
      errorMessage.value = '严格模式已因页面刷新中断，本次会话不能继续。请返回题库重新开始。'
      return
    }
    if (isExisting && !activeStatuses.includes(session.status)) {
      sessionTerminal.value = true
      stage.value = 'error'
      errorMessage.value = `本次会话已结束（${session.status}），不能继续作答。`
      return
    }
    if (!responseId.value) throw new Error('会话没有可作答的 response')
    remaining.value = currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds
    sessionReady.value = true
    startTimer()
    activity.start('practice')
  } catch (error) {
    stage.value = 'error'
    errorMessage.value = error instanceof Error ? error.message : '无法创建练习会话，请检查服务连接。'
  }
}
async function beginRecording() {
  if (stage.value === 'uploading') return
  stopTimer()
  errorMessage.value = ''
  if (promptAudioUrl.value && !promptPlayed.value) {
    playPromptAudio()
    return
  }
  stopPromptAudio()
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('当前浏览器不支持麦克风采集，请使用 Chrome 或 Edge。')
    stream.value = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } })
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].find((type) => MediaRecorder.isTypeSupported(type))
    if (!mimeType) throw new Error('当前浏览器不支持 WebM 或 OGG 录音。')
    chunks.value = []
    recorder.value = new MediaRecorder(stream.value, { mimeType })
    recorder.value.ondataavailable = (event) => { if (event.data.size) chunks.value.push(event.data) }
    recorder.value.start(1000)
    void startRealtime()
    stage.value = 'recording'
    remaining.value = currentRule.value?.speak_seconds ?? practice.selectedQuestion.responseSeconds
    elapsed.value = 0
    startTimer()
  } catch (error) {
    stopTracks()
    stage.value = 'error'
    errorMessage.value = error instanceof Error ? error.message : '麦克风不可用，请检查权限。'
  }
}
function startRealtime() {
  if (!auth.isRealSession || !sessionId.value || realtimeReconnect.value) return
  realtimeError.value = ''
  realtimeClosed.value = false
  realtimeReconnect.value = new RealtimeReconnect(connectRealtime, (message) => { realtimeError.value = message })
  void realtimeReconnect.value.start()
}
async function connectRealtime() {
  const socket = await openRealtimeSession(sessionId.value, async (event) => {
    const data = event.data as Record<string, any>
    if (strictMonologue.value && (event.action === '__binary__' || event.action.startsWith('output.transcript.') || event.action.startsWith('response.audio.'))) return
    if (event.action === '__binary__') {
      await pcmPlayer.value?.enqueue(data.bytes as ArrayBuffer)
      coachState.value = '考官说话中'
      return
    }
    if (event.action === 'session_attached') coachState.value = '正在倾听'
    if (event.action === 'response.audio.context') pcmPlayer.value?.setContext(data as any)
    if (event.action === 'response.audio.done') pcmPlayer.value?.markDone(data as any)
    if (event.action === 'response.audio.stop' || event.action === 'response.interrupted') {
      pcmPlayer.value?.stop(data.run_id, data.turn_id)
      coachState.value = '正在倾听'
      if (event.action === 'response.interrupted') subtitleLines.value = []
    }
    if (event.action === 'input.transcript.updated' || event.action === 'input.transcript.done' || event.action === 'input.transcript.revised') {
      subtitleLines.value = [String(data.text ?? '')]
    }
    if (event.action === 'output.transcript.updated' || event.action === 'output.transcript.done') {
      subtitleLines.value = [...subtitleLines.value, String(data.text ?? '')]
    }
    if (event.action === 'session.closed') {
      coachState.value = '会话已结束'
      realtimeClosed.value = true
      realtimeReconnect.value?.stop()
    }
    if (event.action === 'error') realtimeError.value = '实时连接异常，正在尝试重连。'
  })
  realtimeSocket.value = socket
  pcmPlayer.value = await replacePcmPlayer(pcmPlayer.value, () => new PcmPlayer((receipt) => {
    if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(receipt))
  }))
  socket.onerror = () => { realtimeError.value = '实时连接异常，等待重连。' }
  socket.onclose = () => {
    if (realtimeSocket.value !== socket) return
    realtimeSocket.value = null
    const currentCapture = capture.value
    capture.value = null
    if (currentCapture) void currentCapture.stop()
    realtimeReconnect.value?.handleDisconnect()
  }
  capture.value = await startCapture(socket)
}
async function stopRealtime() {
  realtimeReconnect.value?.stop()
  realtimeReconnect.value = null
  if (capture.value) {
    await capture.value.stop()
    capture.value = null
  }
  if (realtimeSocket.value) {
    if (realtimeSocket.value.readyState === WebSocket.OPEN) {
      realtimeSocket.value.send(JSON.stringify({ action: 'session.close' }))
      const started = Date.now()
      while (!realtimeClosed.value && Date.now() - started < 5000) {
        await new Promise((resolve) => setTimeout(resolve, 50))
      }
    }
    realtimeSocket.value.onclose = null
    realtimeSocket.value.close()
    realtimeSocket.value = null
  }
  if (pcmPlayer.value) {
    await pcmPlayer.value.close()
    pcmPlayer.value = null
  }
}
function stopRecorder(): Promise<Blob> {
  return new Promise((resolve) => {
    if (!recorder.value || recorder.value.state === 'inactive') {
      resolve(new Blob(chunks.value, { type: recorder.value?.mimeType || 'audio/webm' }))
      return
    }
    recorder.value.onstop = () => resolve(new Blob(chunks.value, { type: recorder.value?.mimeType || 'audio/webm' }))
    recorder.value.stop()
  })
}
async function finishPractice() {
  if (stage.value !== 'recording' && stage.value !== 'review') return
  stopTimer()
  errorMessage.value = ''
  try {
    const blob = recordedBlob.value ?? await stopRecorder()
    await stopRealtime()
    stopTracks()
    if (!blob.size) throw new Error('没有检测到有效录音，请重新作答。')
    if (sessionMode.value === 'guided' && stage.value === 'recording' && !recordedBlob.value) {
      clearRecording()
      recordedBlob.value = blob
      recordingUrl.value = URL.createObjectURL(blob)
      stage.value = 'review'
      return
    }
    stage.value = 'uploading'
    await uploadAndSubmit(responseId.value, blob)
    sessionResponses.value[currentItemIndex.value].status = 'submitted'
    if (currentItemIndex.value + 1 < (rules.value?.items.length ?? 1)) {
      currentItemIndex.value += 1
      clearRecording()
      recordingAttempt.value = 1
      stage.value = 'preparing'
      promptPlayed.value = false
      remaining.value = currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds
      startTimer()
      return
    }
    activity.completePractice(sessionId.value)
    await router.push(`/analysis/${sessionId.value}`)
  } catch (error) {
    stage.value = 'error'
    errorMessage.value = error instanceof Error ? error.message : '录音上传失败，请重试。'
  }
}
function retryRecording() {
  if (sessionMode.value !== 'guided') return
  clearRecording()
  recordingAttempt.value += 1
  chunks.value = []
  stage.value = 'recording'
  void beginRecording()
}
function retryFinish() {
  if (recordedBlob.value || (recorder.value && chunks.value.length)) {
    stage.value = 'recording'
    void finishPractice()
  } else void beginRecording()
}
function confirmExit() {
  if (stage.value === 'uploading') return
  showExit.value = true
}
async function exitPractice() {
  showExit.value = false
  try {
    if (auth.isRealSession && sessionId.value && !sessionTerminal.value) await cancelPracticeSession(sessionId.value, 'exit')
    await stopRealtime()
    stopTracks()
    await router.push('/questions')
  } catch (error) {
    stage.value = 'error'
    errorMessage.value = error instanceof Error ? error.message : '退出会话失败，请检查网络后重试。'
  }
}
onMounted(loadSession)
onUnmounted(() => {
  stopTimer()
  stopPromptAudio()
  clearRecording()
  void stopRealtime()
  if (recorder.value && recorder.value.state !== 'inactive') recorder.value.stop()
  stopTracks()
  activity.stop('practice')
})
</script>

<template>
  <div class="practice-page">
    <header class="practice-header">
      <BrandLogo inverse />
      <div class="practice-header__status"><span><Wifi :size="14" /> {{ auth.isRealSession ? 'Supabase 已连接' : '本地演示' }}</span><i /><span>{{ sessionMode === 'strict' ? '严格模式' : '引导模式' }}</span><span class="demo-label">{{ auth.isRealSession ? '真实服务' : '界面演示' }}</span></div>
      <button class="exit-button" aria-label="退出练习" @click="confirmExit"><X :size="18" /><span>退出练习</span></button>
    </header>

    <main class="practice-main">
      <div class="practice-context"><span>{{ sessionExam }} · {{ sessionTask }}</span><i /><span>{{ practice.isRetry ? `针对复练 · ${practice.focus}` : sessionTopic }}</span><template v-if="(rules?.items.length ?? 1) > 1"><i /><span>第 {{ itemPosition }} 项</span></template></div>
      <div class="practice-coach"><AvatarScene compact :speaking="coachState === '考官说话中'" :status="stage === 'uploading' ? '正在整理作答' : stage === 'review' ? '等待确认' : stage === 'preparing' ? '准备题目' : stage === 'error' ? '连接异常' : coachState" /></div>
      <section v-if="stage !== 'uploading' && stage !== 'error'" class="question-stage">
        <p class="question-stage__label">{{ stage === 'preparing' ? 'READ & PREPARE' : 'YOUR RESPONSE' }}</p>
        <h1>{{ promptText }}</h1><p class="question-stage__zh">{{ sessionTopic }}</p>
        <div class="cue-list"><span v-for="(cue, index) in sessionCues" :key="cue"><i>{{ index + 1 }}</i>{{ cue }}</span></div>
      </section>

      <section v-if="stage === 'preparing' && sessionReady" class="record-stage">
        <div class="prep-note"><Clock3 :size="16" /> 准备时间 · 可以记下关键词，但不要写完整句子</div>
        <div class="timer-ring" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>准备剩余</span></div></div>
        <p class="record-stage__hint">准备结束后将自动请求麦克风并开始录音</p>
        <button v-if="promptAudioUrl" class="button button--secondary" :disabled="promptPlaying || (rules?.task_type === 'listen_and_repeat' && promptPlayed)" @click="playPromptAudio"><Headphones :size="17" />{{ promptPlaying ? '正在播放题目音频' : rules?.task_type === 'listen_and_repeat' && promptPlayed ? '题目音频已播放一次' : '播放题目音频' }}</button>
        <button class="button button--lime button--large" @click="beginRecording"><Mic2 :size="18" /> 我准备好了，开始作答 <ArrowRight :size="17" /></button>
        <span class="demo-hint">真实练习会创建会话；准备计时来自服务端题目规则</span>
      </section>

      <section v-else-if="stage === 'recording'" class="record-stage recording-stage">
        <div class="recording-label"><i /> 正在录音 <span>请自然表达，不必追求完美</span></div>
        <div class="timer-ring timer-ring--recording" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>作答剩余</span></div></div>
        <div class="live-transcript" aria-live="polite"><div><span class="transcript-dot" /> {{ realtimeSocket ? '实时字幕' : '真实录音' }} <small>{{ realtimeSocket ? '来自 MOSS 实际事件' : '本地 ASR 将在上传后转写' }}</small></div><p v-if="!subtitleLines.length">正在聆听，开口后字幕会显示在这里…</p><p v-for="line in subtitleLines" :key="line">{{ line }}</p><p v-if="realtimeError" class="realtime-note" role="status">{{ realtimeError }}</p></div>
        <button class="finish-button" @click="finishPractice"><Square :size="16" fill="currentColor" /> 结束作答并提交</button>
        <p class="strict-note"><ShieldCheck :size="13" />{{ sessionMode === 'strict' ? '严格模式不可暂停或重录，计时结束会自动提交已录内容' : '引导模式将在作答后提供提示与追问' }}</p>
      </section>

      <section v-else-if="stage === 'preparing' && !sessionReady" class="upload-stage"><span class="upload-icon"><LoaderCircle :size="32" class="spin" /></span><h1>正在恢复练习会话</h1><p>正在读取题目规则和每个子题的响应，请稍候。</p></section>
      <section v-else-if="stage === 'review'" class="record-stage">
        <h2>本项试录完成</h2>
        <p class="record-stage__hint">第 {{ recordingAttempt }} 次录制。请先回放，再决定重录或上传；重录不会创建分析任务。</p>
        <audio :src="recordingUrl" controls aria-label="本项录音回放" />
        <div class="review-actions"><button class="button button--secondary" @click="retryRecording">重录本项</button><button class="button button--lime" @click="finishPractice">确认并上传本项</button></div>
      </section>
      <section v-else-if="stage === 'uploading'" class="upload-stage"><span class="upload-icon"><LoaderCircle :size="32" class="spin" /></span><h1>第 {{ itemPosition }} 项作答完成，正在安全提交</h1><p>正在上传真实录音，全部子题完成后才会创建分析任务，请保持当前页面打开。</p><div><Check :size="15" /> 录音已在本机完成 <span>上传中</span></div></section>
      <section v-else class="upload-stage error-stage" role="alert"><span class="upload-icon"><CircleAlert :size="32" /></span><h1>暂时无法完成真实练习</h1><p>{{ errorMessage }}</p><div><button class="button button--lime" v-if="sessionId && !sessionTerminal" @click="retryFinish">重试上传</button><button class="button button--lime" v-else-if="!sessionTerminal" @click="loadSession">重新创建会话</button><RouterLink v-if="sessionTerminal" class="button button--lime" to="/questions">返回题库</RouterLink><RouterLink class="button button--secondary" to="/report/demo-report">查看本地演示报告</RouterLink></div></section>
    </main>

    <footer class="practice-footer"><span><Headphones :size="14" /> 建议佩戴耳机，减少回声</span><span><CircleAlert :size="14" /> {{ activity.isTracking ? '有效练习计时中 · 页面隐藏或失焦会自动暂停' : activity.pageVisible ? '窗口失焦 · 计时已暂停' : '页面隐藏 · 计时已暂停' }}</span></footer>

    <Teleport to="body"><div v-if="showExit" class="exit-backdrop"><section class="exit-dialog" role="dialog" aria-modal="true" aria-labelledby="exit-title"><button class="icon-button exit-dialog__close" aria-label="关闭退出确认" @click="showExit = false"><X :size="18" /></button><span class="exit-dialog__icon"><CircleAlert :size="24" /></span><h2 id="exit-title">确定退出这次练习？</h2><p>{{ sessionMode === 'strict' ? '严格模式下，中途退出不会生成报告，不能接着当前计时继续。' : '中途退出不会上传当前录音或生成报告。' }}</p><div><button class="button button--secondary" @click="showExit = false">继续练习</button><button class="button button--danger-solid" @click="exitPractice">确认退出</button></div></section></div></Teleport>
  </div>
</template>

<style scoped>
.practice-page { min-height: 100vh; display: flex; flex-direction: column; color: white; background: #153e34; }
.practice-header { height: 76px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(20px, 4vw, 55px); border-bottom: 1px solid rgba(255,255,255,.09); }
.practice-header__status { display: flex; align-items: center; gap: 12px; color: #b8cdc2; font-size: 10px; }
.practice-header__status > span { display: inline-flex; align-items: center; gap: 5px; }
.practice-header__status > i { width: 3px; height: 3px; border-radius: 50%; background: #78988a; }
.demo-label { padding: 4px 7px; border: 1px solid rgba(255,255,255,.13); border-radius: 99px; }
.exit-button { display: inline-flex; align-items: center; gap: 6px; padding: 8px 0; border: 0; color: #b8cdc2; background: transparent; font-size: 10px; cursor: pointer; }
.exit-button:hover { color: white; }
.practice-main { width: min(100% - 40px, 940px); flex: 1; margin: 0 auto; padding: 32px 0 40px; }
.practice-context { display: flex; align-items: center; justify-content: center; gap: 10px; color: #9fb8ab; font-size: 9px; font-weight: 600; letter-spacing: .6px; }
.practice-context i { width: 3px; height: 3px; border-radius: 50%; background: #668b7b; }
.practice-coach { position: fixed; top: 105px; left: 22px; z-index: 3; width: 235px; }
.question-stage { max-width: 760px; margin: 29px auto 0; text-align: center; }
.question-stage__label { color: var(--lime); font-size: 9px; font-weight: 700; letter-spacing: 2px; }
.question-stage h1 { margin-top: 14px; color: white; font-family: var(--font-editorial); font-size: clamp(28px, 4vw, 42px); font-weight: 450; line-height: 1.2; letter-spacing: -.7px; }
.question-stage__zh { margin-top: 9px; color: #b4c9be; font-size: 12px; }
.cue-list { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px 17px; margin-top: 22px; }
.cue-list span { display: inline-flex; align-items: center; gap: 6px; color: #aac0b4; font-family: var(--font-editorial); font-size: 10px; }
.cue-list i { width: 16px; height: 16px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid #527366; border-radius: 50%; font-family: var(--font-sans); font-size: 8px; font-style: normal; }
.record-stage { display: flex; flex-direction: column; align-items: center; margin-top: 28px; }
.prep-note { display: flex; align-items: center; gap: 6px; color: #a9c0b5; font-size: 10px; }
.timer-ring { width: 146px; height: 146px; display: flex; align-items: center; justify-content: center; margin-top: 24px; border-radius: 50%; transform: rotate(-90deg); }
.timer-ring > div { width: 132px; height: 132px; display: flex; flex-direction: column; align-items: center; justify-content: center; border-radius: 50%; background: #153e34; transform: rotate(90deg); }
.timer-ring strong { color: white; font-size: 37px; font-weight: 450; font-variant-numeric: tabular-nums; letter-spacing: -1.5px; }
.timer-ring span { margin-top: 3px; color: #91ad9e; font-size: 9px; }
.record-stage__hint { margin: 14px 0 20px; color: #9ab3a6; font-size: 10px; }
.review-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; margin-top: 20px; }
.button--large { min-height: 48px; padding: 0 22px; }
.demo-hint { margin-top: 12px; color: #6f9382; font-size: 8px; }
.recording-stage { margin-top: 21px; }
.recording-label { display: flex; align-items: center; gap: 6px; color: #f0b9a7; font-size: 10px; font-weight: 650; }
.recording-label > i { width: 7px; height: 7px; border-radius: 50%; background: #f08a6d; box-shadow: 0 0 0 5px rgba(240,138,109,.1); animation: pulse 1.5s infinite; }
.recording-label span { margin-left: 7px; color: #94b0a1; font-weight: 400; }
.timer-ring--recording { width: 118px; height: 118px; margin-top: 17px; }
.timer-ring--recording > div { width: 106px; height: 106px; }
.timer-ring--recording strong { font-size: 30px; }
.live-transcript { width: min(100%, 670px); min-height: 94px; padding: 14px 18px; border: 1px solid rgba(255,255,255,.09); border-radius: 11px; background: rgba(255,255,255,.035); }
.live-transcript > div { display: flex; align-items: center; gap: 6px; margin-bottom: 8px; color: #a9c0b4; font-size: 8px; }
.live-transcript small { margin-left: auto; color: #6f9382; }
.transcript-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--lime); }
.live-transcript p { color: #d9e5de; font-family: var(--font-editorial); font-size: 12px; line-height: 1.65; }
.live-transcript .realtime-note { margin-top: 8px; color: #f0b9a7; font-family: var(--font-sans); font-size: 10px; }
.finish-button { display: inline-flex; align-items: center; gap: 8px; margin-top: 18px; padding: 12px 19px; border: 1px solid #f3b09b; border-radius: 9px; color: #173e34; background: #f3b09b; font-size: 11px; font-weight: 700; cursor: pointer; }
.finish-button:hover { background: #ffc1ac; }
.strict-note { display: flex; align-items: center; gap: 5px; margin-top: 10px; color: #83a193; font-size: 8px; }
.upload-stage { min-height: 60vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.upload-icon { display: inline-flex; padding: 20px; border-radius: 50%; color: var(--lime); background: rgba(221,246,111,.08); }
.upload-stage h1 { margin-top: 24px; color: white; font-size: 26px; }
.upload-stage > p { max-width: 650px; margin-top: 10px; color: #a7beb2; font-size: 12px; line-height: 1.8; }
.upload-stage > div { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; margin-top: 25px; }
.error-stage .button--secondary { color: white; border-color: rgba(255,255,255,.25); background: rgba(255,255,255,.08); }
.practice-footer { display: flex; align-items: center; justify-content: space-between; padding: 16px clamp(20px, 4vw, 55px); border-top: 1px solid rgba(255,255,255,.07); color: #729485; font-size: 8px; }
.practice-footer span { display: flex; align-items: center; gap: 5px; }
.exit-backdrop { position: fixed; inset: 0; z-index: 100; display: flex; align-items: center; justify-content: center; padding: 20px; background: rgba(6,25,19,.7); backdrop-filter: blur(5px); }
.exit-dialog { position: relative; width: min(100%, 420px); padding: 32px; border-radius: 18px; color: var(--ink); background: white; text-align: center; }
.exit-dialog__close { position: absolute; top: 10px; right: 10px; }
.exit-dialog__icon { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: #fff0eb; }
.exit-dialog h2 { margin-top: 17px; font-size: 20px; }
.exit-dialog p { margin-top: 10px; color: var(--text-soft); font-size: 12px; line-height: 1.8; }
.exit-dialog > div { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 24px; }
.spin { animation: spin 1s linear infinite; }
@keyframes pulse { 50% { opacity: .45; } }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1350px) { .practice-coach { width: 185px; left: 10px; } }
@media (max-width: 1100px) { .practice-coach { position: relative; top: auto; left: auto; width: 240px; margin: -8px auto -22px; } }
@media (max-width: 650px) { .practice-header { height: 65px; } .practice-header__status > span:not(.demo-label), .practice-header__status > i { display: none; } .exit-button span { display: none; } .practice-main { width: min(100% - 32px, 940px); padding-top: 24px; } .question-stage { margin-top: 24px; } .question-stage h1 { font-size: 29px; } .cue-list { gap: 8px 12px; } .strict-note { max-width: 300px; align-items: flex-start; text-align: center; line-height: 1.6; } .practice-footer { justify-content: center; } .practice-footer span:last-child { display: none; } }
@media (prefers-reduced-motion: reduce) { .spin, .recording-label > i { animation: none; } }
</style>
