<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Check, ChevronLeft, Eye, EyeOff, LoaderCircle, LockKeyhole, Mail, MailCheck, Quote, ShieldCheck, Sparkles } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import BaseModal from '../components/BaseModal.vue'
import { useAuthStore } from '../stores/auth'
import { redirectTarget } from '../router'
import { authErrorMessage, emailVerifiedFromError, isAccountExistsError, isEmailNotConfirmedError, isInvalidCredentialsError, isRateLimitError } from '../lib/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const offlineFile = typeof window !== 'undefined' && window.location.protocol === 'file:'
const view = ref<'login' | 'register' | 'forgot'>(route.query.mode === 'register' ? 'register' : 'login')
const email = ref('')
const password = ref('')
const showPassword = ref(false)
const submitting = ref(false)
const authError = ref('')
const authNotice = ref(route.query.notice === 'deleted' ? '账号与录音已删除，旧登录令牌已失效；本机收藏与活动数据不会自动清除。' : '')
const passwordError = ref('')
const accountExists = ref(false)
const unverifiedEmail = ref('')
const unverifiedPassword = ref('')
const loginNeedsReset = ref(false)
const timedOutRegisterEmail = ref('')
const privacyOpen = ref(false)
const emailInput = ref<HTMLInputElement | null>(null)
const passwordInput = ref<HTMLInputElement | null>(null)

const resetStep = ref<'email' | 'code'>('email')
const resetEmail = ref('')
const resetEmailVerified = ref<boolean | null>(null)
const resetCode = ref('')
const resetNewPassword = ref('')
const resetConfirmPassword = ref('')
const resetPasswordError = ref('')
const showResetPassword = ref(false)
const resetCodeInput = ref<HTMLInputElement | null>(null)

const verificationOpen = ref(false)
const verificationContext = ref<'register' | 'login'>('register')
const verificationEmail = ref('')
const verificationPassword = ref('')
const verificationRedirect = ref('/questions')
const verificationCode = ref('')
const verificationError = ref('')
const verificationMessage = ref('')
const verifying = ref(false)
const resending = ref(false)
const resendAvailableAt = ref(0)
const nowMs = ref(Date.now())
let cooldownTimer: ReturnType<typeof setInterval> | undefined
let finishing = false

const title = computed(() => view.value === 'login' ? '欢迎回来，继续开口' : view.value === 'register' ? '从第一次有效练习开始' : '找回你的账号')
const subtitle = computed(() => {
  if (view.value === 'login') return '登录后，接着上次的进步继续。'
  if (view.value === 'register') return '注册后即可开始第一次口语练习。'
  return resetStep.value === 'email'
    ? '输入注册邮箱，我们会发送 6 位验证码来重置密码；请同时检查垃圾邮件目录。'
    : '输入邮件中的 6 位验证码，并设置一个新密码。'
})
const submitLabel = computed(() => {
  if (submitting.value) {
    if (view.value === 'forgot') return resetStep.value === 'email' ? '正在发送重置验证码…' : '正在重置密码…'
    return view.value === 'register' ? '正在创建账号…' : '正在验证…'
  }
  if (view.value === 'forgot') return resetStep.value === 'email' ? '发送重置验证码' : '验证并重置密码'
  return view.value === 'login' ? '进入 AISpeak爱说' : '创建账号并开始'
})
const pendingRegisterVerification = computed(() => view.value === 'register' && !verificationOpen.value && verificationContext.value === 'register' && Boolean(verificationEmail.value))
const resendWait = computed(() => Math.max(0, Math.ceil((resendAvailableAt.value - nowMs.value) / 1000)))
const resendLabel = computed(() => resending.value ? '正在发送…' : resendWait.value > 0 ? `${resendWait.value} 秒后可重新发送` : '重新发送验证码')
const canSubmitCode = computed(() => /^\d{6}$/.test(verificationCode.value) && !verifying.value && !resending.value)
const verificationButtonLabel = computed(() => verifying.value ? '正在验证…' : verificationContext.value === 'login' ? '验证并登录' : '验证并进入学习空间')

watch(() => route.query.mode, (mode) => {
  if (mode === 'register') setView('register')
  else if (mode === 'login') setView('login')
})
watch(() => route.query.notice, (notice) => {
  if (notice === 'deleted') authNotice.value = '账号与录音已删除，旧登录令牌已失效；本机收藏与活动数据不会自动清除。'
})
watch(() => auth.isLoggedIn, (loggedIn) => {
  if (!loggedIn) return
  if (verificationOpen.value) void finishVerification()
  else if (route.path === '/login') void router.push(redirectTarget(route.query.redirect))
})
void auth.initialize()
onUnmounted(() => {
  if (cooldownTimer) clearInterval(cooldownTimer)
})

function setView(next: 'login' | 'register' | 'forgot') {
  view.value = next
  authError.value = ''
  passwordError.value = ''
  resetPasswordError.value = ''
  accountExists.value = false
  unverifiedEmail.value = ''
  unverifiedPassword.value = ''
  loginNeedsReset.value = false
  timedOutRegisterEmail.value = ''
  authNotice.value = ''
  if (next === 'forgot') {
    resetStep.value = 'email'
    resetEmail.value = email.value.trim()
    resetEmailVerified.value = null
    resetCode.value = ''
    resetNewPassword.value = ''
    resetConfirmPassword.value = ''
    showResetPassword.value = false
    resetCooldown()
  }
}
function onEmailInput() {
  authError.value = ''
  passwordError.value = ''
  loginNeedsReset.value = false
  accountExists.value = false
  const normalized = email.value.trim().toLowerCase()
  if (unverifiedEmail.value && unverifiedEmail.value !== normalized) {
    unverifiedEmail.value = ''
    unverifiedPassword.value = ''
  }
  if (timedOutRegisterEmail.value && timedOutRegisterEmail.value !== normalized) timedOutRegisterEmail.value = ''
  if (verificationEmail.value && verificationEmail.value !== normalized) {
    verificationEmail.value = ''
    verificationPassword.value = ''
    resetCooldown()
  }
}
function onPasswordInput() {
  passwordError.value = ''
  authError.value = ''
  loginNeedsReset.value = false
  accountExists.value = false
}
function switchToLogin() {
  setView('login')
  void nextTick(() => passwordInput.value?.focus())
}
function goToPasswordReset() {
  setView('forgot')
  void nextTick(() => emailInput.value?.focus())
}
function onResetCodeInput(event: Event) {
  const input = event.target as HTMLInputElement
  const digits = input.value.replace(/\D/g, '').slice(0, 6)
  resetCode.value = digits
  if (input.value !== digits) input.value = digits
  authError.value = ''
}
function onResetPasswordInput() {
  resetPasswordError.value = ''
  authError.value = ''
}
function backToResetEmail() {
  if (submitting.value) return
  resetStep.value = 'email'
  resetCode.value = ''
  resetNewPassword.value = ''
  resetConfirmPassword.value = ''
  resetPasswordError.value = ''
  authError.value = ''
  authNotice.value = ''
  resetCooldown()
  void nextTick(() => emailInput.value?.focus())
}
async function sendResetCode() {
  if (submitting.value) return
  authError.value = ''
  authNotice.value = ''
  resetPasswordError.value = ''
  const targetEmail = email.value.trim()
  if (!targetEmail) {
    authError.value = '请输入注册邮箱。'
    return
  }
  if (!auth.isSupabaseConfigured) {
    authError.value = '登录服务尚未配置，暂时无法发送重置验证码。'
    return
  }
  submitting.value = true
  try {
    const result = await withTimeout(auth.requestEmailPasswordReset(targetEmail), 35000, '发送重置验证码超时，请检查网络后重试。')
    resetEmail.value = result.email
    resetEmailVerified.value = result.emailVerified
    resetCode.value = ''
    resetNewPassword.value = ''
    resetConfirmPassword.value = ''
    resetPasswordError.value = ''
    resetStep.value = 'code'
    startCooldown(result.resendCooldownSeconds || 60)
    authNotice.value = result.emailVerified === false ? '该账号邮箱尚未验证；重置密码后会同时完成邮箱验证。' : ''
    await nextTick(() => resetCodeInput.value?.focus())
  } catch (error) {
    authError.value = authErrorMessage(error, 'reset')
  } finally {
    submitting.value = false
  }
}
async function resendResetCode() {
  if (resending.value || submitting.value || resendWait.value > 0) return
  authError.value = ''
  authNotice.value = ''
  resending.value = true
  try {
    const result = await withTimeout(auth.requestEmailPasswordReset(resetEmail.value), 35000, '发送重置验证码超时，请检查网络后重试。')
    resetEmailVerified.value = result.emailVerified
    authNotice.value = '新的重置验证码已发送，请检查收件箱和垃圾邮件。'
    startCooldown(result.resendCooldownSeconds || 60)
  } catch (error) {
    authError.value = authErrorMessage(error, 'reset')
    if (isRateLimitError(error)) {
      const match = (error instanceof Error ? error.message : '').match(/(\d+)\s*秒后/)
      startCooldown(match ? Math.max(1, Number(match[1])) : 60)
    }
  } finally {
    resending.value = false
  }
}
async function confirmResetPassword() {
  if (submitting.value) return
  authError.value = ''
  authNotice.value = ''
  resetPasswordError.value = ''
  if (!/^\d{6}$/.test(resetCode.value)) {
    authError.value = '请输入邮件中的 6 位数字重置验证码。'
    return
  }
  const newPassword = resetNewPassword.value
  if (newPassword.length < 6) {
    resetPasswordError.value = '新密码至少需要 6 位字符。'
    return
  }
  if (new TextEncoder().encode(newPassword).length > 72) {
    resetPasswordError.value = '新密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。'
    return
  }
  if (newPassword !== resetConfirmPassword.value) {
    resetPasswordError.value = '两次输入的新密码不一致，请重新确认。'
    return
  }
  const targetEmail = resetEmail.value
  const redirect = redirectTarget(route.query.redirect)
  submitting.value = true
  try {
    await withTimeout(auth.resetEmailPasswordWithCode(targetEmail, resetCode.value, newPassword), 35000, '重置密码请求超时，请检查网络后重试。')
    try {
      await withTimeout(auth.loginWithSupabase(targetEmail, newPassword), 20000, '登录请求超时，请检查网络后重试。')
    } catch (error) {
      email.value = targetEmail
      password.value = newPassword
      setView('login')
      authNotice.value = '密码已重置成功，请使用新密码登录。'
      authError.value = authErrorMessage(error, 'login')
      return
    }
    await router.push(redirect)
  } catch (error) {
    const message = authErrorMessage(error, 'reset')
    if ((error as { code?: string } | null)?.code === 'WEAK_PASSWORD') resetPasswordError.value = message
    else authError.value = message
  } finally {
    submitting.value = false
  }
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
function resetCooldown() {
  if (cooldownTimer) {
    clearInterval(cooldownTimer)
    cooldownTimer = undefined
  }
  resendAvailableAt.value = 0
  nowMs.value = Date.now()
}
function startCooldown(seconds: number) {
  resetCooldown()
  const duration = Math.max(0, seconds)
  resendAvailableAt.value = Date.now() + duration * 1000
  nowMs.value = Date.now()
  if (duration <= 0) return
  cooldownTimer = setInterval(() => {
    nowMs.value = Date.now()
    if (nowMs.value >= resendAvailableAt.value && cooldownTimer) {
      clearInterval(cooldownTimer)
      cooldownTimer = undefined
    }
  }, 500)
}
function openRegisterVerification(targetEmail: string, cooldownSeconds: number, passwordSnapshot: string) {
  verificationContext.value = 'register'
  verificationEmail.value = targetEmail
  verificationPassword.value = passwordSnapshot
  verificationRedirect.value = redirectTarget(route.query.redirect)
  verificationCode.value = ''
  verificationError.value = ''
  verificationMessage.value = ''
  verificationOpen.value = true
  finishing = false
  timedOutRegisterEmail.value = ''
  startCooldown(cooldownSeconds)
}
function reopenRegisterVerification() {
  if (!verificationEmail.value) return
  verificationContext.value = 'register'
  verificationCode.value = ''
  verificationOpen.value = true
  nowMs.value = Date.now()
}
function openLoginVerification() {
  if (!unverifiedEmail.value) return
  const samePending = verificationContext.value === 'login' && verificationEmail.value === unverifiedEmail.value
  if (samePending && resendWait.value > 0) {
    verificationPassword.value = unverifiedPassword.value || verificationPassword.value
    verificationRedirect.value = redirectTarget(route.query.redirect)
    if (!verificationMessage.value) verificationMessage.value = '验证码已发送，请检查收件箱和垃圾邮件。'
    verificationOpen.value = true
    finishing = false
    nowMs.value = Date.now()
    return
  }
  verificationContext.value = 'login'
  verificationEmail.value = unverifiedEmail.value
  verificationPassword.value = unverifiedPassword.value || password.value
  verificationRedirect.value = redirectTarget(route.query.redirect)
  verificationCode.value = ''
  verificationError.value = ''
  verificationMessage.value = ''
  verificationOpen.value = true
  finishing = false
  resetCooldown()
  void resendVerification()
}
function closeVerification() {
  if (verifying.value) return
  verificationOpen.value = false
  verificationError.value = ''
  verificationMessage.value = ''
  verificationCode.value = ''
}
function backToForm() {
  if (verifying.value) return
  closeVerification()
  void nextTick(() => emailInput.value?.focus())
}
async function resendVerification() {
  if (resending.value || verifying.value || resendWait.value > 0) return
  const targetEmail = verificationEmail.value
  verificationError.value = ''
  verificationMessage.value = ''
  resending.value = true
  try {
    const result = await withTimeout(auth.resendEmailVerification(targetEmail), 35000, '发送验证码超时，请检查网络后重试。')
    verificationMessage.value = '新的验证码已发送，请检查收件箱和垃圾邮件。'
    startCooldown(result.resendCooldownSeconds || 60)
  } catch (error) {
    verificationError.value = authErrorMessage(error, 'verify')
    if (isRateLimitError(error)) {
      const match = (error instanceof Error ? error.message : '').match(/(\d+)\s*秒后/)
      startCooldown(match ? Math.max(1, Number(match[1])) : 60)
    }
  } finally {
    resending.value = false
  }
}
function onCodeInput(event: Event) {
  const input = event.target as HTMLInputElement
  const digits = input.value.replace(/\D/g, '').slice(0, 6)
  verificationCode.value = digits
  if (input.value !== digits) input.value = digits
  verificationError.value = ''
}
async function finishVerification(targetOverride?: string) {
  if (finishing) return
  finishing = true
  const target = targetOverride || verificationRedirect.value || redirectTarget(route.query.redirect)
  verificationOpen.value = false
  verificationCode.value = ''
  verificationEmail.value = ''
  verificationPassword.value = ''
  verificationError.value = ''
  verificationMessage.value = ''
  resetCooldown()
  await router.push(target)
}
async function submitVerification() {
  if (verifying.value || resending.value) return
  const submittedEmail = verificationEmail.value
  const submittedPassword = verificationPassword.value
  const submittedCode = verificationCode.value
  const submittedRedirect = verificationRedirect.value || redirectTarget(route.query.redirect)
  verificationError.value = ''
  verificationMessage.value = ''
  if (!/^\d{6}$/.test(submittedCode)) {
    verificationError.value = '请输入邮件中的 6 位数字验证码。'
    return
  }
  verifying.value = true
  try {
    await withTimeout(auth.verifyEmailWithCode(submittedEmail, submittedCode), 35000, '验证码校验超时，请检查网络后重试。')
    try {
      await withTimeout(auth.loginWithSupabase(submittedEmail, submittedPassword), 20000, '登录请求超时，请检查网络后重试。')
    } catch (error) {
      if (isEmailNotConfirmedError(error)) {
        verificationError.value = '邮箱验证尚未生效，请稍等片刻后重试，或重新发送验证码。'
        return
      }
      if (isInvalidCredentialsError(error)) {
        verificationMessage.value = '邮箱验证成功。'
        verificationError.value = '密码校验未通过，请关闭弹窗后重新登录。'
        return
      }
      throw error
    }
    await finishVerification(submittedRedirect)
  } catch (error) {
    verificationError.value = authErrorMessage(error, 'verify')
  } finally {
    verifying.value = false
  }
}
function showAccountExists(targetEmail: string, emailVerified: boolean | null = null) {
  accountExists.value = true
  if (timedOutRegisterEmail.value && timedOutRegisterEmail.value === targetEmail.toLowerCase()) {
    passwordError.value = '上次注册可能已创建账号并发送验证码；请检查邮箱，或直接登录后重发验证码。'
  } else if (emailVerified === false) {
    passwordError.value = '账号已经存在，但邮箱尚未验证；可通过邮箱验证码重置密码并完成验证。'
  } else {
    passwordError.value = '账号已经存在，请直接登录；忘记密码可在下方用邮箱验证码重置。'
  }
}
async function submit() {
  if (submitting.value) return
  if (view.value === 'forgot') {
    if (resetStep.value === 'email') await sendResetCode()
    else await confirmResetPassword()
    return
  }
  const submittedEmail = email.value.trim()
  const submittedPassword = password.value
  authError.value = ''
  passwordError.value = ''
  accountExists.value = false
  loginNeedsReset.value = false
  if (!auth.isSupabaseConfigured) {
    authError.value = '登录服务尚未配置，暂时无法登录，请稍后重试。'
    return
  }
  submitting.value = true
  try {
    if (view.value === 'register') {
      const result = await withTimeout(auth.registerEmailAccount(submittedEmail, submittedPassword), 35000, '注册请求超时，请检查网络后重试。')
      if (result.status === 'account-exists') {
        showAccountExists(submittedEmail, result.emailVerified)
        return
      }
      openRegisterVerification(result.email, result.resendCooldownSeconds, submittedPassword)
      return
    }
    unverifiedEmail.value = ''
    unverifiedPassword.value = ''
    try {
      await withTimeout(auth.loginWithSupabase(submittedEmail, submittedPassword), 20000, '登录请求超时，请检查网络后重试。')
    } catch (error) {
      if (isEmailNotConfirmedError(error)) {
        passwordError.value = '邮箱尚未验证，请先完成邮件验证。'
        unverifiedEmail.value = submittedEmail.toLowerCase()
        unverifiedPassword.value = submittedPassword
        return
      }
      if (isInvalidCredentialsError(error)) {
        loginNeedsReset.value = true
        authError.value = '邮箱或密码不正确，请检查后重试，或用邮箱验证码重置密码。'
        return
      }
      throw error
    }
    await router.push(redirectTarget(route.query.redirect))
  } catch (error) {
    if (view.value === 'register' && isAccountExistsError(error)) {
      showAccountExists(submittedEmail, emailVerifiedFromError(error))
      return
    }
    if (view.value === 'register' && /超时/.test(error instanceof Error ? error.message : '')) {
      timedOutRegisterEmail.value = submittedEmail.toLowerCase()
    }
    authError.value = authErrorMessage(error, view.value)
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
        <button v-if="view === 'forgot'" type="button" class="back-button" :disabled="submitting" @click="setView('login')"><ChevronLeft :size="16" /> 返回登录</button>
        <p class="eyebrow">{{ view === 'register' ? 'CREATE YOUR ACCOUNT' : view === 'forgot' ? 'RESET PASSWORD' : 'WELCOME BACK' }}</p><h2>{{ title }}</h2><p class="login-subtitle">{{ subtitle }}</p>
        <p v-if="offlineFile" class="offline-file-note" role="status">当前为离线单文件页面，无法连接真实注册/登录与邮箱验证服务。请通过本地开发地址 <strong>http://localhost:5173</strong> 打开本页。</p>

        <div v-if="view !== 'forgot'" class="auth-tabs" role="group" aria-label="登录或注册"><button type="button" :disabled="submitting" :aria-pressed="view === 'login'" :class="{ 'is-active': view === 'login' }" @click="setView('login')">登录</button><button type="button" :disabled="submitting" :aria-pressed="view === 'register'" :class="{ 'is-active': view === 'register' }" @click="setView('register')">注册</button></div>
        <form class="login-form" @submit.prevent="submit">
          <div v-if="view !== 'forgot' || resetStep === 'email'" class="field-group">
            <label for="login-email">邮箱地址</label>
            <div class="input-shell"><Mail :size="18" aria-hidden="true" /><input id="login-email" ref="emailInput" v-model="email" type="email" autocomplete="email" required maxlength="254" :disabled="submitting" placeholder="name@example.com" @input="onEmailInput" /></div>
          </div>
          <div v-if="view !== 'forgot'" class="field-group">
            <label for="login-password">密码</label>
            <div class="input-shell" :class="{ 'has-error': Boolean(passwordError) }"><LockKeyhole :size="18" aria-hidden="true" /><input id="login-password" ref="passwordInput" v-model="password" :type="showPassword ? 'text' : 'password'" :autocomplete="view === 'login' ? 'current-password' : 'new-password'" required minlength="6" maxlength="72" :disabled="submitting" :aria-invalid="Boolean(passwordError)" :aria-describedby="passwordError ? 'password-error' : undefined" placeholder="至少 6 位字符" @input="onPasswordInput" /><button type="button" class="password-toggle" :aria-label="showPassword ? '隐藏密码' : '显示密码'" :aria-pressed="showPassword" :title="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"><Eye v-if="showPassword" :size="18" /><EyeOff v-else :size="18" /></button></div>
            <p v-if="passwordError" id="password-error" class="field-error" role="alert">{{ passwordError }}</p>
          </div>
          <template v-if="view === 'forgot' && resetStep === 'code'">
            <div class="reset-summary">
              <p>重置验证码已发送至 <strong>{{ resetEmail }}</strong></p>
              <p>验证码 10 分钟内有效；没收到请检查垃圾邮件，稍后可重新发送。</p>
              <p v-if="resetEmailVerified === false" class="reset-summary__warn">该账号邮箱尚未验证，重置成功后会自动完成邮箱验证。</p>
            </div>
            <div class="field-group">
              <label for="reset-code">6 位邮箱验证码</label>
              <input id="reset-code" ref="resetCodeInput" class="reset-code-input" :value="resetCode" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]*" placeholder="000000" :disabled="submitting || resending" @input="onResetCodeInput" />
            </div>
            <div class="field-group">
              <label for="reset-new-password">新密码</label>
              <div class="input-shell" :class="{ 'has-error': Boolean(resetPasswordError) }"><LockKeyhole :size="18" aria-hidden="true" /><input id="reset-new-password" v-model="resetNewPassword" :type="showResetPassword ? 'text' : 'password'" autocomplete="new-password" required minlength="6" maxlength="72" :disabled="submitting" :aria-invalid="Boolean(resetPasswordError)" :aria-describedby="resetPasswordError ? 'reset-password-error' : undefined" placeholder="至少 6 位字符" @input="onResetPasswordInput" /><button type="button" class="password-toggle" :aria-label="showResetPassword ? '隐藏密码' : '显示密码'" :aria-pressed="showResetPassword" @click="showResetPassword = !showResetPassword"><Eye v-if="showResetPassword" :size="18" /><EyeOff v-else :size="18" /></button></div>
            </div>
            <div class="field-group">
              <label for="reset-confirm-password">确认新密码</label>
              <div class="input-shell" :class="{ 'has-error': Boolean(resetPasswordError) }"><LockKeyhole :size="18" aria-hidden="true" /><input id="reset-confirm-password" v-model="resetConfirmPassword" :type="showResetPassword ? 'text' : 'password'" autocomplete="new-password" required minlength="6" maxlength="72" :disabled="submitting" :aria-invalid="Boolean(resetPasswordError)" :aria-describedby="resetPasswordError ? 'reset-password-error' : undefined" placeholder="再次输入新密码" @input="onResetPasswordInput" /></div>
              <p v-if="resetPasswordError" id="reset-password-error" class="field-error" role="alert">{{ resetPasswordError }}</p>
            </div>
          </template>
          <div v-if="view === 'login'" class="login-options"><button type="button" :disabled="submitting" @click="goToPasswordReset">忘记密码？</button></div>
          <label v-if="view === 'register'" class="consent"><input type="checkbox" required :disabled="submitting" /><span>我已阅读并同意服务说明与<button type="button" class="inline-link" @click.prevent="privacyOpen = true">隐私政策</button>，并了解录音将用于练习分析。</span></label>
          <button class="button button--primary button--wide login-submit" type="submit" :disabled="submitting"><LoaderCircle v-if="submitting" :size="18" class="spin" />{{ submitLabel }} <ArrowRight v-if="!submitting" :size="18" /></button>
          <div v-if="view === 'forgot' && resetStep === 'code'" class="reset-actions">
            <button type="button" class="button button--secondary button--wide" :disabled="resending || submitting || resendWait > 0" @click="resendResetCode"><LoaderCircle v-if="resending" :size="16" class="spin" />{{ resendLabel }}</button>
            <button type="button" class="verify-back" :disabled="submitting" @click="backToResetEmail"><ChevronLeft :size="15" /> 返回修改邮箱</button>
          </div>
          <button v-if="view === 'login' && unverifiedEmail" type="button" class="button button--secondary button--wide verify-entry" :disabled="submitting" @click="openLoginVerification"><MailCheck :size="17" /> 验证邮箱并登录</button>
          <button v-if="view === 'login' && loginNeedsReset" type="button" class="button button--secondary button--wide verify-entry" :disabled="submitting" @click="goToPasswordReset"><MailCheck :size="17" /> 用邮箱验证码重置密码</button>
          <p v-if="authError" class="auth-error" role="alert">{{ authError }}</p>
          <p v-if="authNotice" class="reset-success" role="status"><Check :size="15" /> {{ authNotice }}</p>
        </form>
        <p v-if="view === 'login'" class="auth-switch">还没有账号？ <button type="button" :disabled="submitting" @click="setView('register')">免费注册</button></p>
        <template v-else-if="view === 'register' && accountExists">
          <p class="auth-switch">已经有账号？ <button type="button" :disabled="submitting" @click="switchToLogin">返回登录</button></p>
          <button type="button" class="forgot-entry" :disabled="submitting" @click="goToPasswordReset">忘记密码？用邮箱验证码重置</button>
        </template>
        <p v-else-if="view === 'forgot'" class="auth-switch">想起密码了？ <button type="button" :disabled="submitting" @click="setView('login')">返回登录</button></p>
        <button v-if="pendingRegisterVerification" type="button" class="verify-reopen" @click="reopenRegisterVerification"><MailCheck :size="16" /> 邮箱验证未完成？重新查看验证提示</button>
      </div>
      <footer><button type="button" @click="privacyOpen = true">隐私政策</button><span>·</span><button type="button" @click="router.push('/')">查看产品演示</button><span>·</span><p>仅限 18 岁以上用户</p></footer>
    </main>

    <BaseModal :open="verificationOpen" labelledby="email-verify-title" describedby="email-verify-desc" size="sm" close-label="关闭邮箱验证提示" :close-on-backdrop="!verifying" @close="closeVerification">
      <div class="verify-dialog">
        <span class="verify-dialog__icon"><MailCheck :size="26" /></span>
        <p class="eyebrow">EMAIL VERIFICATION</p>
        <h2 id="email-verify-title">请检查邮箱并完成验证</h2>
        <p id="email-verify-desc" class="verify-lead">
          <template v-if="verificationContext === 'login'">登录前需要先完成邮箱验证。请查收发送至 <strong>{{ verificationEmail }}</strong> 的 6 位验证码。</template>
          <template v-else>验证码已发送至 <strong>{{ verificationEmail }}</strong>，请输入邮件中的 6 位数字验证码。</template>
        </p>
        <ol class="verify-steps">
          <li>打开邮箱，查找来自 <strong>AISpeak 爱说</strong> 的验证邮件。</li>
          <li>输入邮件中的 6 位数字验证码；验证码 10 分钟内有效，仅可使用一次。</li>
          <li>验证通过后会自动登录，并直接进入学习空间。</li>
        </ol>
        <p class="verify-hint">没收到？请检查垃圾邮件或广告邮件夹，确认邮箱填写正确；稍后可重新发送。</p>
        <form class="verify-form" @submit.prevent="submitVerification">
          <label class="code-field">
            <span>6 位邮箱验证码</span>
            <input :value="verificationCode" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]*" placeholder="000000" aria-label="6 位邮箱验证码" data-autofocus :disabled="verifying || resending" @input="onCodeInput" />
          </label>
          <p v-if="verificationError" class="auth-error verify-feedback" role="alert">{{ verificationError }}</p>
          <p v-if="verificationMessage" class="reset-success verify-feedback" role="status"><Check :size="15" /> {{ verificationMessage }}</p>
          <div class="verify-actions">
            <button type="submit" class="button button--primary button--wide" :disabled="!canSubmitCode"><LoaderCircle v-if="verifying" :size="17" class="spin" />{{ verificationButtonLabel }}</button>
            <button type="button" class="button button--secondary button--wide" :disabled="resending || verifying || resendWait > 0" @click="resendVerification"><LoaderCircle v-if="resending" :size="16" class="spin" />{{ resendLabel }}</button>
          </div>
        </form>
        <button type="button" class="verify-back" :disabled="verifying" @click="backToForm">返回修改邮箱</button>
      </div>
    </BaseModal>

    <BaseModal :open="privacyOpen" labelledby="privacy-title" describedby="privacy-desc" size="md" close-label="关闭隐私政策" @close="privacyOpen = false">
      <div class="privacy-dialog">
        <p class="eyebrow">PRIVACY &amp; DATA</p>
        <h2 id="privacy-title">隐私政策与数据处理说明（草案）</h2>
        <p id="privacy-desc" class="privacy-lead">本说明用于解释当前产品如何收集与处理你的数据；正式上线前仍需完成法律审阅与用户同意流程。</p>
        <div class="privacy-block"><h3>我们处理哪些数据</h3><ul><li>账号信息：邮箱、昵称；可选备考考试、目标分与考试日期。</li><li>练习数据：你的录音、语音转写、客观指标（时长、词数、WPM）与练习报告。</li><li>反馈数据：报告评分与说明、本机帮助反馈。</li></ul></div>
        <div class="privacy-block"><h3>用途与第三方处理</h3><ul><li>录音仅用于本次练习的转写、分析与反馈，不用于捆绑营销。</li><li>使用 Supabase 进行账号认证与私有云存储；使用 MOSS 进行实时语音识别/对话；使用 DeepSeek 生成有证据依据的反馈；使用嵌入模型检索教学文档。</li><li>模型调用由后端服务端发起，API 密钥不会下发到浏览器，也不会写入日志或报告。</li></ul></div>
        <div class="privacy-block"><h3>保留期限与删除</h3><ul><li>真实录音默认保留 30 天，可在报告或练习复盘中提前删除；删除后音频与访问链接失效，文本报告保留。</li><li>个人中心提供文本导出与账号删除入口；真实账号的删除会同步清理账号与关联数据。</li></ul></div>
        <div class="privacy-block"><h3>邮箱验证与本机数据</h3><ul><li>注册或重置密码时我们会向你的邮箱发送 6 位验证码用于确认邮箱归属；验证码仅保存加盐哈希并在 10 分钟后失效。</li><li>收藏、帮助反馈与有效练习时长默认保存在当前浏览器，并按登录邮箱隔离；它们不会替代云端账号或成绩。</li><li>所有分数均为 AI 练习反馈，非官方成绩。</li></ul></div>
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
.offline-file-note { margin-top: 14px; padding: 12px 13px; border: 1px solid var(--warning-line); border-radius: var(--radius-lg); color: var(--warning-ink); background: var(--warning-soft); font-size: var(--text-xs); line-height: 1.75; overflow-wrap: anywhere; }
.offline-file-note strong { font-weight: 700; }
.back-button { display: flex; align-items: center; gap: 4px; min-height: 44px; margin-bottom: 18px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: var(--text-xs); cursor: pointer; }
.auth-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 30px; padding: 4px; border-radius: var(--radius-lg); background: var(--canvas); }
.auth-tabs button { min-height: 44px; border: 0; border-radius: var(--radius-md); color: var(--muted); background: transparent; font-size: var(--text-sm); cursor: pointer; }
.auth-tabs button:disabled { opacity: .6; cursor: not-allowed; }
.auth-tabs button.is-active { color: var(--forest); background: var(--surface); box-shadow: var(--shadow-sm); font-weight: 650; }
.login-form { display: grid; gap: 21px; margin-top: 27px; }
.login-form .field-group > label { display: block; margin-bottom: 8px; color: var(--text-soft); font-size: var(--text-sm); font-weight: 550; }
.input-shell { display: flex; align-items: center; gap: 10px; padding: 0 13px; border: 1px solid var(--line); border-radius: var(--radius-lg); color: var(--muted); background: var(--surface); }
.input-shell:focus-within { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.input-shell.has-error { border-color: var(--danger); background: var(--danger-soft-2); }
.input-shell.has-error:focus-within { border-color: var(--danger); box-shadow: 0 0 0 3px rgba(180, 77, 63, .12); }
.input-shell input { height: 50px; min-width: 0; flex: 1; border: 0; outline: 0; color: var(--ink); background: transparent; font-size: var(--text-md); }
.input-shell input:focus-visible { outline: none; }
.input-shell input:disabled { color: var(--muted); cursor: not-allowed; opacity: .78; }
.input-shell button { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; flex: 0 0 auto; margin-right: -8px; border: 0; border-radius: 50%; color: var(--muted); background: transparent; cursor: pointer; }
.input-shell button:hover { color: var(--forest); background: var(--mint-soft); }
.field-error { margin-top: 7px; color: var(--danger); font-size: var(--text-xs); font-weight: 550; line-height: 1.6; }
.login-options { display: flex; align-items: center; justify-content: flex-end; margin-top: -5px; }
.login-options button, .auth-switch button { min-height: 32px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 650; cursor: pointer; }
.consent { display: flex; align-items: flex-start; gap: 8px; }
.consent input { margin-top: 3px; accent-color: var(--forest); }
.consent span { color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; }
.inline-link { padding: 0; border: 0; color: var(--forest); background: transparent; font-size: inherit; font-weight: 650; text-decoration: underline; text-underline-offset: 2px; cursor: pointer; }
.login-submit { min-height: 50px; margin-top: 2px; font-size: var(--text-md); }
.verify-entry { min-height: 46px; margin-top: -4px; font-size: var(--text-sm); }
.reset-summary { padding: 14px 15px; border: 1px solid var(--mint-line); border-radius: var(--radius-lg); background: var(--mint-soft); }
.reset-summary p { margin: 0; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; overflow-wrap: anywhere; }
.reset-summary p + p { margin-top: 4px; }
.reset-summary strong { color: var(--ink); font-weight: 650; }
.reset-summary .reset-summary__warn { color: var(--warning-ink); }
.reset-code-input { width: 100%; height: 56px; padding: 0 16px; border: 1px solid var(--line); border-radius: var(--radius-lg); outline: 0; color: var(--ink); background: var(--surface-field); font-size: 26px; font-weight: 750; letter-spacing: 10px; text-align: center; font-variant-numeric: tabular-nums; }
.reset-code-input::placeholder { color: var(--line-strong); }
.reset-code-input:focus { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.reset-code-input:disabled { color: var(--muted); cursor: not-allowed; opacity: .78; }
.reset-actions { display: grid; gap: 8px; margin-top: -6px; }
.reset-actions .verify-back { margin-top: 0; }
.forgot-entry { display: flex; align-items: center; justify-content: center; width: 100%; min-height: 40px; margin-top: 2px; padding: 0 8px; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 650; cursor: pointer; }
.forgot-entry:hover:not(:disabled) { text-decoration: underline; text-underline-offset: 3px; }
.forgot-entry:disabled { opacity: .55; cursor: not-allowed; }
.reset-success { display: flex; align-items: center; gap: 6px; padding: 13px; border-radius: var(--radius-lg); color: var(--success); background: var(--mint-soft); font-size: var(--text-xs); line-height: 1.7; }
.auth-error { padding: 12px 13px; border-radius: var(--radius-lg); color: var(--danger); background: var(--danger-soft); font-size: var(--text-xs); line-height: 1.7; }
.auth-switch { margin-top: 25px; color: var(--muted); font-size: var(--text-sm); text-align: center; }
.auth-switch button { font-size: var(--text-sm); }
.verify-reopen { display: flex; align-items: center; justify-content: center; gap: 6px; width: 100%; min-height: 44px; margin-top: 14px; padding: 0 8px; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 650; cursor: pointer; }
.verify-reopen:hover { text-decoration: underline; text-underline-offset: 3px; }
.login-form-panel > footer { display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 42px; color: var(--muted); font-size: var(--text-2xs); }
.login-form-panel > footer button { min-height: 36px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: var(--text-2xs); cursor: pointer; }
.login-form-panel > footer button:hover { color: var(--forest); text-decoration: underline; text-underline-offset: 2px; }
.verify-dialog__icon { display: inline-flex; align-items: center; justify-content: center; width: 54px; height: 54px; margin-bottom: 16px; border-radius: 50%; color: var(--forest); background: var(--mint); }
.verify-dialog h2 { margin-top: 8px; font-size: 27px; line-height: 1.35; letter-spacing: -.5px; }
.verify-lead { margin-top: 12px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; overflow-wrap: anywhere; }
.verify-lead strong { color: var(--ink); font-weight: 650; }
.verify-steps { display: grid; gap: 7px; margin: 18px 0 0; padding: 15px 16px 15px 34px; border-radius: var(--radius-lg); background: var(--canvas); color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; }
.verify-steps strong { color: var(--ink); font-weight: 650; }
.verify-hint { margin-top: 13px; color: var(--muted); font-size: var(--text-xs); line-height: 1.75; }
.verify-form { margin-top: 18px; }
.code-field > span { display: block; margin-bottom: 8px; color: var(--text-soft); font-size: var(--text-sm); font-weight: 550; }
.code-field input { width: 100%; height: 58px; padding: 0 16px; border: 1px solid var(--line); border-radius: var(--radius-lg); outline: 0; color: var(--ink); background: var(--surface-field); font-size: 28px; font-weight: 750; letter-spacing: 10px; text-align: center; font-variant-numeric: tabular-nums; }
.code-field input::placeholder { color: var(--line-strong); }
.code-field input:focus { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.verify-feedback { margin-top: 12px; }
.verify-actions { display: grid; gap: 10px; margin-top: 16px; }
.verify-back { display: flex; align-items: center; justify-content: center; width: 100%; min-height: 44px; margin-top: 8px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: var(--text-xs); font-weight: 600; cursor: pointer; }
.verify-back:hover:not(:disabled) { color: var(--forest); text-decoration: underline; text-underline-offset: 3px; }
.verify-back:disabled { opacity: .5; cursor: not-allowed; }
.auth-switch button:disabled, .login-options button:disabled, .back-button:disabled { opacity: .55; cursor: not-allowed; }
.privacy-dialog h2 { margin-top: 8px; font-size: 25px; letter-spacing: -.5px; }
.privacy-lead { margin-top: 10px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; }
.privacy-block { margin-top: 18px; padding-top: 16px; border-top: 1px solid var(--line-soft); }
.privacy-block h3 { font-size: var(--text-sm); }
.privacy-block ul { display: grid; gap: 6px; margin: 8px 0 0; padding-left: 18px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.75; }
.privacy-dialog__actions { display: flex; justify-content: flex-end; margin-top: 22px; }
@keyframes login-enter { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@media (max-width: 1050px) { .login-page { grid-template-columns: minmax(400px, .9fr) 1.1fr; } .login-brand-panel { padding-left: 38px; padding-right: 38px; } .login-brand-copy h1 { font-size: 45px; } }
@media (max-width: 800px) { .login-page { display: block; background: var(--canvas); } .login-brand-panel { display: none; } .login-form-panel { min-height: 100vh; padding: 28px 23px; background: radial-gradient(circle at 100% 0%, rgba(221, 205, 240, .4), transparent 38%), var(--canvas); } .mobile-login-logo { display: block; margin-bottom: 35px; } .mobile-login-logo h1 { margin-top: 25px; font-size: 32px; line-height: 1.4; } .mobile-login-logo h1 em { color: var(--accent-dark); font-family: var(--font-editorial); font-size: .68em; font-style: italic; } .login-form-wrap { padding: 31px 27px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); box-shadow: var(--shadow); } .login-form-wrap h2 { font-size: 29px; } }
@media (max-width: 460px) { .mobile-login-logo h1 { font-size: 28px; } .login-form-wrap { padding: 27px 21px; } .login-form-panel > footer { flex-wrap: wrap; } .code-field input { letter-spacing: 8px; } }
@media (prefers-reduced-motion: reduce) { .login-brand-panel__top, .login-brand-copy, .sample-feedback, .login-form-panel { animation: none; } }
</style>
