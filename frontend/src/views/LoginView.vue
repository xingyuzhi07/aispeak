<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Check, ChevronLeft, Eye, EyeOff, LoaderCircle, LockKeyhole, Mail, Quote, ShieldCheck, Sparkles } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import BaseModal from '../components/BaseModal.vue'
import { useAuthStore } from '../stores/auth'
import { redirectTarget } from '../router'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const view = ref<'login' | 'register' | 'forgot'>(route.query.mode === 'register' ? 'register' : 'login')
const email = ref(auth.isSupabaseConfigured ? '' : 'demo@aispeak.cn')
const password = ref(auth.isSupabaseConfigured ? '' : 'aispeak')
const showPassword = ref(false)
const resetSent = ref(false)
const resetNotice = ref('')
const submitting = ref(false)
const authError = ref('')
const authNotice = ref(route.query.notice === 'deleted' ? '账号与录音已删除，旧登录令牌已失效；本机演示收藏与活动数据不会自动清除。' : '')
const privacyOpen = ref(false)

const title = computed(() => view.value === 'login' ? '欢迎回来，继续开口' : view.value === 'register' ? '从第一次有效练习开始' : '找回你的账号')
const subtitle = computed(() => {
  if (view.value === 'login') return '登录后，接着上次的进步继续。'
  if (view.value === 'register') return '注册后即可开始第一次口语练习。'
  return auth.isSupabaseConfigured
    ? '输入注册邮箱，我们会发送密码重置邮件；请同时检查垃圾邮件目录。'
    : '输入注册邮箱，本地演示会生成重置说明；不会实际发送邮件。'
})
const serviceText = computed(() => {
  if (auth.serviceStatus === 'connected') return 'Supabase 已连接'
  if (auth.serviceStatus === 'ready') return 'Supabase 可用 · 请登录真实账号'
  if (auth.serviceStatus === 'checking') return '正在检查 Supabase 服务'
  if (auth.serviceStatus === 'unavailable') return '服务未连接 · 可使用本地演示'
  return '本地演示模式'
})
const serviceTone = computed(() => {
  if (auth.serviceStatus === 'connected' || auth.serviceStatus === 'ready') return 'ok'
  if (auth.serviceStatus === 'checking') return 'pending'
  if (auth.serviceStatus === 'unavailable') return 'danger'
  return 'demo'
})
const canSendRealReset = computed(() => auth.isSupabaseConfigured && auth.serviceStatus !== 'local')
const submitLabel = computed(() => {
  if (submitting.value) return view.value === 'forgot' ? '正在发送重置邮件…' : '正在验证…'
  if (view.value === 'forgot') return canSendRealReset.value ? '发送重置邮件' : '生成演示重置说明'
  return view.value === 'login' ? '进入 AISpeak爱说' : '创建账号并开始'
})
watch(() => route.query.mode, (mode) => {
  if (mode === 'register') {
    setView('register')
  }
})
watch(() => route.query.notice, (notice) => {
  if (notice === 'deleted') authNotice.value = '账号与录音已删除，旧登录令牌已失效；本机演示收藏与活动数据不会自动清除。'
})
void auth.initialize()

function setView(next: 'login' | 'register' | 'forgot') {
  view.value = next
  authError.value = ''
  authNotice.value = ''
  resetSent.value = false
  resetNotice.value = ''
}
function withTimeout<T>(promise: Promise<T>, ms: number, message: string): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(message)), ms)
    promise.then(
      (value) => { clearTimeout(timer); resolve(value) },
      (error) => { clearTimeout(timer); reject(error) },
    )
  })
}
function resetErrorFor(error: unknown) {
  const message = error instanceof Error ? error.message : ''
  if (message.includes('Email not confirmed')) return '邮箱尚未验证，请先完成邮件确认。'
  if (message.includes('Invalid login credentials')) return '邮箱或密码不正确，请重新输入。'
  if (message.includes('User already registered')) return '该邮箱已注册，请直接登录。'
  if (message.includes('rate limit') || message.includes('Too many requests')) return '请求过于频繁，请稍后重试。'
  if (message.includes('请求超时')) return message
  if (message.includes('Failed to fetch') || message.includes('NetworkError') || message.includes('fetch failed')) return '网络连接失败，请检查网络后重试，或使用下方本地演示。'
  if (message.includes('Unable to validate email') || message.includes('invalid email')) return '邮箱格式无效，请检查后重试。'
  return message && view.value === 'forgot' ? `重置邮件发送失败：${message}` : '登录服务暂不可用，请稍后重试，或使用下方本地演示。'
}
function submitDemo() {
  const demoEmail = email.value.trim() || 'demo@aispeak.cn'
  if (view.value === 'register') auth.register(demoEmail)
  else auth.login(demoEmail)
  void router.push(redirectTarget(route.query.redirect))
}
async function submit() {
  if (submitting.value) return
  if (view.value === 'forgot') {
    authError.value = ''
    authNotice.value = ''
    resetSent.value = false
    if (!canSendRealReset.value) {
      resetSent.value = true
      resetNotice.value = '当前为本地演示模式，不会发送邮件；连接真实 Supabase 后才可通过邮箱找回密码。'
      return
    }
    if (!email.value.trim()) {
      authError.value = '请输入注册邮箱。'
      return
    }
    submitting.value = true
    try {
      await withTimeout(auth.requestPasswordReset(email.value), 20000, '重置邮件请求超时，请检查网络后重试。')
      resetSent.value = true
      resetNotice.value = '如果该邮箱已注册，重置邮件已发送，请检查收件箱（含垃圾邮件）。'
    } catch (error) {
      authError.value = resetErrorFor(error)
    } finally {
      submitting.value = false
    }
    return
  }
  if (!auth.isSupabaseConfigured) {
    submitDemo()
    return
  }
  submitting.value = true
  authError.value = ''
  authNotice.value = ''
  try {
    if (view.value === 'register') {
      const requiresConfirmation = await withTimeout(auth.registerWithSupabase(email.value, password.value), 20000, '注册请求超时，请检查网络后重试。')
      if (requiresConfirmation) {
        authNotice.value = '注册已提交。请先检查邮箱并完成验证，再返回登录；未验证邮箱不能创建练习。'
        return
      }
    } else await withTimeout(auth.loginWithSupabase(email.value, password.value), 20000, '登录请求超时，请检查网络后重试。')
    await router.push(redirectTarget(route.query.redirect))
  } catch (error) {
    authError.value = resetErrorFor(error)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <section class="login-brand-panel">
      <div class="login-brand-panel__top"><BrandLogo /><span>AI SPEAKING COACH</span></div>
      <div class="login-brand-copy"><p class="eyebrow">AI 口语陪练与提分助手</p><h1><span>AISpeak 爱说</span><br /><em>让每一次练习，都带来进步。</em></h1><p>有原话证据的反馈，有明确动作的复练。<br />为 IELTS 与 TOEFL 考生设计的 AI 口语练习空间。</p><div class="login-benefits"><span><Check :size="16" /> 1 个亮点 + 最多 3 个优先改进</span><span><Check :size="16" /> 保留你的原意，不让你背模板</span><span><Check :size="16" /> 针对薄弱点，立即再练一次</span></div></div>
      <div class="sample-feedback"><div class="sample-feedback__heading"><span><Sparkles :size="17" /></span><p>这次最值得保留的亮点</p><small>AI 练习反馈 · 示例</small></div><h3>你用真实细节，让经历变得可信。</h3><blockquote><Quote :size="14" /> “Now I can prepare a meal for my family, and that makes me feel proud.”</blockquote><div class="sample-feedback__footer"><span>下一步</span><p>用 60 秒重讲“困难—行动—变化”</p><ArrowRight :size="16" /></div></div>
      <footer><ShieldCheck :size="15" /> AI 练习反馈，非官方成绩</footer>
    </section>

    <main class="login-form-panel">
      <div class="mobile-login-logo"><BrandLogo /><h1><span>AISpeak 爱说</span><br /><em>让每一次练习，都带来进步。</em></h1></div>
      <div class="login-form-wrap">
        <button v-if="view === 'forgot'" type="button" class="back-button" @click="setView('login')"><ChevronLeft :size="16" /> 返回登录</button>
        <p class="eyebrow">{{ view === 'register' ? 'CREATE YOUR ACCOUNT' : view === 'forgot' ? 'RESET PASSWORD' : 'WELCOME BACK' }}</p><h2>{{ title }}</h2><p class="login-subtitle">{{ subtitle }}</p>

        <div v-if="view !== 'forgot'" class="auth-tabs" role="group" aria-label="登录或注册"><button type="button" :aria-pressed="view === 'login'" :class="{ 'is-active': view === 'login' }" @click="setView('login')">登录</button><button type="button" :aria-pressed="view === 'register'" :class="{ 'is-active': view === 'register' }" @click="setView('register')">注册</button></div>
        <form class="login-form" @submit.prevent="submit">
          <label><span>邮箱地址</span><div class="input-shell"><Mail :size="18" aria-hidden="true" /><input v-model="email" type="email" autocomplete="email" required placeholder="name@example.com" /></div></label>
          <label v-if="view !== 'forgot'"><span>密码</span><div class="input-shell"><LockKeyhole :size="18" aria-hidden="true" /><input v-model="password" :type="showPassword ? 'text' : 'password'" :autocomplete="view === 'login' ? 'current-password' : 'new-password'" required minlength="6" placeholder="至少 6 位字符" /><button type="button" class="password-toggle" :aria-label="showPassword ? '隐藏密码' : '显示密码'" :aria-pressed="showPassword" @click="showPassword = !showPassword"><EyeOff v-if="showPassword" :size="18" /><Eye v-else :size="18" /></button></div></label>
          <div v-if="view === 'login'" class="login-options"><button type="button" @click="setView('forgot')">忘记密码？</button></div>
          <label v-if="view === 'register'" class="consent"><input type="checkbox" required /><span>我已阅读并同意服务说明与<button type="button" class="inline-link" @click.prevent="privacyOpen = true">隐私政策</button>，并了解录音将用于练习分析。</span></label>
          <button class="button button--primary button--wide login-submit" type="submit" :disabled="submitting"><LoaderCircle v-if="submitting" :size="18" class="spin" />{{ submitLabel }} <ArrowRight v-if="!submitting" :size="18" /></button>
          <p v-if="authError" class="auth-error" role="alert">{{ authError }}</p>
          <p v-if="authNotice" class="reset-success" role="status"><Check :size="15" /> {{ authNotice }}</p>
          <p v-if="resetSent" class="reset-success" role="status"><Check :size="15" /> {{ resetNotice }}</p>
        </form>
        <div v-if="view !== 'forgot'" class="demo-note">
          <div class="service-status" :class="`is-${serviceTone}`" role="status" aria-live="polite"><i aria-hidden="true" /><strong>{{ serviceText }}</strong></div>
          <p v-if="auth.serviceStatus === 'connected' || auth.serviceStatus === 'ready'">真实登录由 Supabase 验证。下方“使用本地演示账号”仅用于离线或服务降级，不代表真实账号或云端同步。</p>
          <p v-else-if="auth.isSupabaseConfigured">Supabase 已配置但当前未确认可用；真实登录会尝试连接服务。下方本地演示账号只保存在本机，不代表真实账号或云端同步。</p>
          <p v-else>已预填演示账号，直接点击即可体验；登录状态仅保存在本机浏览器，不代表真实账号或云端同步。</p>
          <button type="button" class="demo-login" @click="submitDemo">使用本地演示账号</button>
        </div>
        <p class="auth-switch">{{ view === 'login' ? '还没有账号？' : view === 'register' ? '已经有账号？' : '想起密码了？' }} <button type="button" @click="setView(view === 'login' ? 'register' : 'login')">{{ view === 'login' ? '免费注册' : '返回登录' }}</button></p>
      </div>
      <footer><button type="button" @click="privacyOpen = true">隐私政策</button><span>·</span><button type="button" @click="router.push('/')">查看产品演示</button><span>·</span><p>仅限 18 岁以上用户</p></footer>
    </main>

    <BaseModal :open="privacyOpen" labelledby="privacy-title" describedby="privacy-desc" size="md" close-label="关闭隐私政策" @close="privacyOpen = false">
      <div class="privacy-dialog">
        <p class="eyebrow">PRIVACY &amp; DATA</p>
        <h2 id="privacy-title">隐私政策与数据处理说明（草案）</h2>
        <p id="privacy-desc" class="privacy-lead">本说明用于解释当前产品如何收集与处理你的数据；正式上线前仍需完成法律审阅与用户同意流程。</p>
        <div class="privacy-block"><h3>我们处理哪些数据</h3><ul><li>账号信息：邮箱、昵称；可选备考考试、目标分与考试日期。</li><li>练习数据：你的录音、语音转写、客观指标（时长、词数、WPM）与练习报告。</li><li>反馈数据：报告评分与说明、本机帮助反馈。</li></ul></div>
        <div class="privacy-block"><h3>用途与第三方处理</h3><ul><li>录音仅用于本次练习的转写、分析与反馈，不用于捆绑营销。</li><li>使用 Supabase 进行账号认证与私有云存储；使用 MOSS 进行实时语音识别/对话；使用 DeepSeek 生成有证据依据的反馈；使用嵌入模型检索教学文档。</li><li>模型调用由后端服务端发起，API 密钥不会下发到浏览器，也不会写入日志或报告。</li></ul></div>
        <div class="privacy-block"><h3>保留期限与删除</h3><ul><li>真实录音默认保留 30 天，可在报告或练习复盘中提前删除；删除后音频与访问链接失效，文本报告保留。</li><li>个人中心提供文本导出与账号删除入口；当前本地演示模式下的导出/删除仅为演示，不代表已提交服务器。</li></ul></div>
        <div class="privacy-block"><h3>本地演示边界</h3><ul><li>本地演示登录、收藏、反馈与有效练习时长仅保存在当前浏览器，并按登录邮箱隔离，不云同步。</li><li>本地演示不执行真实录音上传或 AI 评分；所有分数均为练习反馈，非官方成绩。</li></ul></div>
        <div class="privacy-dialog__actions"><button type="button" class="button button--primary" data-autofocus @click="privacyOpen = false">我已知悉</button></div>
      </div>
    </BaseModal>
  </div>
</template>

<style scoped>
.login-page { min-height: 100vh; display: grid; grid-template-columns: minmax(480px, 1.05fr) .95fr; background: var(--surface); }
.login-brand-panel { position: relative; display: flex; flex-direction: column; overflow: hidden; padding: 38px clamp(40px, 5vw, 78px) 28px; color: var(--ink); background: radial-gradient(circle at 82% 18%, rgba(221, 205, 240, .65), transparent 34%), radial-gradient(circle at 70% 72%, rgba(191, 232, 207, .55), transparent 35%), radial-gradient(circle at 15% 85%, rgba(255, 215, 190, .5), transparent 32%), var(--canvas); }
.login-brand-panel::before { content: ''; position: absolute; right: -120px; bottom: 5%; width: 400px; height: 400px; border: 1px solid rgba(217, 138, 106, .12); border-radius: 50%; box-shadow: 0 0 0 70px rgba(191, 232, 207, .09), 0 0 0 140px rgba(221, 205, 240, .08); }
.login-brand-panel__top { position: relative; z-index: 1; display: flex; align-items: center; justify-content: space-between; animation: login-enter .45s ease both; }
.login-brand-panel__top > span { color: var(--muted); font-size: var(--text-2xs); font-weight: 600; letter-spacing: 1.8px; }
.login-brand-copy { position: relative; z-index: 1; margin-top: clamp(60px, 9vh, 100px); animation: login-enter .5s .07s ease both; }
.login-brand-copy .eyebrow { color: var(--forest-light); letter-spacing: 1.4px; }
.login-brand-copy h1 { margin-top: 18px; color: var(--ink); font-size: clamp(42px, 4.3vw, 62px); font-weight: 750; line-height: 1.3; letter-spacing: -2px; }
.login-brand-copy h1 em { display: inline-block; color: var(--accent-dark); font-family: var(--font-editorial); font-size: .62em; font-weight: 500; font-style: italic; letter-spacing: -1.3px; }
.login-brand-copy > p:not(.eyebrow) { margin-top: 24px; color: var(--text-soft); font-size: var(--text-md); line-height: 1.9; }
.login-benefits { display: grid; gap: 12px; margin-top: 28px; }
.login-benefits span { display: flex; align-items: center; gap: 9px; color: var(--text-soft); font-size: var(--text-sm); }
.login-benefits svg { color: var(--success); }
.sample-feedback { position: relative; z-index: 1; max-width: 500px; margin-top: clamp(38px, 6vh, 65px); padding: 24px; border: 1px solid rgba(255, 255, 255, .85); border-radius: var(--radius-card); background: rgba(255, 253, 249, .72); box-shadow: 0 22px 55px rgba(91, 65, 48, .12); backdrop-filter: blur(12px); transform: rotate(-1.3deg); animation: login-enter .55s .14s ease both; }
.sample-feedback__heading { display: flex; align-items: center; gap: 8px; }
.sample-feedback__heading > span { display: inline-flex; color: var(--accent-dark); }
.sample-feedback__heading p { color: var(--text-soft); font-size: var(--text-xs); }
.sample-feedback__heading small { margin-left: auto; color: var(--muted); font-size: var(--text-2xs); }
.sample-feedback h3 { margin-top: 14px; font-size: var(--text-lg); }
.sample-feedback blockquote { display: flex; gap: 6px; margin: 11px 0 0; color: var(--text-soft); font-family: var(--font-editorial); font-size: var(--text-sm); line-height: 1.75; }
.sample-feedback blockquote svg { flex: 0 0 auto; margin-top: 2px; }
.sample-feedback__footer { display: flex; align-items: center; gap: 8px; margin-top: 17px; padding-top: 15px; border-top: 1px solid var(--line); }
.sample-feedback__footer span { padding: 4px 6px; border-radius: var(--radius-xs); color: var(--forest); background: var(--primary); font-size: var(--text-2xs); font-weight: 700; }
.sample-feedback__footer p { color: var(--text-soft); font-size: var(--text-xs); }
.sample-feedback__footer svg { margin-left: auto; color: var(--forest-light); }
.login-brand-panel > footer { position: relative; z-index: 1; display: flex; align-items: center; gap: 6px; margin-top: auto; padding-top: 32px; color: var(--muted); font-size: var(--text-2xs); }
.login-form-panel { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 42px 34px 24px; background: var(--surface); animation: login-enter .45s .07s ease both; }
.login-form-wrap { width: min(100%, 450px); margin: auto; }
.mobile-login-logo { display: none; }
.login-form-wrap > .eyebrow { color: var(--forest-light); }
.login-form-wrap h2 { margin-top: 11px; font-size: 35px; letter-spacing: -1px; }
.login-subtitle { margin-top: 11px; color: var(--text-soft); font-size: var(--text-md); line-height: 1.7; }
.back-button { display: flex; align-items: center; gap: 4px; min-height: 44px; margin-bottom: 18px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: var(--text-xs); cursor: pointer; }
.auth-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 30px; padding: 4px; border-radius: var(--radius-lg); background: var(--canvas); }
.auth-tabs button { min-height: 44px; border: 0; border-radius: var(--radius-md); color: var(--muted); background: transparent; font-size: var(--text-sm); cursor: pointer; }
.auth-tabs button.is-active { color: var(--forest); background: var(--surface); box-shadow: var(--shadow-sm); font-weight: 650; }
.login-form { display: grid; gap: 21px; margin-top: 27px; }
.login-form > label > span { display: block; margin-bottom: 8px; color: var(--text-soft); font-size: var(--text-sm); font-weight: 550; }
.input-shell { display: flex; align-items: center; gap: 10px; padding: 0 13px; border: 1px solid var(--line); border-radius: var(--radius-lg); color: var(--muted); background: var(--surface); }
.input-shell:focus-within { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.input-shell input { height: 50px; min-width: 0; flex: 1; border: 0; outline: 0; color: var(--ink); background: transparent; font-size: var(--text-md); }
.input-shell input:focus-visible { outline: none; }
.input-shell button { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; flex: 0 0 auto; margin-right: -8px; border: 0; border-radius: 50%; color: var(--muted); background: transparent; cursor: pointer; }
.input-shell button:hover { color: var(--forest); background: var(--mint-soft); }
.login-options { display: flex; align-items: center; justify-content: flex-end; margin-top: -5px; }
.login-options button, .auth-switch button { min-height: 32px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 650; cursor: pointer; }
.consent { display: flex; align-items: flex-start; gap: 8px; }
.consent input { margin-top: 3px; accent-color: var(--forest); }
.consent span { color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; }
.inline-link { padding: 0; border: 0; color: var(--forest); background: transparent; font-size: inherit; font-weight: 650; text-decoration: underline; text-underline-offset: 2px; cursor: pointer; }
.login-submit { min-height: 50px; margin-top: 2px; font-size: var(--text-md); }
.demo-note { margin-top: 22px; padding: 15px 17px; border: 1px dashed var(--mint-line-strong); border-radius: var(--radius-lg); background: var(--mint-soft); }
.service-status { display: inline-flex; align-items: center; gap: 6px; font-size: var(--text-xs); font-weight: 700; }
.service-status i { width: 7px; height: 7px; border-radius: 50%; background: var(--muted); }
.service-status.is-ok { color: var(--success); }
.service-status.is-ok i { background: var(--success); }
.service-status.is-pending { color: var(--warning); }
.service-status.is-pending i { background: var(--warning); }
.service-status.is-danger { color: var(--danger); }
.service-status.is-danger i { background: var(--danger); }
.service-status.is-demo { color: var(--forest); }
.service-status.is-demo i { background: var(--forest-light); }
.demo-note p { margin-top: 5px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.75; }
.reset-success { display: flex; align-items: center; gap: 6px; padding: 13px; border-radius: var(--radius-lg); color: var(--success); background: var(--mint-soft); font-size: var(--text-xs); line-height: 1.7; }
.auth-error { padding: 12px 13px; border-radius: var(--radius-lg); color: var(--danger); background: var(--danger-soft); font-size: var(--text-xs); line-height: 1.7; }
.demo-login { min-height: 40px; margin-top: 8px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 700; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; }
.auth-switch { margin-top: 25px; color: var(--muted); font-size: var(--text-sm); text-align: center; }
.auth-switch button { font-size: var(--text-sm); }
.login-form-panel > footer { display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 42px; color: var(--muted); font-size: var(--text-2xs); }
.login-form-panel > footer button { min-height: 36px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: var(--text-2xs); cursor: pointer; }
.login-form-panel > footer button:hover { color: var(--forest); text-decoration: underline; text-underline-offset: 2px; }
.privacy-dialog h2 { margin-top: 8px; font-size: 25px; letter-spacing: -.5px; }
.privacy-lead { margin-top: 10px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; }
.privacy-block { margin-top: 18px; padding-top: 16px; border-top: 1px solid var(--line-soft); }
.privacy-block h3 { font-size: var(--text-sm); }
.privacy-block ul { display: grid; gap: 6px; margin: 8px 0 0; padding-left: 18px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; }
.privacy-dialog__actions { display: flex; justify-content: flex-end; margin-top: 22px; }
@keyframes login-enter { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@media (max-width: 1050px) { .login-page { grid-template-columns: minmax(400px, .9fr) 1.1fr; } .login-brand-panel { padding-left: 38px; padding-right: 38px; } .login-brand-copy h1 { font-size: 45px; } }
@media (max-width: 800px) { .login-page { display: block; background: var(--canvas); } .login-brand-panel { display: none; } .login-form-panel { min-height: 100vh; padding: 28px 23px; background: radial-gradient(circle at 100% 0%, rgba(221, 205, 240, .4), transparent 38%), var(--canvas); } .mobile-login-logo { display: block; margin-bottom: 35px; } .mobile-login-logo h1 { margin-top: 25px; font-size: 32px; line-height: 1.4; } .mobile-login-logo h1 em { color: var(--accent-dark); font-family: var(--font-editorial); font-size: .68em; font-style: italic; } .login-form-wrap { padding: 31px 27px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); box-shadow: var(--shadow); } .login-form-wrap h2 { font-size: 29px; } }
@media (max-width: 460px) { .mobile-login-logo h1 { font-size: 28px; } .login-form-wrap { padding: 27px 21px; } .login-form-panel > footer { flex-wrap: wrap; } }
@media (prefers-reduced-motion: reduce) { .login-brand-panel__top, .login-brand-copy, .sample-feedback, .login-form-panel { animation: none; } }
</style>
