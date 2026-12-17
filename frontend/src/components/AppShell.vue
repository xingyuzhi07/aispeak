<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Bell, BookOpen, ChevronDown, Headphones, History, ImagePlus, LogOut, Settings, Sparkles, UserRound, X } from '@lucide/vue'
import BrandLogo from './BrandLogo.vue'
import UserAvatar from './UserAvatar.vue'
import { useAuthStore } from '../stores/auth'
import { getPracticeQuota, type PracticeQuota } from '../api/practice'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const showNotifications = ref(false)
const showUserMenu = ref(false)
const userMenuWrap = ref<HTMLElement | null>(null)
const userMenuButton = ref<HTMLButtonElement | null>(null)
const quota = ref<PracticeQuota | null>(null)
const quotaFailed = ref(false)
const pageTitle = computed(() => String(route.meta.title ?? ''))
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
  if (showUserMenu.value && event.target instanceof Node && !userMenuWrap.value?.contains(event.target)) {
    showUserMenu.value = false
  }
}
function onDocumentKeydown(event: KeyboardEvent) {
  if (event.key !== 'Escape' || !showUserMenu.value) return
  showUserMenu.value = false
  userMenuButton.value?.focus()
}
async function loadQuota() {
  quotaFailed.value = false
  if (!auth.isRealSession) {
    quota.value = null
    return
  }
  try {
    quota.value = await getPracticeQuota()
  } catch {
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
          <div class="quota-mini__top"><span><Sparkles :size="15" /> {{ auth.isRealSession ? '本月真实额度' : '本月演示额度' }}</span><strong>{{ auth.isRealSession ? (quota ? `${quota.analysis_remaining} / ${quota.analysis_limit}` : '—') : '2 / 3' }}</strong></div>
          <div class="quota-mini__track"><i :style="{ width: auth.isRealSession && quota ? `${Math.min(100, quota.analysis_used / quota.analysis_limit * 100)}%` : '67%' }" /></div>
          <p>{{ auth.isRealSession ? (quotaFailed ? '额度读取失败，以后端校验为准' : quota ? `还可完成 ${quota.analysis_remaining} 次完整分析` : '正在读取真实额度') : '还可完成 2 次完整分析' }}</p>
        </div>
        <RouterLink v-if="auth.isLoggedIn" to="/profile" class="profile-link">
          <UserAvatar :size="40" />
          <span><strong>{{ auth.user?.nickname || '林同学' }}</strong><small>IELTS · 目标 7.0</small></span>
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
        <div><p class="topbar__crumb">AISpeak爱说 / 学习空间</p><strong>{{ pageTitle }}</strong></div>
        <div class="topbar__actions">
          <span class="demo-badge"><i /> {{ auth.isRealSession ? 'Supabase 已连接' : '本地演示' }}</span>
          <div v-if="!auth.isRealSession" class="notification-wrap">
            <button class="icon-button" aria-label="查看通知" :aria-expanded="showNotifications" @click="toggleNotifications"><Bell :size="19" /></button>
            <div v-if="showNotifications" class="notification-popover">
              <button class="icon-button notification-popover__close" aria-label="关闭通知" @click="showNotifications = false"><X :size="16" /></button>
              <span class="notification-icon"><History :size="19" /></span>
              <strong>上次复练报告已生成</strong>
              <p>你在“流利度与连贯性”上完成了一次新尝试，去看看具体变化吧。</p>
              <RouterLink to="/report/demo-report" @click="showNotifications = false">查看报告 →</RouterLink>
            </div>
          </div>
          <div v-if="auth.isLoggedIn" ref="userMenuWrap" class="user-menu-wrap">
            <button ref="userMenuButton" class="avatar-menu-trigger" aria-label="打开用户菜单" aria-haspopup="menu" :aria-expanded="showUserMenu" @click="toggleUserMenu"><UserAvatar :size="36" /></button>
            <div v-if="showUserMenu" class="user-menu" role="menu" aria-label="用户菜单">
              <div class="user-menu__identity"><strong>{{ auth.user?.nickname }}</strong><span>{{ auth.isRealSession ? 'Supabase 云端账号' : '本机演示账号' }}</span></div>
              <RouterLink to="/profile" role="menuitem" @click="showUserMenu = false"><UserRound :size="16" /> 查看资料</RouterLink>
              <RouterLink to="/profile?avatar=1" role="menuitem" @click="showUserMenu = false"><ImagePlus :size="16" /> 更换头像</RouterLink>
              <button role="menuitem" @click="logout"><LogOut :size="16" /> 退出登录</button>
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
.sidebar { position: fixed; inset: 0 auto 0 0; z-index: 30; width: 236px; display: flex; flex-direction: column; padding: 28px 18px 20px; background: #fffaf5; border-right: 1px solid var(--line); }
.sidebar__brand { display: inline-flex; align-self: flex-start; margin: 0 12px 42px; }
.sidebar__nav { display: flex; flex-direction: column; gap: 5px; }
.sidebar__label { margin: 0 13px 9px; color: var(--muted); font-size: 11px; font-weight: 650; letter-spacing: 1.2px; }
.sidebar__label--second { margin-top: 26px; }
.nav-link { position: relative; display: flex; align-items: center; gap: 12px; min-height: 44px; padding: 0 13px; color: var(--text-soft); border-radius: 10px; font-size: 14px; font-weight: 520; transition: background .18s, color .18s; }
.nav-link:hover { color: var(--forest); background: var(--mint-soft); }
.nav-link.is-active { color: var(--forest); background: var(--mint); font-weight: 650; }
.nav-link.is-active::before { content: ''; position: absolute; left: -18px; width: 3px; height: 21px; border-radius: 0 3px 3px 0; background: var(--forest); }
.sidebar__bottom { margin-top: auto; }
.quota-mini { margin: 0 4px 20px; padding: 15px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); }
.quota-mini__top { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 11px; }
.quota-mini__top span { display: inline-flex; align-items: center; gap: 5px; color: var(--text-soft); }
.quota-mini__top strong { font-size: 12px; font-variant-numeric: tabular-nums; }
.quota-mini__track { height: 5px; margin: 12px 0 8px; border-radius: 9px; background: var(--mint); overflow: hidden; }
.quota-mini__track i { display: block; width: 67%; height: 100%; border-radius: inherit; background: var(--forest-light); }
.quota-mini p { color: var(--muted); font-size: 10px; }
.profile-link { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px; padding: 10px 8px; border-radius: 10px; }
.profile-link:hover { background: var(--mint-soft); }
.profile-link strong, .profile-link small { display: block; }
.profile-link strong { font-size: 13px; }
.profile-link small { margin-top: 3px; color: var(--muted); font-size: 10px; }
.mobile-profile-link, .avatar-menu-trigger { display: inline-flex; padding: 0; border: 0; border-radius: 50%; background: transparent; cursor: pointer; }
.shell__body { min-height: 100vh; margin-left: 236px; }
.topbar { height: 79px; display: flex; align-items: center; justify-content: space-between; padding: 0 clamp(24px, 4vw, 56px); border-bottom: 1px solid var(--line); background: rgba(251,248,243,.9); backdrop-filter: blur(12px); }
.topbar__crumb { margin-bottom: 3px; color: var(--muted); font-size: 10px; }
.topbar strong { font-size: 14px; font-weight: 650; }
.topbar__actions { display: flex; align-items: center; gap: 12px; }
.demo-badge { display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 99px; color: var(--text-soft); background: var(--surface); font-size: 11px; }
.demo-badge i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); }
.notification-wrap, .user-menu-wrap { position: relative; }
.notification-popover { position: absolute; top: 44px; right: 0; z-index: 50; width: 310px; padding: 22px; border: 1px solid var(--line); border-radius: 16px; background: var(--surface); box-shadow: var(--shadow); }
.notification-popover__close { position: absolute; top: 8px; right: 8px; width: 30px; height: 30px; }
.notification-icon { display: inline-flex; padding: 10px; margin-bottom: 12px; border-radius: 10px; color: var(--forest); background: var(--mint); }
.notification-popover strong { display: block; font-size: 14px; }
.notification-popover p { margin: 7px 0 13px; color: var(--text-soft); font-size: 12px; line-height: 1.7; }
.notification-popover a { color: var(--forest); font-size: 12px; font-weight: 650; }
.user-menu { position: absolute; top: 48px; right: 0; z-index: 55; width: 205px; overflow: hidden; padding: 7px; border: 1px solid var(--line); border-radius: 14px; background: var(--surface); box-shadow: var(--shadow); }
.user-menu__identity { padding: 10px 11px 12px; border-bottom: 1px solid var(--line-soft); margin-bottom: 5px; }
.user-menu__identity strong, .user-menu__identity span { display: block; }
.user-menu__identity strong { font-size: 13px; }
.user-menu__identity span { margin-top: 4px; color: var(--muted); font-size: 10px; }
.user-menu > a, .user-menu > button { width: 100%; display: flex; align-items: center; gap: 9px; padding: 11px; border: 0; border-radius: 8px; color: var(--text-soft); background: transparent; font-size: 12px; text-align: left; cursor: pointer; }
.user-menu > a:hover, .user-menu > button:hover { color: var(--forest); background: var(--mint-soft); }
.user-menu > button { color: var(--danger); }
.main-content { width: 100%; max-width: 1510px; margin: 0 auto; padding: 40px clamp(24px, 4vw, 56px) 64px; box-sizing: border-box; }
.mobile-header, .mobile-nav { display: none; }
@media (max-width: 900px) {
  .sidebar, .topbar { display: none; }
  .shell__body { margin-left: 0; }
  .mobile-header { position: sticky; top: 0; z-index: 30; display: flex; align-items: center; justify-content: space-between; height: 66px; padding: 0 20px; border-bottom: 1px solid var(--line); background: rgba(251,248,243,.95); backdrop-filter: blur(12px); }
  .main-content { padding: 28px 20px 100px; }
  .mobile-nav { position: fixed; inset: auto 0 0; z-index: 40; display: grid; grid-template-columns: repeat(4, 1fr); padding: 8px max(10px, env(safe-area-inset-right)) max(8px, env(safe-area-inset-bottom)) max(10px, env(safe-area-inset-left)); border-top: 1px solid var(--line); background: rgba(255,253,249,.97); backdrop-filter: blur(12px); }
  .mobile-nav a { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 6px; color: var(--muted); font-size: 10px; }
  .mobile-nav a.is-active { color: var(--forest); font-weight: 650; }
}
</style>
