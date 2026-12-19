<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Bell, BookOpen, ChevronDown, Headphones, History, ImagePlus, LogOut, RefreshCw, Settings, Sparkles, UserRound, X } from '@lucide/vue'
import BrandLogo from './BrandLogo.vue'
import UserAvatar from './UserAvatar.vue'
import { useAuthStore } from '../stores/auth'
import { useProfileStore } from '../stores/profile'
import { getPracticeQuota, type PracticeQuota } from '../api/practice'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const profileStore = useProfileStore()
const showNotifications = ref(false)
const showUserMenu = ref(false)
const userMenuWrap = ref<HTMLElement | null>(null)
const userMenuButton = ref<HTMLButtonElement | null>(null)
const notificationWrap = ref<HTMLElement | null>(null)
const notificationButton = ref<HTMLButtonElement | null>(null)
const quota = ref<PracticeQuota | null>(null)
const quotaFailed = ref(false)
let quotaRequest = 0
const pageTitle = computed(() => String(route.meta.title ?? ''))
const sectionLabel = computed(() => {
  if (route.path.startsWith('/history')) return '练习复盘'
  if (route.path.startsWith('/profile')) return '个人中心'
  if (route.path.startsWith('/report')) return '练习报告'
  if (route.path.startsWith('/device-check')) return '设备检测'
  return '学习空间'
})
const quotaPercent = computed(() => {
  if (!quota.value || quota.value.analysis_limit <= 0) return 0
  return Math.max(0, Math.min(100, Math.round((quota.value.analysis_used / quota.value.analysis_limit) * 100)))
})
const realtimeMinutes = computed(() => quota.value ? Math.max(0, Math.floor(quota.value.realtime_remaining_ms / 60000)) : 0)
const profileGoal = computed(() => {
  const exam = profileStore.settings.exam === 'TOEFL 2026' ? 'TOEFL' : profileStore.settings.exam
  return `${exam} · 目标 ${profileStore.settings.target}`
})
const navItems = [
  { to: '/questions?exam=IELTS', label: 'IELTS', exam: 'IELTS', icon: BookOpen },
  { to: '/questions?exam=TOEFL', label: 'TOEFL', exam: 'TOEFL', icon: Headphones },
  { to: '/history', label: '练习复盘', icon: History },
]
function isActive(item: typeof navItems[number]) {
  if (item.to === '/history') return route.path === '/history'
  return route.path === '/questions' && route.query.exam === item.exam
}
function toggleNotifications() {
  showNotifications.value = !showNotifications.value
  showUserMenu.value = false
  if (showNotifications.value) {
    void nextTick(() => notificationWrap.value?.querySelector<HTMLElement>('button[aria-label="关闭通知"]')?.focus())
  }
}
function closeNotifications(restoreFocus = false) {
  showNotifications.value = false
  if (restoreFocus) void nextTick(() => notificationButton.value?.focus())
}
function toggleUserMenu() {
  showUserMenu.value = !showUserMenu.value
  showNotifications.value = false
}
function logout() {
  showUserMenu.value = false
  auth.logout()
  void router.push('/')
}
function onDocumentPointerdown(event: PointerEvent) {
  if (!(event.target instanceof Node)) return
  if (showUserMenu.value && !userMenuWrap.value?.contains(event.target)) showUserMenu.value = false
  if (showNotifications.value && !notificationWrap.value?.contains(event.target)) showNotifications.value = false
}
function onDocumentKeydown(event: KeyboardEvent) {
  if (event.key !== 'Escape') return
  if (showUserMenu.value) {
    showUserMenu.value = false
    userMenuButton.value?.focus()
    return
  }
  if (showNotifications.value) {
    showNotifications.value = false
    notificationButton.value?.focus()
  }
}
async function loadQuota() {
  const request = ++quotaRequest
  quotaFailed.value = false
  if (!auth.isRealSession) {
    quota.value = null
    return
  }
  try {
    const next = await getPracticeQuota()
    if (request !== quotaRequest) return
    quota.value = next
  } catch {
    if (request !== quotaRequest) return
    quota.value = null
    quotaFailed.value = true
  }
}
watch(() => auth.isRealSession, () => { void loadQuota() })
watch(() => route.fullPath, () => {
  showNotifications.value = false
  showUserMenu.value = false
  void loadQuota()
})
onMounted(() => {
  document.addEventListener('pointerdown', onDocumentPointerdown)
  document.addEventListener('keydown', onDocumentKeydown)
  void loadQuota()
})
onUnmounted(() => {
  document.removeEventListener('pointerdown', onDocumentPointerdown)
  document.removeEventListener('keydown', onDocumentKeydown)
})
</script>

<template>
  <div class="shell">
    <aside class="sidebar">
      <RouterLink to="/" class="sidebar__brand"><BrandLogo /></RouterLink>
      <nav class="sidebar__nav" aria-label="主导航">
        <p class="sidebar__label">学习空间</p>
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to" class="nav-link" :class="{ 'is-active': isActive(item) }">
          <component :is="item.icon" :size="19" stroke-width="1.8" />
          <span>{{ item.label }}</span>
        </RouterLink>
        <p class="sidebar__label sidebar__label--second">账户</p>
        <RouterLink to="/profile" class="nav-link" active-class="is-active">
          <Settings :size="19" stroke-width="1.8" />
          <span>个人中心</span>
        </RouterLink>
      </nav>
      <div class="sidebar__bottom">
        <div class="quota-mini">
          <div class="quota-mini__top">
            <span><Sparkles :size="15" /> {{ auth.isRealSession ? '本月真实额度' : '演示额度（不扣减）' }}</span>
            <strong v-if="auth.isRealSession">{{ quota ? `${quota.analysis_remaining} / ${quota.analysis_limit}` : '—' }}</strong>
            <strong v-else>本地演示</strong>
          </div>
          <div class="quota-mini__track"><i :style="{ width: auth.isRealSession && quota ? `${quotaPercent}%` : '0%' }" /></div>
          <p v-if="!auth.isRealSession">本地演示不连接真实额度接口，不扣减分析或实时时长。</p>
          <template v-else>
            <p v-if="quotaFailed">额度读取失败，以后端校验为准 <button type="button" class="quota-retry" @click="loadQuota"><RefreshCw :size="12" /> 重试</button></p>
            <p v-else-if="quota">还可完成 {{ quota.analysis_remaining }} 次完整分析 · 实时剩余 {{ realtimeMinutes }} 分钟</p>
            <p v-else>正在读取真实额度…</p>
          </template>
        </div>
        <RouterLink v-if="auth.isLoggedIn" to="/profile" class="profile-link">
          <UserAvatar :size="40" />
          <span><strong>{{ auth.user?.nickname || '林同学' }}</strong><small>{{ profileGoal }}</small></span>
          <ChevronDown :size="16" />
        </RouterLink>
      </div>
    </aside>

    <header class="mobile-header">
      <RouterLink to="/"><BrandLogo /></RouterLink>
      <RouterLink v-if="auth.isLoggedIn" to="/profile" class="mobile-profile-link" aria-label="查看个人资料"><UserAvatar :size="36" /></RouterLink>
    </header>

    <div class="shell__body">
      <header class="topbar">
        <div><p class="topbar__crumb">AISpeak爱说 / {{ sectionLabel }}</p><strong>{{ pageTitle }}</strong></div>
        <div class="topbar__actions">
          <span class="demo-badge"><i /> {{ auth.isRealSession ? 'Supabase 已连接' : '本地演示' }}</span>
          <div v-if="!auth.isRealSession" ref="notificationWrap" class="notification-wrap">
            <button ref="notificationButton" type="button" class="icon-button" aria-label="查看演示通知" aria-haspopup="dialog" aria-controls="demo-notification" :aria-expanded="showNotifications" @click="toggleNotifications"><Bell :size="19" /></button>
            <div v-if="showNotifications" id="demo-notification" class="notification-popover" role="region" aria-label="演示通知">
              <button type="button" class="icon-button notification-popover__close" aria-label="关闭通知" @click="closeNotifications(true)"><X :size="16" /></button>
              <span class="notification-icon"><History :size="19" /></span>
              <span class="notification-tag">演示通知 · 非真实数据</span>
              <strong>示例复练报告已生成</strong>
              <p>这是本地演示中的示例提醒；真实账号的通知与报告以服务端为准。</p>
              <RouterLink to="/report/demo-report" @click="closeNotifications()">查看演示报告 →</RouterLink>
            </div>
          </div>
          <div v-if="auth.isLoggedIn" ref="userMenuWrap" class="user-menu-wrap">
            <button ref="userMenuButton" type="button" class="avatar-menu-trigger" aria-label="打开用户菜单" aria-haspopup="menu" :aria-expanded="showUserMenu" @click="toggleUserMenu"><UserAvatar :size="36" /></button>
            <div v-if="showUserMenu" class="user-menu" role="menu" aria-label="用户菜单">
              <div class="user-menu__identity"><strong>{{ auth.user?.nickname }}</strong><span>{{ auth.isRealSession ? 'Supabase 云端账号' : '本机演示账号' }}</span></div>
              <RouterLink to="/profile" role="menuitem" @click="showUserMenu = false"><UserRound :size="16" /> 查看资料</RouterLink>
              <RouterLink to="/profile?avatar=1" role="menuitem" @click="showUserMenu = false"><ImagePlus :size="16" /> 更换头像</RouterLink>
              <button type="button" role="menuitem" @click="logout"><LogOut :size="16" /> 退出登录</button>
            </div>
          </div>
        </div>
      </header>
      <main class="main-content"><slot /></main>
    </div>

    <nav class="mobile-nav" aria-label="移动端主导航">
      <RouterLink v-for="item in navItems" :key="item.to" :to="item.to" :class="{ 'is-active': isActive(item) }"><component :is="item.icon" :size="20" /><span>{{ item.label }}</span></RouterLink>
      <RouterLink to="/profile" active-class="is-active"><Settings :size="20" /><span>个人中心</span></RouterLink>
    </nav>
  </div>
</template>

<style scoped>
.shell { min-height: 100vh; }
.sidebar { position: fixed; inset: 0 auto 0 0; z-index: 30; width: 236px; display: flex; flex-direction: column; padding: 28px 18px 20px; background: var(--surface-sidebar); border-right: 1px solid var(--line); overflow-y: auto; }
.sidebar__brand { display: inline-flex; align-self: flex-start; margin: 0 12px 42px; }
.sidebar__nav { display: flex; flex-direction: column; gap: 5px; }
.sidebar__label { margin: 0 13px 9px; color: var(--muted); font-size: var(--text-2xs); font-weight: 650; letter-spacing: 1.2px; }
.sidebar__label--second { margin-top: 26px; }
.nav-link { position: relative; display: flex; align-items: center; gap: 12px; min-height: 44px; padding: 0 13px; color: var(--text-soft); border-radius: var(--radius-lg); font-size: var(--text-md); font-weight: 520; transition: background var(--transition-fast), color var(--transition-fast); }
.nav-link:hover { color: var(--forest); background: var(--mint-soft); }
.nav-link.is-active { color: var(--forest); background: var(--mint); font-weight: 650; }
.nav-link.is-active::before { content: ''; position: absolute; left: -18px; width: 3px; height: 21px; border-radius: 0 3px 3px 0; background: var(--forest); }
.sidebar__bottom { margin-top: auto; }
.quota-mini { margin: 0 4px 20px; padding: 15px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--surface); }
.quota-mini__top { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: var(--text-2xs); }
.quota-mini__top span { display: inline-flex; align-items: center; gap: 5px; color: var(--text-soft); }
.quota-mini__top strong { font-size: var(--text-xs); font-variant-numeric: tabular-nums; white-space: nowrap; }
.quota-mini__track { height: 5px; margin: 12px 0 8px; border-radius: var(--radius-pill); background: var(--mint); overflow: hidden; }
.quota-mini__track i { display: block; width: 0; height: 100%; border-radius: inherit; background: var(--forest-light); transition: width .25s ease; }
.quota-mini p { color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.quota-retry { display: inline-flex; align-items: center; gap: 3px; min-height: 30px; margin-left: 2px; padding: 0 4px; border: 0; color: var(--forest); background: transparent; font-size: var(--text-2xs); font-weight: 650; cursor: pointer; text-decoration: underline; text-underline-offset: 2px; }
.profile-link { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px; padding: 10px 8px; border-radius: var(--radius-lg); }
.profile-link:hover { background: var(--mint-soft); }
.profile-link strong, .profile-link small { display: block; }
.profile-link strong { font-size: var(--text-sm); }
.profile-link small { margin-top: 3px; color: var(--muted); font-size: var(--text-2xs); }
.mobile-profile-link, .avatar-menu-trigger { display: inline-flex; align-items: center; justify-content: center; min-width: 44px; min-height: 44px; padding: 4px; border: 0; border-radius: 50%; background: transparent; cursor: pointer; }
.shell__body { min-height: 100vh; margin-left: 236px; }
.topbar { height: 79px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(24px, 4vw, 56px); border-bottom: 1px solid var(--line); background: rgba(251, 248, 243, .9); backdrop-filter: blur(12px); }
.topbar__crumb { margin-bottom: 3px; color: var(--muted); font-size: var(--text-2xs); }
.topbar strong { font-size: var(--text-md); font-weight: 650; }
.topbar__actions { display: flex; align-items: center; gap: 12px; }
.demo-badge { display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px; border: 1px solid var(--line); border-radius: var(--radius-pill); color: var(--text-soft); background: var(--surface); font-size: var(--text-2xs); white-space: nowrap; }
.demo-badge i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); }
.notification-wrap, .user-menu-wrap { position: relative; }
.notification-popover { position: absolute; top: 50px; right: 0; z-index: 50; width: min(320px, calc(100vw - 32px)); padding: 22px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); box-shadow: var(--shadow); }
.notification-popover__close { position: absolute; top: 6px; right: 6px; }
.notification-icon { display: inline-flex; padding: 10px; margin-bottom: 10px; border-radius: var(--radius-lg); color: var(--forest); background: var(--mint); }
.notification-tag { display: inline-block; margin: 0 0 8px 8px; padding: 3px 6px; border-radius: var(--radius-xs); color: var(--warning); background: var(--warning-soft); font-size: var(--text-2xs); font-weight: 650; vertical-align: top; }
.notification-popover strong { display: block; font-size: var(--text-md); }
.notification-popover p { margin: 7px 0 13px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.7; }
.notification-popover a { display: inline-flex; align-items: center; min-height: 36px; color: var(--forest); font-size: var(--text-xs); font-weight: 650; }
.user-menu { position: absolute; top: 50px; right: 0; z-index: 55; width: 215px; overflow: hidden; padding: 7px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); box-shadow: var(--shadow); }
.user-menu__identity { padding: 10px 11px 12px; border-bottom: 1px solid var(--line-soft); margin-bottom: 5px; }
.user-menu__identity strong, .user-menu__identity span { display: block; }
.user-menu__identity strong { font-size: var(--text-sm); }
.user-menu__identity span { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); }
.user-menu > a, .user-menu > button { width: 100%; min-height: 44px; display: flex; align-items: center; gap: 9px; padding: 11px; border: 0; border-radius: var(--radius-md); color: var(--text-soft); background: transparent; font-size: var(--text-xs); text-align: left; cursor: pointer; }
.user-menu > a:hover, .user-menu > button:hover { color: var(--forest); background: var(--mint-soft); }
.user-menu > button { color: var(--danger); }
.main-content { width: 100%; max-width: 1510px; margin: 0 auto; padding: 40px clamp(24px, 4vw, 56px) 64px; box-sizing: border-box; }
.mobile-header, .mobile-nav { display: none; }
@media (max-width: 900px) {
  .sidebar, .topbar { display: none; }
  .shell__body { margin-left: 0; }
  .mobile-header { position: sticky; top: 0; z-index: 30; display: flex; align-items: center; justify-content: space-between; height: 66px; padding: 0 20px; border-bottom: 1px solid var(--line); background: rgba(251, 248, 243, .95); backdrop-filter: blur(12px); }
  .main-content { padding: 28px 20px 100px; }
  .mobile-nav { position: fixed; inset: auto 0 0; z-index: 40; display: grid; grid-template-columns: repeat(4, 1fr); padding: 8px max(10px, env(safe-area-inset-right)) max(8px, env(safe-area-inset-bottom)) max(10px, env(safe-area-inset-left)); border-top: 1px solid var(--line); background: rgba(255, 253, 249, .97); backdrop-filter: blur(12px); }
  .mobile-nav a { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; min-height: 48px; padding: 6px; color: var(--muted); font-size: var(--text-2xs); }
  .mobile-nav a.is-active { color: var(--forest); font-weight: 650; }
}
</style>
