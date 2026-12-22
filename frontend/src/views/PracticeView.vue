<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, CircleAlert, Clock3, Headphones, Keyboard, LoaderCircle, Mic2, ShieldCheck, Square, X } from '@lucide/vue'
import ExaminerAvatar from '../components/ExaminerAvatar.vue'
import BaseModal from '../components/BaseModal.vue'
import StateNotice from '../components/StateNotice.vue'
import examinerPhoto from '../assets/examiners/emma.webp'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'
import { createPracticeSession, getPracticeSession, submitResponse, submitTextResponse, uploadAndSubmit, cancelPracticeSession, type PracticeRules, type PracticeSession, type UploadStage } from '../api/practice'
import { openRealtimeSession, RealtimeReconnect, replacePcmPlayer, waitForAttach } from '../audio/realtime'
import { startCapture } from '../audio/startCapture'
import { PcmPlayer } from '../audio/PcmPlayer'
import { clearDeviceReadiness } from '../lib/deviceReadiness'

type RealtimeState = 'off' | 'connecting' | 'connected' | 'reconnecting' | 'degraded' | 'closed'
type ErrorKind = 'session' | 'mic' | 'upload' | 'exit'

const route = useRoute()
const router = useRouter()
const practice = usePracticeStore()
const activity = useActivityStore()
const auth = useAuthStore()
const stage = ref<'preparing' | 'recording' | 'typing' | 'review' | 'uploading' | 'error'>('preparing')
const remaining = ref(practice.selectedQuestion.prepSeconds || 3)
const elapsed = ref(0)
const showExit = ref(false)
const sessionId = ref('')
const currentItemIndex = ref(0)
const sessionResponses = ref<PracticeSession['responses']>([])
const rules = ref<PracticeRules | null>(null)
const questionMeta = ref<PracticeSession['question'] | null>(null)
const errorMessage = ref('')
const errorKind = ref<ErrorKind>('session')
const sessionTerminal = ref(false)
const sessionReady = ref(false)
const finishing = ref(false)
const startingRecording = ref(false)
const uploadedResponseId = ref('')
const stream = ref<MediaStream | null>(null)
const recorder = ref<MediaRecorder | null>(null)
const chunks = ref<Blob[]>([])
const recordedBlob = ref<Blob | null>(null)
const recordingUrl = ref('')
const recordingAttempt = ref(1)
const realtimeSocket = ref<WebSocket | null>(null)
const realtimeReconnect = ref<RealtimeReconnect | null>(null)
const realtimeClosed = ref(false)
const realtimeState = ref<RealtimeState>('off')
const pcmPlayer = ref<PcmPlayer | null>(null)
const capture = ref<{ stop: () => Promise<void> } | null>(null)
const realtimeError = ref('')
const coachState = ref('正在倾听')
const subtitleUser = ref('')
const subtitleExaminer = ref('')
const uploadStage = ref<UploadStage | 'idle'>('idle')
const announcement = ref('')
const promptPlayed = ref(false)
const promptPlaying = ref(false)
const promptError = ref('')
const promptAudio = ref<HTMLAudioElement | null>(null)
const textAnswer = ref('')
const textSubmitting = ref(false)
const textError = ref('')
const textInput = ref<HTMLTextAreaElement | null>(null)
let timer: ReturnType<typeof setInterval> | undefined
let realtimeGeneration = 0
let loadGeneration = 0
let componentAlive = true
let timerDeadline = 0
let tenAnnounced = false

const currentRule = computed(() => rules.value?.items[currentItemIndex.value])
const responseId = computed(() => sessionResponses.value[currentItemIndex.value]?.id ?? '')
const totalItems = computed(() => rules.value?.items.length ?? 1)
const itemPosition = computed(() => `${currentItemIndex.value + 1} / ${totalItems.value}`)
const totalSeconds = computed(() => stage.value === 'preparing' ? (currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds) : (currentRule.value?.speak_seconds ?? practice.selectedQuestion.responseSeconds))
const timeLabel = computed(() => `${String(Math.floor(remaining.value / 60)).padStart(2, '0')}:${String(remaining.value % 60).padStart(2, '0')}`)
const elapsedLabel = computed(() => `${String(Math.floor(elapsed.value / 60)).padStart(2, '0')}:${String(elapsed.value % 60).padStart(2, '0')}`)
const progress = computed(() => Math.max(0, Math.min(100, ((totalSeconds.value - remaining.value) / Math.max(1, totalSeconds.value)) * 100)))
const ringStyle = computed(() => ({ background: `conic-gradient(var(--lime) ${progress.value * 3.6}deg, rgba(255,255,255,.1) 0deg)` }))
const promptText = computed(() => currentRule.value?.prompt_text ?? practice.selectedQuestion.title)
const promptAudioUrl = computed(() => {
  const path = currentRule.value?.prompt_audio_path
  if (!path) return ''
  const base = String(import.meta.env.VITE_SUPABASE_URL ?? '').replace(/\/$/, '')
  return `${base}/storage/v1/object/public/${path}`
})
const sessionMode = computed(() => rules.value?.mode ?? practice.mode)
const strictMonologue = computed(() => sessionMode.value === 'strict' && ['ielts_part_2', 'listen_and_repeat'].includes(rules.value?.task_type ?? ''))
const sessionExam = computed(() => questionMeta.value?.exam.toUpperCase() ?? practice.selectedQuestion.exam)
const sessionTask = computed(() => {
  const names: Record<string, string> = { ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3', listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview' }
  return questionMeta.value ? names[questionMeta.value.task_type] ?? questionMeta.value.task_type : practice.selectedQuestion.task
})
const sessionCues = computed(() => questionMeta.value?.scoring_points ?? practice.selectedQuestion.cue)
const stageLabel = computed(() => {
  if (stage.value === 'preparing') return rules.value?.task_type === 'listen_and_repeat' ? '聆听与准备' : '准备题目'
  if (stage.value === 'typing') return '文字作答'
  return '你的回答'
})
const subtitleLines = computed(() => [subtitleUser.value, subtitleExaminer.value].map((line) => line.trim()).filter(Boolean))
const coachSpeaking = computed(() => stage.value === 'recording' && realtimeState.value === 'connected' && coachState.value === '考官说话中')
const coachStatus = computed(() => {
  if (stage.value === 'uploading') return '正在整理作答'
  if (stage.value === 'review') return '等待确认'
  if (stage.value === 'typing') return '正在阅读回答'
  if (stage.value === 'preparing') return sessionReady.value ? '准备题目' : '准备中'
  if (stage.value === 'error') return '遇到问题'
  if (realtimeState.value === 'connected') return coachState.value
  if (realtimeState.value === 'connecting') return '连接语音中'
  if (realtimeState.value === 'reconnecting') return '正在恢复连接'
  return '正在倾听'
})
const liveLabel = computed(() => {
  if (realtimeState.value === 'connected') return '实时字幕'
  if (realtimeState.value === 'connecting') return '正在准备实时字幕'
  if (realtimeState.value === 'reconnecting') return '正在恢复连接'
  return '正在录音'
})
const liveDetail = computed(() => {
  if (realtimeState.value === 'connected') return '仅作实时参考，最终以提交后的分析为准'
  if (realtimeState.value === 'reconnecting') return '录音继续中'
  if (realtimeState.value === 'degraded') return '提交后统一转写分析'
  return ''
})
const liveEmptyText = computed(() => {
  if (realtimeState.value === 'connected') return '开始说话后，字幕会显示在这里…'
  if (realtimeState.value === 'connecting') return '正在准备实时字幕，请自然表达…'
  if (realtimeState.value === 'reconnecting') return '正在恢复连接，请继续表达…'
  if (!auth.isRealSession) return '离线演示不会上传或评分。'
  return '正在录音，请继续表达…'
})

function announce(message: string) {
  announcement.value = message
}
function describeMicError(error: unknown) {
  const name = error instanceof Error ? error.name : ''
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError') return '麦克风未授权，请在浏览器地址栏允许麦克风权限后重试，或重新检测设备。'
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') return '未检测到可用的麦克风设备，请连接麦克风后重新检测设备。'
  if (name === 'NotReadableError' || name === 'TrackStartError') return '麦克风被其他程序占用或无法读取，请关闭占用程序后重试或重新检测设备。'
  return error instanceof Error && error.message ? error.message : '麦克风不可用，请检查权限。'
}
function stopTimer() {
  if (timer) clearInterval(timer)
  timer = undefined
  document.removeEventListener('visibilitychange', onTimerVisibility)
}
function onTimerVisibility() {
  if (!document.hidden) syncTimer()
}
function syncTimer() {
  if (!timer) return
  const next = Math.max(0, Math.ceil((timerDeadline - Date.now()) / 1000))
  if (next !== remaining.value) remaining.value = next
  if (stage.value === 'recording') elapsed.value = Math.max(0, totalSeconds.value - remaining.value)
  if (remaining.value === 10 && !tenAnnounced) {
    tenAnnounced = true
    announce(`${stage.value === 'preparing' ? '准备' : '作答'}时间还剩 10 秒`)
  }
  if (remaining.value <= 0) {
    stopTimer()
    if (stage.value === 'preparing' && totalSeconds.value > 0) void beginRecording()
    else if (stage.value === 'recording') void finishPractice()
  }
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
  promptError.value = ''
  const audio = new Audio(promptAudioUrl.value)
  promptAudio.value = audio
  promptPlaying.value = true
  audio.onended = () => {
    stopPromptAudio()
    promptPlayed.value = true
  }
  audio.onerror = () => {
    stopPromptAudio()
    promptPlayed.value = false
    promptError.value = '题目音频播放失败，请检查网络后重试。'
  }
  void audio.play().then(() => {
    promptPlayed.value = true
  }).catch(() => {
    stopPromptAudio()
    promptPlayed.value = false
    promptError.value = '浏览器阻止了音频播放，请再次点击播放。'
  })
}
function startTimer() {
  stopTimer()
  tenAnnounced = false
  if (remaining.value <= 0) return
  timerDeadline = Date.now() + remaining.value * 1000
  timer = setInterval(syncTimer, 250)
  document.addEventListener('visibilitychange', onTimerVisibility)
}
function resetRealtimeUi() {
  subtitleUser.value = ''
  subtitleExaminer.value = ''
  realtimeError.value = ''
  realtimeClosed.value = false
  realtimeState.value = 'off'
  coachState.value = '正在倾听'
}
async function loadSession() {
  const generation = ++loadGeneration
  stopTimer()
  stopPromptAudio()
  clearRecording()
  recordingAttempt.value = 1
  promptPlayed.value = false
  promptError.value = ''
  uploadStage.value = 'idle'
  uploadedResponseId.value = ''
  finishing.value = false
  startingRecording.value = false
  errorKind.value = 'session'
  stage.value = 'preparing'
  errorMessage.value = ''
  textAnswer.value = ''
  textSubmitting.value = false
  textError.value = ''
  sessionTerminal.value = false
  sessionReady.value = false
  resetRealtimeUi()
  announce('正在恢复练习会话')
  try {
    const id = String(route.params.sessionId)
    const isExisting = id !== 'new' && /^[0-9a-f-]{36}$/i.test(id)
    const session = isExisting
      ? await getPracticeSession(id)
      : await createPracticeSession(practice.selectedQuestion.id, practice.mode)
    if (!componentAlive || generation !== loadGeneration) {
      if (!isExisting) void cancelPracticeSession(session.id, 'exit').catch(() => undefined)
      return
    }
    if (!isExisting) window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}#/practice/${session.id}`)
    sessionId.value = session.id
    sessionResponses.value = session.responses
    currentItemIndex.value = Math.max(0, session.responses.findIndex((response) => response.status !== 'submitted'))
    rules.value = session.rules_snapshot
    questionMeta.value = session.question
    const activeStatuses = ['ready', 'preparing', 'recording', 'uploading']
    if (isExisting && session.mode === 'strict' && activeStatuses.includes(session.status)) {
      await cancelPracticeSession(session.id, 'refresh')
      if (!componentAlive || generation !== loadGeneration) return
      sessionTerminal.value = true
      stage.value = 'error'
      errorKind.value = 'session'
      errorMessage.value = '严格模式已因页面刷新中断，本次会话不能继续。请返回题库重新开始。'
      announce('严格模式会话已因刷新中断')
      return
    }
    if (isExisting && !activeStatuses.includes(session.status)) {
      sessionTerminal.value = true
      stage.value = 'error'
      errorKind.value = 'session'
      errorMessage.value = `本次会话已结束（${session.status}），不能继续作答。`
      announce('本次会话已结束')
      return
    }
    if (!responseId.value) throw new Error('会话没有可作答的 response')
    remaining.value = currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds
    sessionReady.value = true
    startTimer()
    activity.start('practice')
    announce(totalItems.value > 1 ? `已进入第 ${currentItemIndex.value + 1} / ${totalItems.value} 题准备阶段` : '已进入准备阶段')
  } catch (error) {
    if (!componentAlive || generation !== loadGeneration) return
    const raw = error instanceof Error && error.message ? error.message : '无法创建练习会话，请检查服务连接。'
    errorMessage.value = raw === 'UNAUTHENTICATED'
      ? (auth.isRealSession ? '登录状态已失效，请重新登录后再开始练习。' : '练习服务未连接，请稍后重试。')
      : raw
    errorKind.value = 'session'
    stage.value = 'error'
    announce('无法开始练习，请查看错误提示')
  }
}
async function beginRecording() {
  if (stage.value === 'uploading' || stage.value === 'review' || finishing.value || startingRecording.value) return
  stopTimer()
  errorMessage.value = ''
  promptError.value = ''
  if (promptAudioUrl.value && !promptPlayed.value) {
    playPromptAudio()
    return
  }
  stopPromptAudio()
  startingRecording.value = true
  try {
    if (!componentAlive) return
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('当前浏览器不支持麦克风采集，请使用 Chrome 或 Edge。')
    const nextStream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
    if (!componentAlive) {
      nextStream.getTracks().forEach((track) => track.stop())
      return
    }
    stream.value = nextStream
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'].find((type) => MediaRecorder.isTypeSupported(type))
    if (!mimeType) throw new Error('当前浏览器不支持 WebM 或 OGG 录音。')
    chunks.value = []
    recorder.value = new MediaRecorder(stream.value, { mimeType })
    recorder.value.ondataavailable = (event) => { if (event.data.size) chunks.value.push(event.data) }
    recorder.value.start(1000)
    resetRealtimeUi()
    void startRealtime()
    stage.value = 'recording'
    remaining.value = currentRule.value?.speak_seconds ?? practice.selectedQuestion.responseSeconds
    elapsed.value = 0
    startTimer()
    announce(`${sessionMode.value === 'strict' ? '严格模式' : '引导模式'}开始作答，${remaining.value} 秒`)
  } catch (error) {
    stopTracks()
    clearDeviceReadiness(auth.user?.email)
    practice.deviceReady = false
    if (!componentAlive) return
    errorKind.value = 'mic'
    stage.value = 'error'
    errorMessage.value = describeMicError(error)
    announce('录音未能开始，请查看错误提示')
  } finally {
    startingRecording.value = false
  }
}
function startRealtime() {
  if (!auth.isRealSession || !sessionId.value || realtimeReconnect.value) return
  realtimeError.value = ''
  realtimeClosed.value = false
  realtimeState.value = 'connecting'
  realtimeGeneration += 1
  const generation = realtimeGeneration
  realtimeReconnect.value = new RealtimeReconnect(() => connectRealtime(generation), (message) => {
    realtimeError.value = message
    if (message.includes('已重连 3 次') || message.includes('上传分析')) realtimeState.value = 'degraded'
    else if (message.includes('正在重连')) realtimeState.value = 'reconnecting'
  })
  void realtimeReconnect.value.start()
}
async function connectRealtime(generation: number) {
  const ensureActive = () => {
    if (generation !== realtimeGeneration) throw new Error('实时连接已取消')
  }
  let attached = false
  let socket: WebSocket | null = null
  socket = await openRealtimeSession(sessionId.value, async (event) => {
    const data = event.data as Record<string, any>
    if (strictMonologue.value && (event.action === '__binary__' || event.action.startsWith('output.transcript.') || event.action.startsWith('response.audio.') || event.action === 'response.interrupted')) return
    if (event.action === '__binary__') {
      try {
        await pcmPlayer.value?.enqueue(data.bytes as ArrayBuffer)
      } catch {
        return
      }
      coachState.value = '考官说话中'
      return
    }
    if (event.action === 'session_attached') {
      attached = true
      coachState.value = '正在倾听'
      realtimeState.value = 'connected'
      realtimeError.value = ''
      if (!announcement.value.includes('作答')) announce('实时连接已建立，考官正在倾听')
      return
    }
    if (event.action === 'response.audio.context') pcmPlayer.value?.setContext(data as any)
    if (event.action === 'response.audio.done') {
      pcmPlayer.value?.markDone(data as any)
      coachState.value = '正在倾听'
    }
    if (event.action === 'response.audio.stop' || event.action === 'response.interrupted') {
      pcmPlayer.value?.stop(data.run_id, data.turn_id)
      coachState.value = '正在倾听'
      if (event.action === 'response.interrupted') subtitleExaminer.value = ''
    }
    if (event.action === 'input.transcript.updated' || event.action === 'input.transcript.done' || event.action === 'input.transcript.revised') {
      subtitleUser.value = String(data.text ?? '')
    }
    if (event.action === 'output.transcript.updated' || event.action === 'output.transcript.done' || event.action === 'output.transcript.revised') {
      subtitleExaminer.value = String(data.text ?? '')
    }
    if (event.action === 'session.closed') {
      coachState.value = '会话已结束'
      realtimeClosed.value = true
      realtimeState.value = 'closed'
      realtimeReconnect.value?.stop()
    }
    if (event.action === 'error') {
      realtimeError.value = '实时连接异常，正在尝试重连。'
    }
  })
  if (generation !== realtimeGeneration) {
    try { socket.close() } catch { /* ignore */ }
    throw new Error('实时连接已取消')
  }
  if (realtimeSocket.value && realtimeSocket.value !== socket) {
    try { realtimeSocket.value.close() } catch { /* ignore */ }
  }
  realtimeSocket.value = socket
  socket.onerror = () => {
    if (attached) realtimeError.value = '实时连接异常，等待重连。'
  }
  socket.onclose = () => {
    if (realtimeSocket.value !== socket) return
    realtimeSocket.value = null
    const currentCapture = capture.value
    capture.value = null
    if (currentCapture) void currentCapture.stop().catch(() => undefined)
    if (!attached || realtimeClosed.value) return
    realtimeState.value = 'reconnecting'
    realtimeReconnect.value?.handleDisconnect()
  }
  pcmPlayer.value = await replacePcmPlayer(pcmPlayer.value, () => new PcmPlayer((receipt) => {
    if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(receipt))
  }))
  let captureHandle: { stop: () => Promise<void> } | null = null
  try {
    ensureActive()
    await waitForAttach(socket)
    ensureActive()
    attached = true
    captureHandle = await startCapture(socket, stream.value)
    ensureActive()
    capture.value = captureHandle
  } catch (error) {
    if (realtimeSocket.value === socket) realtimeSocket.value = null
    socket.onclose = null
    socket.onerror = null
    try { socket.close() } catch { /* ignore */ }
    if (pcmPlayer.value) {
      await pcmPlayer.value.close().catch(() => undefined)
      pcmPlayer.value = null
    }
    if (captureHandle) await captureHandle.stop().catch(() => undefined)
    throw error
  }
}
async function stopRealtime() {
  realtimeGeneration += 1
  realtimeReconnect.value?.stop()
  realtimeReconnect.value = null
  if (capture.value) {
    await capture.value.stop().catch(() => undefined)
    capture.value = null
  }
  const socket = realtimeSocket.value
  if (socket) {
    if (socket.readyState === WebSocket.OPEN && !realtimeClosed.value) {
      try { socket.send(JSON.stringify({ action: 'session.close' })) } catch { /* ignore */ }
      const started = Date.now()
      while (!realtimeClosed.value && socket.readyState === WebSocket.OPEN && Date.now() - started < 5000) {
        await new Promise((resolve) => setTimeout(resolve, 50))
      }
    }
    socket.onclose = null
    socket.onerror = null
    try { socket.close() } catch { /* ignore */ }
    realtimeSocket.value = null
  }
  if (pcmPlayer.value) {
    await pcmPlayer.value.close().catch(() => undefined)
    pcmPlayer.value = null
  }
  if (realtimeState.value === 'connected' || realtimeState.value === 'connecting' || realtimeState.value === 'reconnecting') {
    realtimeState.value = realtimeClosed.value ? 'closed' : 'off'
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
function advanceToNextItem() {
  currentItemIndex.value += 1
  textAnswer.value = ''
  textSubmitting.value = false
  textError.value = ''
  clearRecording()
  recordingAttempt.value = 1
  promptPlayed.value = false
  promptError.value = ''
  uploadedResponseId.value = ''
  uploadStage.value = 'idle'
  errorKind.value = 'session'
  resetRealtimeUi()
  stage.value = 'preparing'
  remaining.value = currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds
  elapsed.value = 0
  announce(`进入第 ${currentItemIndex.value + 1} / ${totalItems.value} 题准备阶段`)
  startTimer()
}
async function switchToTyping() {
  if ((stage.value !== 'preparing' && stage.value !== 'recording') || finishing.value || startingRecording.value) return
  stopTimer()
  stopPromptAudio()
  if (stage.value === 'recording') {
    if (recorder.value) {
      recorder.value.ondataavailable = null
      recorder.value.onstop = null
      if (recorder.value.state !== 'inactive') {
        try { recorder.value.stop() } catch { /* ignore */ }
      }
    }
    await stopRealtime()
    stopTracks()
    chunks.value = []
  }
  stage.value = 'typing'
  textError.value = ''
  announce('已切换到文字作答')
  await nextTick()
  textInput.value?.focus()
}
function switchToVoice() {
  if (stage.value !== 'typing' || textSubmitting.value) return
  textError.value = ''
  stage.value = 'preparing'
  remaining.value = currentRule.value?.prep_seconds ?? practice.selectedQuestion.prepSeconds
  elapsed.value = 0
  resetRealtimeUi()
  if (remaining.value > 0) startTimer()
  announce('已切换回语音作答')
}
async function submitTextAnswer() {
  if (textSubmitting.value || finishing.value || stage.value !== 'typing') return
  const clean = textAnswer.value.trim()
  if (clean.length < 2) {
    textError.value = '请输入完整的英文回答后再提交。'
    return
  }
  textError.value = ''
  textSubmitting.value = true
  announce(`第 ${currentItemIndex.value + 1} 题正在安全提交`)
  try {
    await submitTextResponse(responseId.value, clean)
    sessionResponses.value[currentItemIndex.value].status = 'submitted'
    textAnswer.value = ''
    if (currentItemIndex.value + 1 < totalItems.value) {
      advanceToNextItem()
      return
    }
    activity.completePractice(sessionId.value)
    await router.push(`/analysis/${sessionId.value}`)
  } catch (error) {
    textError.value = error instanceof Error && error.message ? error.message : '文字提交失败，请重试。'
    announce('提交未完成，请查看错误提示并重试')
  } finally {
    textSubmitting.value = false
  }
}
async function finishPractice() {
  if (finishing.value) return
  if (stage.value !== 'recording' && stage.value !== 'review') return
  finishing.value = true
  stopTimer()
  errorMessage.value = ''
  try {
    const blob = recordedBlob.value ?? await stopRecorder()
    await stopRealtime()
    stopTracks()
    if (!blob.size) throw Object.assign(new Error('没有检测到有效录音，请重新作答。'), { kind: 'mic' })
    if (sessionMode.value === 'guided' && stage.value === 'recording' && !recordedBlob.value) {
      clearRecording()
      recordedBlob.value = blob
      recordingUrl.value = URL.createObjectURL(blob)
      stage.value = 'review'
      announce('试录完成，请回放后选择重录或上传')
      return
    }
    stage.value = 'uploading'
    uploadStage.value = 'grant'
    errorKind.value = 'upload'
    announce(`第 ${currentItemIndex.value + 1} 题正在安全提交`)
    const attemptUpload = async () => {
      if (uploadedResponseId.value === responseId.value) {
        uploadStage.value = 'submitting'
        await submitResponse(responseId.value)
      } else {
        await uploadAndSubmit(responseId.value, blob, (nextStage) => {
          uploadStage.value = nextStage
          if (nextStage === 'submitting') uploadedResponseId.value = responseId.value
        })
      }
    }
    try {
      await attemptUpload()
    } catch (error) {
      const message = error instanceof Error ? error.message : ''
      const transient = message.includes('无法连接服务') || message.includes('请求超时')
      if (!transient) throw error
      announce('网络暂时中断，正在自动重试上传一次')
      await new Promise((resolve) => setTimeout(resolve, 800))
      uploadStage.value = 'grant'
      await attemptUpload()
    }
    uploadedResponseId.value = ''
    sessionResponses.value[currentItemIndex.value].status = 'submitted'
    uploadStage.value = 'idle'
    if (currentItemIndex.value + 1 < totalItems.value) {
      advanceToNextItem()
      return
    }
    activity.completePractice(sessionId.value)
    await router.push(`/analysis/${sessionId.value}`)
  } catch (error) {
    uploadStage.value = 'idle'
    stopTracks()
    const kind = (error as { kind?: string } | null)?.kind
    errorKind.value = kind === 'mic' ? 'mic' : 'upload'
    stage.value = 'error'
    errorMessage.value = error instanceof Error && error.message ? error.message : '录音上传失败，请重试。'
    announce('提交未完成，请查看错误提示并重试')
  } finally {
    finishing.value = false
  }
}
function retryRecording() {
  if (finishing.value || sessionMode.value !== 'guided') return
  clearRecording()
  recordingAttempt.value += 1
  chunks.value = []
  stage.value = 'recording'
  void beginRecording()
}
function retryFinish() {
  if (finishing.value || stage.value !== 'error') return
  errorMessage.value = ''
  if (errorKind.value === 'mic') {
    void beginRecording()
    return
  }
  if (recordedBlob.value || (recorder.value && chunks.value.length)) {
    stage.value = 'recording'
    void finishPractice()
  } else void beginRecording()
}
function retryExit() {
  void exitPractice()
}
async function recheckDevice() {
  clearDeviceReadiness(auth.user?.email)
  practice.deviceReady = false
  if (auth.isRealSession && sessionId.value && !sessionTerminal.value) {
    await cancelPracticeSession(sessionId.value, 'exit').catch(() => undefined)
  }
  await stopRealtime()
  stopTracks()
  await router.push('/device-check')
}
function confirmExit() {
  if (stage.value === 'uploading' || finishing.value) return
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
    errorKind.value = 'exit'
    stage.value = 'error'
    errorMessage.value = error instanceof Error && error.message ? error.message : '退出会话失败，请检查网络后重试。'
    announce('退出会话失败，请重试')
  }
}
onMounted(() => { componentAlive = true; void loadSession() })
onUnmounted(() => {
  componentAlive = false
  loadGeneration += 1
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
    <p class="sr-only" aria-live="polite" role="status">{{ announcement }}</p>
    <div class="practice-ambient-bg" aria-hidden="true"><span class="orb orb--1" /><span class="orb orb--2" /><span class="orb orb--3" /></div>
    <img class="practice-ambient-portrait" :src="examinerPhoto" alt="" aria-hidden="true" />
    <header class="practice-header">
      <div class="practice-header__status"><span class="mode-pill">{{ sessionMode === 'strict' ? '严格模式' : '引导模式' }}</span><span v-if="!auth.isRealSession" class="demo-label">离线演示</span></div>
      <button type="button" class="exit-button" aria-label="退出练习" @click="confirmExit"><X :size="18" /><span>退出练习</span></button>
    </header>

    <main class="practice-main">
      <div class="practice-context"><span>{{ sessionExam }} · {{ sessionTask }}</span><template v-if="practice.isRetry"><i /><span>针对复练 · {{ practice.focus }}</span></template><template v-if="totalItems > 1"><i /><span>第 {{ itemPosition }} 题</span></template></div>
      <div v-if="totalItems > 1" class="item-progress" role="progressbar" :aria-valuemin="1" :aria-valuemax="totalItems" :aria-valuenow="currentItemIndex + 1" :aria-label="`多子题进度：第 ${currentItemIndex + 1} / ${totalItems} 题`">
        <i v-for="number in totalItems" :key="number" :class="{ 'is-done': number <= currentItemIndex, 'is-current': number === currentItemIndex + 1 }" />
      </div>
      <div class="practice-coach"><ExaminerAvatar variant="compact" :speaking="coachSpeaking" :status="coachStatus" /></div>
      <section v-if="stage !== 'uploading' && stage !== 'error'" class="question-stage">
        <p class="question-stage__label">{{ stageLabel }}</p>
        <h1>{{ promptText }}</h1>
        <div class="cue-list"><span v-for="(cue, index) in sessionCues" :key="cue"><i>{{ index + 1 }}</i>{{ cue }}</span></div>
      </section>

      <section v-if="stage === 'preparing' && sessionReady" class="record-stage">
        <div class="prep-note"><Clock3 :size="16" /> {{ rules?.task_type === 'listen_and_repeat' ? '聆听与准备 · 每句题目音频只播放一次，可记下关键词' : '准备时间 · 可以记下关键词，但不要写完整句子' }}</div>
        <div class="timer-ring" role="timer" :aria-label="`准备剩余 ${timeLabel}`" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>准备剩余</span></div></div>
        <p class="record-stage__hint">准备结束后将自动开始录音{{ rules?.task_type === 'listen_and_repeat' ? '；请先听完题目音频' : '' }}</p>
        <button v-if="promptAudioUrl" type="button" class="button button--secondary" :disabled="promptPlaying || (rules?.task_type === 'listen_and_repeat' && promptPlayed)" @click="playPromptAudio"><Headphones :size="17" />{{ promptPlaying ? '正在播放题目音频' : rules?.task_type === 'listen_and_repeat' && promptPlayed ? '题目音频已播放一次' : '播放题目音频' }}</button>
        <StateNotice v-if="promptError" class="prompt-error" tone="danger" inline role="alert" :message="promptError" />
        <button type="button" class="button button--lime button--large" :disabled="finishing || startingRecording" @click="beginRecording"><Mic2 :size="18" /> 我准备好了，开始作答 <ArrowRight :size="17" /></button>
        <button type="button" class="text-mode-switch" :disabled="finishing || startingRecording" @click="switchToTyping"><Keyboard :size="15" /> 改用文字作答</button>
      </section>

      <section v-else-if="stage === 'recording'" class="record-stage recording-stage">
        <div class="recording-label" aria-live="polite"><i /> 正在录音 <span>请自然表达，不必追求完美 · 已录 {{ elapsedLabel }}</span></div>
        <div class="timer-ring timer-ring--recording" role="timer" :aria-label="`作答剩余 ${timeLabel}`" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>作答剩余</span></div></div>
        <div class="live-transcript">
          <div>
            <span class="transcript-dot" :class="{ 'is-warn': realtimeState === 'degraded' || realtimeState === 'reconnecting' }" />
            <span>{{ liveLabel }}</span>
            <small>{{ liveDetail }}</small>
          </div>
          <template v-if="subtitleLines.length"><p v-for="(line, index) in subtitleLines" :key="index">{{ line }}</p></template>
          <p v-else>{{ liveEmptyText }}</p>
          <p v-if="realtimeError" class="realtime-note" role="status">{{ realtimeError }}</p>
          <p class="transcript-disclaimer">实时字幕仅作预览，不代表评分。</p>
        </div>
        <button type="button" class="finish-button" :disabled="finishing" @click="finishPractice"><LoaderCircle v-if="finishing" :size="16" class="spin" /><Square v-else :size="16" fill="currentColor" /> {{ finishing ? '正在结束作答…' : '结束作答并提交' }}</button>
        <p class="strict-note"><ShieldCheck :size="13" />{{ sessionMode === 'strict' ? (strictMonologue ? '严格独白模式：考官不会插入追问；不可暂停或重录，计时结束会自动提交已录内容' : '严格模式不可暂停或重录，计时结束会自动提交已录内容') : '引导模式作答后可回放重录，确认后上传并生成反馈' }}</p>
        <button type="button" class="text-mode-switch" :disabled="finishing" @click="switchToTyping"><Keyboard :size="15" /> 改用文字作答</button>
      </section>

      <section v-else-if="stage === 'typing'" class="record-stage typing-stage">
        <div class="typing-card">
          <div class="typing-heading"><span><Keyboard :size="16" /> 文字作答</span><small>与语音作答进入同一分析、证据校验与报告流程；不记录时长与语速</small></div>
          <label class="sr-only" for="typed-answer">文字作答输入</label>
          <textarea id="typed-answer" ref="textInput" v-model="textAnswer" rows="6" maxlength="8000" placeholder="Type your answer in English here…" :disabled="textSubmitting" @keydown.meta.enter.prevent="submitTextAnswer" @keydown.ctrl.enter.prevent="submitTextAnswer" />
          <div class="typing-meta"><span>{{ textAnswer.trim() ? textAnswer.trim().split(/\s+/).length : 0 }} 词 · Ctrl / ⌘ + Enter 提交</span><span>{{ textAnswer.length }} / 8000</span></div>
          <StateNotice v-if="textError" tone="danger" inline role="alert" :message="textError" />
          <div class="typing-actions">
            <button type="button" class="button button--secondary" :disabled="textSubmitting" @click="switchToVoice"><Mic2 :size="16" /> 返回语音作答</button>
            <button type="button" class="button button--lime" :disabled="textSubmitting || textAnswer.trim().length < 2" @click="submitTextAnswer"><LoaderCircle v-if="textSubmitting" :size="16" class="spin" /><ArrowRight v-else :size="16" /> {{ textSubmitting ? '正在安全提交' : '以文字提交' }}</button>
          </div>
        </div>
      </section>

      <section v-else-if="stage === 'preparing' && !sessionReady" class="upload-stage"><span class="upload-icon"><LoaderCircle :size="32" class="spin" /></span><h1>正在准备练习</h1><p>请稍候…</p></section>
      <section v-else-if="stage === 'review'" class="record-stage">
        <h2>试录回放</h2>
        <p class="record-stage__hint">第 {{ recordingAttempt }} 次录制。请先回放，不满意可以重录。</p>
        <audio :src="recordingUrl" controls aria-label="本项录音回放" />
        <div class="review-actions"><button type="button" class="button button--secondary" :disabled="finishing" @click="retryRecording">重录</button><button type="button" class="button button--lime" :disabled="finishing" @click="finishPractice"><LoaderCircle v-if="finishing" :size="15" class="spin" />{{ finishing ? '正在提交…' : '确认并提交' }}</button></div>
      </section>
      <section v-else-if="stage === 'uploading'" class="upload-stage" aria-live="polite">
        <span class="upload-icon"><LoaderCircle :size="32" class="spin" /></span>
        <h1>正在安全提交</h1>
      </section>
      <section v-else class="upload-stage error-stage" role="alert">
        <span class="upload-icon"><CircleAlert :size="32" /></span>
        <h1>暂时无法完成本次练习</h1><p>{{ errorMessage }}</p>
        <div>
          <button v-if="errorKind === 'upload' && sessionId && !sessionTerminal" type="button" class="button button--lime" @click="retryFinish">重试上传</button>
          <button v-else-if="errorKind === 'mic' && sessionReady && !sessionTerminal" type="button" class="button button--lime" @click="retryFinish">重试录音</button>
          <button v-if="errorKind === 'mic'" type="button" class="button button--secondary" @click="recheckDevice">重新检测设备</button>
          <button v-else-if="errorKind === 'session' && !sessionTerminal" type="button" class="button button--lime" @click="loadSession">重新创建会话</button>
          <button v-else-if="errorKind === 'exit'" type="button" class="button button--lime" @click="retryExit">重试退出</button>
          <RouterLink v-if="sessionTerminal || errorKind === 'exit'" class="button button--lime" to="/questions">返回题目列表</RouterLink>
          <RouterLink v-if="!auth.isRealSession" class="button button--secondary" to="/report/demo-report">查看示例报告</RouterLink>
        </div>
      </section>
    </main>

    <footer class="practice-footer"><span><Headphones :size="14" /> 建议佩戴耳机，减少回声</span><span><CircleAlert :size="14" /> {{ activity.isTracking ? '有效练习计时中 · 页面隐藏或失焦会自动暂停' : activity.pageVisible ? '窗口失焦 · 计时已暂停' : '页面隐藏 · 计时已暂停' }}</span></footer>

    <BaseModal :open="showExit" labelledby="exit-title" describedby="exit-desc" size="sm" @close="showExit = false">
      <div class="exit-dialog">
        <span class="exit-dialog__icon"><CircleAlert :size="24" /></span>
        <h2 id="exit-title">确定退出这次练习？</h2>
        <p id="exit-desc">{{ sessionMode === 'strict' ? '严格模式下，中途退出不会生成报告，不能接着当前计时继续。' : '中途退出不会提交当前作答，也不会生成报告。' }}</p>
        <div class="exit-dialog__actions"><button type="button" class="button button--secondary" data-autofocus @click="showExit = false">继续练习</button><button type="button" class="button button--danger-solid" @click="exitPractice">确认退出</button></div>
      </div>
    </BaseModal>
  </div>
</template>

<style scoped>
.practice-page { position: relative; min-height: 100vh; display: flex; flex-direction: column; overflow-x: clip; color: var(--practice-text); background: radial-gradient(120% 90% at 12% 0%, #1d4a3e 0%, transparent 55%), radial-gradient(110% 90% at 88% 12%, #233f3d 0%, transparent 52%), linear-gradient(165deg, #0d2a23 0%, #143a31 48%, #1a3d35 100%); }
.practice-page::before { content: ''; position: absolute; inset: 0; pointer-events: none; opacity: .16; background-image: linear-gradient(rgba(255,255,255,.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.08) 1px, transparent 1px); background-size: 64px 64px; mask-image: radial-gradient(circle at 50% 20%, black, transparent 78%); }
.practice-ambient-bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; filter: blur(70px); }
.orb { position: absolute; border-radius: 50%; opacity: .55; animation: orb-drift 18s ease-in-out infinite alternate; }
.orb--1 { width: 44vw; height: 44vw; top: -18vw; right: -8vw; background: rgba(243, 176, 155, .3); }
.orb--2 { width: 38vw; height: 38vw; bottom: -16vw; left: -10vw; background: rgba(221, 246, 111, .16); animation-delay: -6s; }
.orb--3 { width: 30vw; height: 30vw; top: 36%; left: 36%; background: rgba(160, 138, 220, .2); animation-delay: -12s; }
.practice-ambient-portrait { position: fixed; right: -5vw; bottom: -10vh; z-index: 0; height: 96vh; width: auto; max-width: 56vw; object-fit: cover; object-position: 50% 18%; opacity: .16; filter: saturate(.85) contrast(1.02); mask-image: linear-gradient(to left, black 10%, transparent 88%), linear-gradient(to top, transparent 2%, black 36%); mask-composite: intersect; -webkit-mask-image: linear-gradient(to left, black 10%, transparent 88%), linear-gradient(to top, transparent 2%, black 36%); -webkit-mask-composite: source-in; pointer-events: none; user-select: none; }
.practice-header { position: relative; z-index: 2; height: 76px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(20px, 4vw, 55px); border-bottom: 1px solid rgba(255, 255, 255, .08); background: rgba(8, 24, 19, .22); backdrop-filter: blur(14px); }
.practice-header__status { display: flex; align-items: center; gap: 9px; color: var(--practice-soft); font-size: var(--text-2xs); }
.mode-pill { display: inline-flex; align-items: center; padding: 6px 12px; border: 1px solid rgba(255, 255, 255, .16); border-radius: var(--radius-pill); color: rgba(240, 248, 243, .86); background: rgba(255, 255, 255, .06); font-size: var(--text-2xs); font-weight: 600; letter-spacing: .4px; }
.demo-label { padding: 5px 9px; border: 1px solid var(--practice-chip-border); border-radius: var(--radius-pill); color: var(--practice-soft); }
.exit-button { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-height: 44px; padding: 8px 12px; border: 1px solid transparent; border-radius: var(--radius-pill); color: var(--practice-soft); background: rgba(255, 255, 255, .04); font-size: var(--text-xs); cursor: pointer; transition: background var(--transition-fast), color var(--transition-fast); }
.exit-button:hover { color: var(--practice-text); background: rgba(255, 255, 255, .09); }
.practice-main { position: relative; z-index: 1; width: min(100% - 40px, 940px); flex: 1; margin: 0 auto; padding: 32px 0 44px; }
.practice-context { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; color: rgba(210, 228, 218, .8); font-size: var(--text-xs); font-weight: 600; letter-spacing: .5px; }
.practice-context i { width: 3px; height: 3px; border-radius: 50%; background: rgba(221, 246, 111, .65); }
.item-progress { display: flex; justify-content: center; gap: 5px; margin-top: 12px; }
.item-progress i { width: 22px; height: 4px; border-radius: var(--radius-pill); background: rgba(255, 255, 255, .14); }
.item-progress i.is-done { background: var(--practice-soft); }
.item-progress i.is-current { background: var(--lime); }
.practice-coach { position: fixed; top: 108px; left: 24px; z-index: 3; width: 216px; }
.question-stage { max-width: 760px; margin: 28px auto 0; text-align: center; }
.question-stage__label { color: var(--lime); font-size: var(--text-2xs); font-weight: 700; letter-spacing: 2.2px; }
.question-stage h1 { margin-top: 14px; color: #fff; font-family: var(--font-editorial); font-size: clamp(28px, 4vw, 42px); font-weight: 450; line-height: 1.24; letter-spacing: -.7px; text-shadow: 0 2px 24px rgba(4, 15, 11, .4); text-wrap: balance; }
.cue-list { display: flex; flex-wrap: wrap; justify-content: center; gap: 9px; margin-top: 22px; }
.cue-list span { display: inline-flex; align-items: center; gap: 7px; padding: 7px 12px; border: 1px solid rgba(255, 255, 255, .12); border-radius: var(--radius-pill); color: #c9dbd2; background: rgba(255, 255, 255, .055); font-family: var(--font-editorial); font-size: var(--text-xs); backdrop-filter: blur(10px); }
.cue-list i { width: 17px; height: 17px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid rgba(221, 246, 111, .42); border-radius: 50%; color: var(--lime); font-family: var(--font-sans); font-size: var(--text-2xs); font-style: normal; }
.record-stage { display: flex; flex-direction: column; align-items: center; margin-top: 26px; }
.prep-note { display: flex; align-items: center; gap: 6px; color: #b3c9be; font-size: var(--text-xs); text-align: center; }
.timer-ring { width: 152px; height: 152px; display: flex; align-items: center; justify-content: center; margin-top: 22px; border-radius: 50%; box-shadow: 0 20px 50px rgba(3, 15, 11, .36); transform: rotate(-90deg); }
.timer-ring > div { width: 138px; height: 138px; display: flex; flex-direction: column; align-items: center; justify-content: center; border: 1px solid rgba(255, 255, 255, .1); border-radius: 50%; background: #12342b; transform: rotate(90deg); }
.timer-ring strong { color: #fff; font-size: 38px; font-weight: 450; font-variant-numeric: tabular-nums; letter-spacing: -1.5px; }
.timer-ring span { margin-top: 3px; color: var(--practice-deep); font-size: var(--text-2xs); }
.record-stage__hint { margin: 14px 0 20px; color: var(--practice-muted); font-size: var(--text-xs); text-align: center; }
.prompt-error { width: min(100%, 520px); margin-bottom: 12px; color: var(--practice-accent-text); border-color: rgba(240, 138, 109, .35); background: rgba(240, 138, 109, .12); }
.prompt-error :deep(.state-notice__content strong) { color: var(--practice-accent-text); }
.review-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; margin-top: 20px; }
.button--large { min-height: 48px; padding: 0 22px; font-size: var(--text-md); }
.recording-stage { margin-top: 21px; }
.recording-label { display: flex; align-items: center; gap: 6px; color: var(--practice-accent-text); font-size: var(--text-xs); font-weight: 650; }
.recording-label > i { width: 7px; height: 7px; border-radius: 50%; background: var(--accent-strong); box-shadow: 0 0 0 5px rgba(240, 138, 109, .1); animation: pulse 1.5s infinite; }
.recording-label span { margin-left: 7px; color: #a8c2b5; font-weight: 400; }
.timer-ring--recording { width: 118px; height: 118px; margin-top: 17px; }
.timer-ring--recording > div { width: 104px; height: 104px; }
.timer-ring--recording strong { font-size: 30px; }
.live-transcript { width: min(100%, 700px); min-height: 96px; padding: 15px 18px; border: 1px solid rgba(255, 255, 255, .12); border-radius: var(--radius-xl); background: rgba(255, 255, 255, .055); box-shadow: 0 18px 44px rgba(3, 15, 11, .22); backdrop-filter: blur(18px); }
.live-transcript > div { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; color: #b4c9be; font-size: var(--text-2xs); }
.live-transcript small { margin-left: auto; color: #8eab9c; font-size: var(--text-2xs); }
.transcript-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--lime); box-shadow: 0 0 0 4px rgba(221, 246, 111, .12); }
.transcript-dot.is-warn { background: var(--practice-accent); box-shadow: 0 0 0 4px rgba(240, 138, 109, .12); }
.live-transcript p { color: #e4eee8; font-family: var(--font-editorial); font-size: var(--text-sm); line-height: 1.68; }
.live-transcript .realtime-note { margin-top: 8px; color: var(--practice-accent-text); font-family: var(--font-sans); font-size: var(--text-xs); }
.transcript-disclaimer { margin-top: 10px; padding-top: 8px; border-top: 1px dashed rgba(255, 255, 255, .1); color: #8fa99c !important; font-family: var(--font-sans) !important; font-size: var(--text-2xs) !important; }
.finish-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; margin-top: 18px; padding: 12px 20px; border: 1px solid rgba(243, 176, 155, .5); border-radius: var(--radius-lg); color: #22140f; background: var(--practice-accent); font-size: var(--text-xs); font-weight: 700; cursor: pointer; transition: background var(--transition-fast), transform var(--transition-fast); }
.finish-button:hover:not(:disabled) { background: var(--practice-accent-hover); transform: translateY(-1px); }
.finish-button:disabled { opacity: .6; cursor: wait; }
.strict-note { display: flex; align-items: flex-start; gap: 5px; margin-top: 12px; color: var(--practice-faint); font-size: var(--text-2xs); max-width: 480px; text-align: center; line-height: 1.6; }
.text-mode-switch { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; margin-top: 12px; padding: 0 12px; border: 1px solid rgba(255, 255, 255, .16); border-radius: var(--radius-pill); color: #cfe0d6; background: rgba(255, 255, 255, .05); font-size: var(--text-xs); cursor: pointer; transition: background var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast); }
.text-mode-switch:hover:not(:disabled) { color: var(--lime); border-color: rgba(221, 246, 111, .4); background: rgba(255, 255, 255, .08); }
.text-mode-switch:disabled { opacity: .5; cursor: wait; }
.typing-stage { margin-top: 18px; }
.typing-card { width: min(100%, 720px); padding: 20px; border: 1px solid rgba(255, 255, 255, .13); border-radius: var(--radius-xl); background: rgba(255, 255, 255, .055); box-shadow: 0 20px 50px rgba(3, 15, 11, .26); backdrop-filter: blur(18px); text-align: left; }
.typing-heading { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; margin-bottom: 12px; color: #fff; font-size: var(--text-sm); font-weight: 650; }
.typing-heading > span { display: inline-flex; align-items: center; gap: 6px; color: var(--lime); }
.typing-heading small { color: #93ad9f; font-size: var(--text-2xs); font-weight: 400; }
.typing-card textarea { width: 100%; min-height: 156px; padding: 14px 16px; border: 1px solid rgba(255, 255, 255, .16); border-radius: var(--radius-lg); outline: none; color: #f4faf6; background: rgba(7, 24, 19, .42); font-family: var(--font-editorial); font-size: var(--text-md); line-height: 1.7; resize: vertical; }
.typing-card textarea::placeholder { color: #8aa597; }
.typing-card textarea:focus-visible { border-color: rgba(221, 246, 111, .55); box-shadow: 0 0 0 3px rgba(221, 246, 111, .12); }
.typing-meta { display: flex; justify-content: space-between; gap: 12px; margin-top: 8px; color: #8fa99c; font-size: var(--text-2xs); }
.typing-card :deep(.notice) { margin-top: 12px; color: var(--practice-accent-text); border-color: rgba(240, 138, 109, .35); background: rgba(240, 138, 109, .12); }
.typing-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 10px; margin-top: 16px; }
.typing-actions .button--secondary { color: var(--practice-text); border-color: rgba(255, 255, 255, .22); background: rgba(255, 255, 255, .07); }
.upload-stage { min-height: 60vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.upload-icon { display: inline-flex; padding: 20px; border: 1px solid rgba(221, 246, 111, .2); border-radius: 50%; color: var(--lime); background: rgba(221, 246, 111, .08); box-shadow: 0 0 50px rgba(221, 246, 111, .12); }
.upload-stage h1 { margin-top: 24px; color: var(--practice-text); font-size: 26px; }
.upload-stage > p { max-width: 650px; margin-top: 10px; color: #a7beb2; font-size: var(--text-sm); line-height: 1.8; }
.upload-stage > div { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; margin-top: 25px; }
.error-stage .button--secondary { color: var(--practice-text); border-color: rgba(255, 255, 255, .25); background: rgba(255, 255, 255, .08); }
.error-stage p { overflow-wrap: anywhere; }
.practice-footer { position: relative; z-index: 1; display: flex; align-items: center; justify-content: space-between; padding: 16px clamp(20px, 4vw, 55px); border-top: 1px solid var(--practice-line-soft); color: var(--practice-faint); font-size: var(--text-2xs); }
.practice-footer span { display: flex; align-items: center; gap: 5px; }
.exit-dialog { text-align: center; }
.exit-dialog__icon { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: var(--danger-soft); }
.exit-dialog h2 { margin-top: 17px; font-size: 20px; }
.exit-dialog p { margin-top: 10px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.exit-dialog__actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 24px; }
@keyframes pulse { 50% { opacity: .45; } }
@keyframes orb-drift { from { transform: translate3d(-4%, -3%, 0) scale(1); } to { transform: translate3d(5%, 4%, 0) scale(1.14); } }
@media (max-width: 1350px) { .practice-coach { width: 184px; left: 12px; } .practice-ambient-portrait { opacity: .1; } }
@media (max-width: 1100px) { .practice-coach { position: relative; top: auto; left: auto; width: 210px; margin: 4px auto -2px; } .practice-ambient-portrait { display: none; } }
@media (max-width: 650px) {
  .practice-header { height: 65px; }
  .exit-button span { display: none; }
  .practice-main { width: min(100% - 32px, 940px); padding-top: 24px; }
  .question-stage { margin-top: 8px; }
  .question-stage h1 { font-size: 29px; }
  .cue-list { gap: 8px; }
  .practice-footer { justify-content: center; }
  .practice-footer span:last-child { display: none; }
  .exit-dialog__actions { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) { .recording-label > i, .orb { animation: none; } }
</style>
