<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Check, ChevronLeft, Eye, EyeOff, LockKeyhole, Mail, Quote, ShieldCheck, Sparkles } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import { useAuthStore } from '../stores/auth'
import { redirectTarget } from '../router'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const view = ref<'login' | 'register' | 'forgot'>(route.query.mode === 'register' ? 'register' : 'login')
const email = ref('demo@aispeak.cn')
const password = ref('aispeak')
const showPassword = ref(false)
const resetSent = ref(false)
const submitting = ref(false)
const authError = ref('')
const authNotice = ref('')
const title = computed(() => view.value === 'login' ? '欢迎回来，继续开口' : view.value === 'register' ? '从第一次有效练习开始' : '找回你的账号')
const serviceText = computed(() => auth.serviceStatus === 'connected' ? 'Supabase 已连接' : auth.serviceStatus === 'checking' ? '正在检查 Supabase 服务' : auth.serviceStatus === 'unavailable' ? '服务未连接 · 可使用本地演示' : '本地演示模式')
watch(() => route.query.mode, (mode) => { if (mode === 'register') view.value = 'register' })
void auth.initialize()
function submitDemo() {
  if (view.value === 'register') auth.register(email.value)
  else auth.login(email.value)
  void router.push(redirectTarget(route.query.redirect))
}
async function submit() {
  if (view.value === 'forgot') {
    resetSent.value = true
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
      const requiresConfirmation = await auth.registerWithSupabase(email.value, password.value)
      if (requiresConfirmation) {
        authNotice.value = '注册已提交。请先检查邮箱并完成验证，再返回登录；未验证邮箱不能创建练习。'
        return
      }
    } else await auth.loginWithSupabase(email.value, password.value)
    await router.push(redirectTarget(route.query.redirect))
  } catch (error) {
    const message = error instanceof Error ? error.message : ''
    authError.value = message.includes('Email not confirmed')
      ? '邮箱尚未验证，请先完成邮件确认。'
      : message.includes('Invalid login credentials')
        ? '邮箱或密码不正确，请重新输入。'
        : message.includes('User already registered')
          ? '该邮箱已注册，请直接登录。'
          : message.includes('rate limit')
            ? '请求过于频繁，请稍后重试。'
            : '登录服务暂不可用，请稍后重试，或使用下方本地演示。'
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
      <div class="sample-feedback"><div class="sample-feedback__heading"><span><Sparkles :size="17" /></span><p>这次最值得保留的亮点</p><small>AI 练习反馈</small></div><h3>你用真实细节，让经历变得可信。</h3><blockquote><Quote :size="14" /> “Now I can prepare a meal for my family, and that makes me feel proud.”</blockquote><div class="sample-feedback__footer"><span>下一步</span><p>用 60 秒重讲“困难—行动—变化”</p><ArrowRight :size="16" /></div></div>
      <footer><ShieldCheck :size="15" /> AI 练习反馈，非官方成绩</footer>
    </section>

    <main class="login-form-panel">
      <div class="mobile-login-logo"><BrandLogo /><h1><span>AISpeak 爱说</span><br /><em>让每一次练习，都带来进步。</em></h1></div>
      <div class="login-form-wrap">
        <button v-if="view === 'forgot'" class="back-button" @click="view = 'login'; resetSent = false"><ChevronLeft :size="16" /> 返回登录</button>
        <p class="eyebrow">{{ view === 'register' ? 'CREATE YOUR ACCOUNT' : view === 'forgot' ? 'RESET PASSWORD' : 'WELCOME BACK' }}</p><h2>{{ title }}</h2><p class="login-subtitle">{{ view === 'login' ? '登录后，接着上次的进步继续。' : view === 'register' ? '注册后即可开始第一次口语练习。' : '输入注册邮箱，我们会生成演示重置说明。' }}</p>

        <div v-if="view !== 'forgot'" class="auth-tabs" role="group" aria-label="登录或注册"><button :class="{ 'is-active': view === 'login' }" @click="view = 'login'">登录</button><button :class="{ 'is-active': view === 'register' }" @click="view = 'register'">注册</button></div>
        <form class="login-form" @submit.prevent="submit">
          <label><span>邮箱地址</span><div class="input-shell"><Mail :size="18" /><input v-model="email" type="email" autocomplete="email" required placeholder="name@example.com" /></div></label>
          <label v-if="view !== 'forgot'"><span>密码</span><div class="input-shell"><LockKeyhole :size="18" /><input v-model="password" :type="showPassword ? 'text' : 'password'" :autocomplete="view === 'login' ? 'current-password' : 'new-password'" required minlength="6" placeholder="至少 6 位字符" /><button type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"><EyeOff v-if="showPassword" :size="17" /><Eye v-else :size="17" /></button></div></label>
          <div v-if="view === 'login'" class="login-options"><label><input type="checkbox" checked /> 记住我</label><button type="button" @click="view = 'forgot'">忘记密码？</button></div>
          <label v-if="view === 'register'" class="consent"><input type="checkbox" required /><span>我已阅读并同意服务说明与<RouterLink to="/profile">隐私政策</RouterLink>，并了解录音将用于练习分析。</span></label>
          <button class="button button--primary button--wide login-submit" type="submit" :disabled="submitting">{{ submitting ? '正在验证…' : view === 'login' ? '进入 AISpeak爱说' : view === 'register' ? '创建账号并开始' : '生成演示重置说明' }} <ArrowRight :size="18" /></button>
          <p v-if="authError" class="auth-error" role="alert">{{ authError }}</p>
          <p v-if="authNotice" class="reset-success" role="status"><Check :size="15" /> {{ authNotice }}</p>
          <p v-if="resetSent" class="reset-success" role="status"><Check :size="15" /> 演示重置说明已生成；当前不会发送邮件，正式环境需接入服务器。</p>
        </form>
        <div v-if="view !== 'forgot'" class="demo-note"><span>{{ serviceText }}</span><p v-if="auth.isSupabaseConfigured">真实登录由 Supabase 验证；下方“使用本地演示账号”只用于服务降级，不代表真实账号或云端同步。</p><p v-else>已预填演示账号，直接点击即可体验；登录状态仅保存在本机浏览器，不代表真实账号或云端同步。</p><button type="button" class="demo-login" @click="submitDemo">使用本地演示账号</button></div>
        <p class="auth-switch">{{ view === 'login' ? '还没有账号？' : view === 'register' ? '已经有账号？' : '想起密码了？' }} <button @click="view = view === 'login' ? 'register' : 'login'; resetSent = false">{{ view === 'login' ? '免费注册' : '返回登录' }}</button></p>
      </div>
      <footer><RouterLink to="/profile">隐私政策</RouterLink><span>·</span><button @click="router.push('/')">查看产品演示</button><span>·</span><p>仅限 18 岁以上用户</p></footer>
    </main>
  </div>
</template>

<style scoped>
.login-page { min-height: 100vh; display: grid; grid-template-columns: minmax(480px, 1.05fr) .95fr; background: var(--surface); }
.login-brand-panel { position: relative; display: flex; flex-direction: column; overflow: hidden; padding: 38px clamp(40px, 5vw, 78px) 28px; color: var(--ink); background: radial-gradient(circle at 82% 18%, rgba(221,205,240,.65), transparent 34%), radial-gradient(circle at 70% 72%, rgba(191,232,207,.55), transparent 35%), radial-gradient(circle at 15% 85%, rgba(255,215,190,.5), transparent 32%), #fbf8f3; }
.login-brand-panel::before { content: ''; position: absolute; right: -120px; bottom: 5%; width: 400px; height: 400px; border: 1px solid rgba(217,138,106,.12); border-radius: 50%; box-shadow: 0 0 0 70px rgba(191,232,207,.09), 0 0 0 140px rgba(221,205,240,.08); }
.login-brand-panel__top { position: relative; z-index: 1; display: flex; align-items: center; justify-content: space-between; animation: login-enter .45s ease both; }
.login-brand-panel__top > span { color: var(--muted); font-size: 10px; font-weight: 600; letter-spacing: 1.8px; }
.login-brand-copy { position: relative; z-index: 1; margin-top: clamp(60px, 9vh, 100px); animation: login-enter .5s .07s ease both; }
.login-brand-copy .eyebrow { color: var(--forest-light); letter-spacing: 1.4px; }
.login-brand-copy h1 { margin-top: 18px; color: var(--ink); font-size: clamp(42px, 4.3vw, 62px); font-weight: 750; line-height: 1.3; letter-spacing: -2px; }
.login-brand-copy h1 em { display: inline-block; color: var(--accent); font-family: var(--font-editorial); font-size: .62em; font-weight: 500; font-style: italic; letter-spacing: -1.3px; }
.login-brand-copy > p:not(.eyebrow) { margin-top: 24px; color: var(--text-soft); font-size: 14px; line-height: 1.9; }
.login-benefits { display: grid; gap: 12px; margin-top: 28px; }
.login-benefits span { display: flex; align-items: center; gap: 9px; color: var(--text-soft); font-size: 13px; }
.login-benefits svg { color: var(--success); }
.sample-feedback { position: relative; z-index: 1; max-width: 500px; margin-top: clamp(38px, 6vh, 65px); padding: 24px; border: 1px solid rgba(255,255,255,.85); border-radius: 17px; background: rgba(255,253,249,.72); box-shadow: 0 22px 55px rgba(91,65,48,.12); backdrop-filter: blur(12px); transform: rotate(-1.3deg); animation: login-enter .55s .14s ease both; }
.sample-feedback__heading { display: flex; align-items: center; gap: 8px; }
.sample-feedback__heading > span { display: inline-flex; color: var(--accent-dark); }
.sample-feedback__heading p { color: var(--text-soft); font-size: 11px; }
.sample-feedback__heading small { margin-left: auto; color: var(--muted); font-size: 10px; }
.sample-feedback h3 { margin-top: 14px; font-size: 16px; }
.sample-feedback blockquote { display: flex; gap: 6px; margin: 11px 0 0; color: var(--text-soft); font-family: var(--font-editorial); font-size: 13px; line-height: 1.75; }
.sample-feedback blockquote svg { flex: 0 0 auto; margin-top: 2px; }
.sample-feedback__footer { display: flex; align-items: center; gap: 8px; margin-top: 17px; padding-top: 15px; border-top: 1px solid var(--line); }
.sample-feedback__footer span { padding: 4px 6px; border-radius: 5px; color: var(--forest); background: var(--primary); font-size: 9px; font-weight: 700; }
.sample-feedback__footer p { color: var(--text-soft); font-size: 11px; }
.sample-feedback__footer svg { margin-left: auto; color: var(--forest-light); }
.login-brand-panel > footer { position: relative; z-index: 1; display: flex; align-items: center; gap: 6px; margin-top: auto; padding-top: 32px; color: var(--muted); font-size: 11px; }
.login-form-panel { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 42px 34px 24px; background: var(--surface); animation: login-enter .45s .07s ease both; }
.login-form-wrap { width: min(100%, 450px); margin: auto; }
.mobile-login-logo { display: none; }
.login-form-wrap > .eyebrow { color: var(--forest-light); }
.login-form-wrap h2 { margin-top: 11px; font-size: 35px; letter-spacing: -1px; }
.login-subtitle { margin-top: 11px; color: var(--text-soft); font-size: 14px; line-height: 1.7; }
.back-button { display: flex; align-items: center; gap: 4px; margin-bottom: 28px; padding: 0; border: 0; color: var(--muted); background: transparent; font-size: 12px; cursor: pointer; }
.auth-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 30px; padding: 4px; border-radius: 10px; background: var(--canvas); }
.auth-tabs button { min-height: 42px; border: 0; border-radius: 7px; color: var(--muted); background: transparent; font-size: 13px; cursor: pointer; }
.auth-tabs button.is-active { color: var(--forest); background: var(--surface); box-shadow: 0 2px 8px rgba(75,57,40,.08); font-weight: 650; }
.login-form { display: grid; gap: 21px; margin-top: 27px; }
.login-form > label > span { display: block; margin-bottom: 8px; color: var(--text-soft); font-size: 13px; font-weight: 550; }
.input-shell { display: flex; align-items: center; gap: 10px; padding: 0 13px; border: 1px solid var(--line); border-radius: 9px; color: var(--muted); background: var(--surface); }
.input-shell:focus-within { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44,107,86,.09); }
.input-shell input { height: 50px; min-width: 0; flex: 1; border: 0; outline: 0; color: var(--ink); background: transparent; font-size: 14px; }
.input-shell button { display: inline-flex; padding: 5px; border: 0; color: var(--muted); background: transparent; cursor: pointer; }
.login-options { display: flex; align-items: center; justify-content: space-between; margin-top: -5px; }
.login-options label { display: flex; align-items: center; gap: 6px; color: var(--text-soft); font-size: 12px; }
.login-options input, .consent input { accent-color: var(--forest); }
.login-options button, .auth-switch button { padding: 0; border: 0; color: var(--forest); background: transparent; font-size: 12px; font-weight: 650; cursor: pointer; }
.consent { display: flex; align-items: flex-start; gap: 8px; }
.consent input { margin-top: 3px; }
.consent span { color: var(--text-soft); font-size: 12px; line-height: 1.75; }
.consent a { color: var(--forest); }
.login-submit { min-height: 50px; margin-top: 2px; font-size: 14px; }
.demo-note { margin-top: 22px; padding: 15px 17px; border: 1px dashed #cdd8cf; border-radius: 10px; background: var(--mint-soft); }
.demo-note span { color: var(--forest); font-size: 12px; font-weight: 700; }
.demo-note p { margin-top: 5px; color: var(--text-soft); font-size: 11px; line-height: 1.75; }
.reset-success { display: flex; align-items: center; gap: 6px; padding: 13px; border-radius: 9px; color: var(--success); background: var(--mint-soft); font-size: 12px; line-height: 1.7; }
.auth-error { padding: 12px 13px; border-radius: 9px; color: var(--danger); background: #fff0eb; font-size: 12px; line-height: 1.7; }
.demo-login { margin-top: 10px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: 11px; font-weight: 700; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; }
.auth-switch { margin-top: 25px; color: var(--muted); font-size: 13px; text-align: center; }
.auth-switch button { font-size: 13px; }
.login-form-panel > footer { display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 42px; color: var(--muted); font-size: 11px; }
.login-form-panel > footer a, .login-form-panel > footer button { padding: 0; border: 0; color: var(--muted); background: transparent; font-size: 11px; cursor: pointer; }
@keyframes login-enter { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@media (max-width: 1050px) { .login-page { grid-template-columns: minmax(400px, .9fr) 1.1fr; } .login-brand-panel { padding-left: 38px; padding-right: 38px; } .login-brand-copy h1 { font-size: 45px; } }
@media (max-width: 800px) { .login-page { display: block; background: var(--canvas); } .login-brand-panel { display: none; } .login-form-panel { min-height: 100vh; padding: 28px 23px; background: radial-gradient(circle at 100% 0%, rgba(221,205,240,.4), transparent 38%), var(--canvas); } .mobile-login-logo { display: block; margin-bottom: 35px; } .mobile-login-logo h1 { margin-top: 25px; font-size: 32px; line-height: 1.4; } .mobile-login-logo h1 em { color: var(--accent); font-family: var(--font-editorial); font-size: .68em; font-style: italic; } .login-form-wrap { padding: 31px 27px; border: 1px solid var(--line); border-radius: 17px; background: var(--surface); box-shadow: var(--shadow); } .login-form-wrap h2 { font-size: 29px; } }
@media (max-width: 460px) { .mobile-login-logo h1 { font-size: 28px; } .login-form-wrap { padding: 27px 21px; } .login-form-panel > footer { flex-wrap: wrap; } }
@media (prefers-reduced-motion: reduce) { .login-brand-panel__top, .login-brand-copy, .sample-feedback, .login-form-panel { animation: none; } }
</style>
