<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Check, CircleAlert, Clock3, Headphones, LoaderCircle, Mic2, ShieldCheck, Square, Wifi, X } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import AvatarScene from '../components/AvatarScene.vue'
import { usePracticeStore } from '../stores/practice'
import { useActivityStore } from '../stores/activity'

const router = useRouter()
const practice = usePracticeStore()
const activity = useActivityStore()
const stage = ref<'preparing' | 'recording' | 'uploading'>('preparing')
const remaining = ref(practice.selectedQuestion.prepSeconds || 3)
const elapsed = ref(0)
const showExit = ref(false)
const subtitleCount = ref(0)
const subtitles = [
  'My grandmother taught me how to make dumplings when I was young.',
  'At first it was very difficult, but I kept practicing every weekend.',
  'Now I can prepare a meal for my family, and that makes me feel proud.',
]
const bars = Array.from({ length: 56 }, (_, index) => 8 + ((index * 17 + index * index) % 35))
let timer: ReturnType<typeof setInterval> | undefined
let uploadTimer: ReturnType<typeof setTimeout> | undefined
const totalSeconds = computed(() => stage.value === 'preparing' ? (practice.selectedQuestion.prepSeconds || 3) : practice.selectedQuestion.responseSeconds)
const timeLabel = computed(() => `${String(Math.floor(remaining.value / 60)).padStart(2, '0')}:${String(remaining.value % 60).padStart(2, '0')}`)
const progress = computed(() => Math.max(0, Math.min(100, ((totalSeconds.value - remaining.value) / totalSeconds.value) * 100)))
const ringStyle = computed(() => ({ background: `conic-gradient(var(--lime) ${progress.value * 3.6}deg, rgba(255,255,255,.1) 0deg)` }))

function startTimer() {
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    if (remaining.value > 0) remaining.value -= 1
    if (stage.value === 'recording') {
      elapsed.value += 1
      subtitleCount.value = Math.min(subtitles.length, Math.floor(elapsed.value / 3) + 1)
    }
    if (remaining.value <= 0) {
      if (stage.value === 'preparing') beginRecording()
      else if (stage.value === 'recording') finishPractice()
    }
  }, 1000)
}
function beginRecording() {
  if (timer) clearInterval(timer)
  stage.value = 'recording'
  remaining.value = practice.selectedQuestion.responseSeconds
  elapsed.value = 0
  subtitleCount.value = 0
  startTimer()
}
function finishPractice() {
  if (stage.value === 'uploading') return
  if (timer) clearInterval(timer)
  stage.value = 'uploading'
  activity.completePractice(String(router.currentRoute.value.params.sessionId))
  uploadTimer = setTimeout(() => router.push(`/analysis/${practice.selectedQuestion.id}`), 1300)
}
function confirmExit() {
  if (stage.value === 'uploading') return
  showExit.value = true
}
onMounted(() => {
  startTimer()
  activity.start('practice')
})
onUnmounted(() => {
  activity.stop('practice')
  if (timer) clearInterval(timer)
  if (uploadTimer) clearTimeout(uploadTimer)
})
</script>

<template>
  <div class="practice-page">
    <header class="practice-header">
      <BrandLogo inverse />
      <div class="practice-header__status"><span><Wifi :size="14" /> 网络良好</span><i /><span>{{ practice.mode === 'strict' ? '严格模式' : '引导模式' }}</span><span class="demo-label">界面演示</span></div>
      <button class="exit-button" aria-label="退出练习" @click="confirmExit"><X :size="18" /><span>退出练习</span></button>
    </header>

    <main class="practice-main">
      <div class="practice-context"><span>{{ practice.selectedQuestion.exam }} · {{ practice.selectedQuestion.task }}</span><i /><span>{{ practice.isRetry ? `针对复练 · ${practice.focus}` : practice.selectedQuestion.topic }}</span></div>
      <div class="practice-coach"><AvatarScene compact :speaking="stage === 'preparing'" :status="stage === 'uploading' ? '正在整理作答' : stage === 'preparing' ? '考官说话中' : '正在倾听'" /></div>
      <section v-if="stage !== 'uploading'" class="question-stage">
        <p class="question-stage__label">{{ stage === 'preparing' ? 'READ & PREPARE' : 'YOUR RESPONSE' }}</p>
        <h1>{{ practice.selectedQuestion.title }}</h1><p class="question-stage__zh">{{ practice.selectedQuestion.titleZh }}</p>
        <div class="cue-list"><span v-for="(cue, index) in practice.selectedQuestion.cue" :key="cue"><i>{{ index + 1 }}</i>{{ cue }}</span></div>
      </section>

      <section v-if="stage === 'preparing'" class="record-stage">
        <div class="prep-note"><Clock3 :size="16" /> 准备时间 · 可以记下关键词，但不要写完整句子</div>
        <div class="timer-ring" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>准备剩余</span></div></div>
        <p class="record-stage__hint">准备结束后将自动开始录音</p>
        <button class="button button--lime button--large" @click="beginRecording"><Mic2 :size="18" /> 我准备好了，开始作答 <ArrowRight :size="17" /></button>
        <span class="demo-hint">演示可跳过准备；正式流程将按题型规则计时</span>
      </section>

      <section v-else-if="stage === 'recording'" class="record-stage recording-stage">
        <div class="recording-label"><i /> 正在录音 <span>请自然表达，不必追求完美</span></div>
        <div class="timer-ring timer-ring--recording" :style="ringStyle"><div><strong>{{ timeLabel }}</strong><span>作答剩余</span></div></div>
        <div class="waveform" aria-label="录音音量模拟波形"><i v-for="(height, index) in bars" :key="index" :style="{ '--wave-height': `${height}px`, '--wave-delay': `${index * -0.045}s` }" /></div>
        <div class="live-transcript" aria-live="polite"><div><span class="transcript-dot" /> 实时字幕 <small>演示转写</small></div><p v-if="subtitleCount === 0">正在聆听，开口后字幕会显示在这里…</p><p v-for="line in subtitles.slice(0, subtitleCount)" :key="line">{{ line }}</p></div>
        <button class="finish-button" @click="finishPractice"><Square :size="16" fill="currentColor" /> 结束作答并提交</button>
        <p class="strict-note"><ShieldCheck :size="13" />{{ practice.mode === 'strict' ? '严格模式不可暂停或重录，计时结束会自动提交已录内容' : '引导模式将在作答后提供提示与追问' }}</p>
      </section>

      <section v-else class="upload-stage"><span class="upload-icon"><LoaderCircle :size="32" class="spin" /></span><h1>作答完成，正在安全提交</h1><p>请保持当前页面打开，接下来会进入异步分析。</p><div><Check :size="15" /> 录音已在本地完成 <span>已完成</span></div></section>
    </main>

    <footer class="practice-footer"><span><Headphones :size="14" /> 建议佩戴耳机，减少回声</span><span><CircleAlert :size="14" /> {{ activity.isTracking ? '有效练习计时中 · 页面隐藏或失焦会自动暂停' : activity.pageVisible ? '窗口失焦 · 计时已暂停' : '页面隐藏 · 计时已暂停' }}</span></footer>

    <Teleport to="body"><div v-if="showExit" class="exit-backdrop"><section class="exit-dialog" role="dialog" aria-modal="true" aria-labelledby="exit-title"><button class="icon-button exit-dialog__close" aria-label="关闭退出确认" @click="showExit = false"><X :size="18" /></button><span class="exit-dialog__icon"><CircleAlert :size="24" /></span><h2 id="exit-title">确定退出这次练习？</h2><p>严格模式下，中途退出会将本次会话标记为 interrupted，不能接着当前计时继续。</p><div><button class="button button--secondary" @click="showExit = false">继续练习</button><button class="button button--danger-solid" @click="router.push('/questions')">确认退出</button></div></section></div></Teleport>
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
.button--large { min-height: 48px; padding: 0 22px; }
.demo-hint { margin-top: 12px; color: #6f9382; font-size: 8px; }
.recording-stage { margin-top: 21px; }
.recording-label { display: flex; align-items: center; gap: 6px; color: #f0b9a7; font-size: 10px; font-weight: 650; }
.recording-label > i { width: 7px; height: 7px; border-radius: 50%; background: #f08a6d; box-shadow: 0 0 0 5px rgba(240,138,109,.1); animation: pulse 1.5s infinite; }
.recording-label span { margin-left: 7px; color: #94b0a1; font-weight: 400; }
.timer-ring--recording { width: 118px; height: 118px; margin-top: 17px; }
.timer-ring--recording > div { width: 106px; height: 106px; }
.timer-ring--recording strong { font-size: 30px; }
.waveform { height: 48px; display: flex; align-items: center; justify-content: center; gap: 3px; margin: 14px 0 17px; }
.waveform i { width: 3px; height: var(--wave-height); max-height: 42px; border-radius: 3px; background: #a9c8b7; animation: wave .75s ease-in-out var(--wave-delay) infinite alternate; }
.live-transcript { width: min(100%, 670px); min-height: 94px; padding: 14px 18px; border: 1px solid rgba(255,255,255,.09); border-radius: 11px; background: rgba(255,255,255,.035); }
.live-transcript > div { display: flex; align-items: center; gap: 6px; margin-bottom: 8px; color: #a9c0b4; font-size: 8px; }
.live-transcript small { margin-left: auto; color: #6f9382; }
.transcript-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--lime); }
.live-transcript p { color: #d9e5de; font-family: var(--font-editorial); font-size: 12px; line-height: 1.65; }
.live-transcript p + p { margin-top: 3px; }
.finish-button { display: inline-flex; align-items: center; gap: 8px; margin-top: 18px; padding: 12px 19px; border: 1px solid #f3b09b; border-radius: 9px; color: #173e34; background: #f3b09b; font-size: 11px; font-weight: 700; cursor: pointer; }
.finish-button:hover { background: #ffc1ac; }
.strict-note { display: flex; align-items: center; gap: 5px; margin-top: 10px; color: #83a193; font-size: 8px; }
.upload-stage { min-height: 60vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.upload-icon { display: inline-flex; padding: 20px; border-radius: 50%; color: var(--lime); background: rgba(221,246,111,.08); }
.upload-stage h1 { margin-top: 24px; color: white; font-size: 26px; }
.upload-stage > p { margin-top: 10px; color: #a7beb2; font-size: 12px; }
.upload-stage > div { display: flex; align-items: center; gap: 7px; margin-top: 25px; padding: 12px 17px; border: 1px solid rgba(255,255,255,.1); border-radius: 9px; color: #c3d5cc; font-size: 10px; }
.upload-stage > div span { margin-left: 12px; color: var(--lime); }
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
@keyframes wave { to { transform: scaleY(.35); opacity: .55; } }
@keyframes pulse { 50% { opacity: .45; } }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1350px) { .practice-coach { width: 185px; left: 10px; } }
@media (max-width: 1100px) { .practice-coach { position: relative; top: auto; left: auto; width: 240px; margin: -8px auto -22px; } }
@media (max-width: 650px) { .practice-header { height: 65px; } .practice-header__status > span:not(.demo-label), .practice-header__status > i { display: none; } .exit-button span { display: none; } .practice-main { width: min(100% - 32px, 940px); padding-top: 24px; } .question-stage { margin-top: 24px; } .question-stage h1 { font-size: 29px; } .cue-list { gap: 8px 12px; } .waveform { gap: 2px; } .waveform i { width: 2px; } .strict-note { max-width: 300px; align-items: flex-start; text-align: center; line-height: 1.6; } .practice-footer { justify-content: center; } .practice-footer span:last-child { display: none; } }
@media (prefers-reduced-motion: reduce) { .spin, .waveform i, .recording-label > i { animation: none; } }
</style>
