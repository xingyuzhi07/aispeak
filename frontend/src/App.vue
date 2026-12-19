<script setup lang="ts">
import { computed, onErrorCaptured, onMounted, onUnmounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { CircleAlert, RefreshCw, WifiOff } from '@lucide/vue'
import AppShell from './components/AppShell.vue'

const route = useRoute()
const router = useRouter()
const bare = computed(() => Boolean(route.meta.bare))
const focused = computed(() => Boolean(route.meta.focused))
const fatal = ref(false)
const offline = ref(typeof navigator !== 'undefined' ? !navigator.onLine : false)

onErrorCaptured(() => {
  fatal.value = true
  return false
})
function onOffline() { offline.value = true }
function onOnline() { offline.value = false }
function reload() { window.location.reload() }
onMounted(() => {
  window.addEventListener('offline', onOffline)
  window.addEventListener('online', onOnline)
  router.onError(() => { fatal.value = true })
})
onUnmounted(() => {
  window.removeEventListener('offline', onOffline)
  window.removeEventListener('online', onOnline)
})
</script>

<template>
  <div v-if="offline" class="offline-banner" role="status"><WifiOff :size="15" /> 当前网络已断开：页面不会把失败显示成成功，请恢复网络后重试。</div>
  <div v-if="fatal" class="app-fallback" role="alert">
    <span class="app-fallback__icon"><CircleAlert :size="30" /></span>
    <h1>页面遇到了一点问题</h1>
    <p>当前页面暂时无法继续渲染；已保存在本机的数据不受影响。请重试加载当前页面，或返回首页。</p>
    <div class="app-fallback__actions">
      <button type="button" class="button button--primary" @click="reload"><RefreshCw :size="16" /> 重试当前页面</button>
      <RouterLink to="/" class="button button--secondary" @click="fatal = false">返回首页</RouterLink>
    </div>
  </div>
  <template v-else-if="route.matched.length">
    <Transition name="route" mode="out-in">
      <div v-if="bare || focused" :key="`bare-${route.path}`" class="route-view">
        <RouterView />
      </div>
      <AppShell v-else :key="`shell-${route.path}`">
        <RouterView />
      </AppShell>
    </Transition>
  </template>
</template>

<style scoped>
.route-view { min-height: 100vh; }
.offline-banner { position: fixed; inset: 0 0 auto; z-index: 200; display: flex; align-items: center; justify-content: center; gap: 7px; min-height: 40px; padding: 8px 16px; color: var(--warning-ink); background: var(--warning-soft); border-bottom: 1px solid var(--warning-line); font-size: var(--text-xs); text-align: center; }
.app-fallback { min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; padding: 32px 20px; text-align: center; background: var(--canvas); }
.app-fallback__icon { display: inline-flex; padding: 16px; border-radius: 50%; color: var(--danger); background: var(--danger-soft); }
.app-fallback h1 { font-size: 26px; }
.app-fallback p { max-width: 480px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.8; }
.app-fallback__actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 10px; }
.route-enter-active, .route-leave-active { transition: opacity .3s cubic-bezier(.22,.61,.36,1), transform .3s cubic-bezier(.22,.61,.36,1); }
.route-enter-from { opacity: 0; transform: translateY(10px) scale(.995); }
.route-leave-to { opacity: 0; transform: translateY(-5px) scale(.998); }
@media (prefers-reduced-motion: reduce) { .route-enter-active, .route-leave-active { transition: none; } }
</style>
