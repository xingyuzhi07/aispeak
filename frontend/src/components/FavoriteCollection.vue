<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, BookOpen, FileText, MessageSquareText, Star, Trash2 } from '@lucide/vue'
import { questions } from '../data/mock'
import { usePracticeStore } from '../stores/practice'
import { useFavoritesStore } from '../stores/favorites'
import { useAuthStore } from '../stores/auth'
import { isDeviceReady } from '../lib/deviceReadiness'
type FavoriteFilter = 'all' | 'question' | 'report' | 'expression'

const router = useRouter()
const practice = usePracticeStore()
const favorites = useFavoritesStore()
const auth = useAuthStore()
const activeType = ref<'all' | FavoriteFilter>('all')
const tabs = [
  { value: 'all' as const, label: '全部' },
  { value: 'question' as const, label: '题目' },
  { value: 'report' as const, label: '报告' },
  { value: 'expression' as const, label: '表达' },
]
const items = computed(() => favorites.favoritesByType(activeType.value === 'all' ? undefined : activeType.value))
const emptyCopy = computed(() => ({
  all: { title: '还没有收藏内容', text: '收藏题目、报告或喜欢的表达后，会统一出现在这里。', action: '去选题', route: '/questions' },
  question: { title: '还没有收藏题目', text: '在题目卡片右上角点击星标，即可加入本机收藏。', action: '浏览题目', route: '/questions' },
  report: { title: '还没有收藏报告', text: '在练习报告顶部点击“收藏报告”，方便之后复盘。', action: '查看练习复盘', route: '/history' },
  expression: { title: '还没有收藏表达', text: '在报告亮点原话或改写示例旁点击星标，积累自己的表达库。', action: '查看示例报告', route: '/report/demo-report' },
}[activeType.value]))
const typeNames: Record<string, string> = { question: '题目', report: '报告', expression: '表达' }
function typeIcon(type: string) {
  if (type === 'question') return BookOpen
  if (type === 'report') return FileText
  return MessageSquareText
}
function count(type: 'all' | FavoriteFilter) {
  return favorites.favoritesByType(type === 'all' ? undefined : type).length
}
function setActiveType(type: FavoriteFilter) {
  activeType.value = type
}
async function openQuestionFromFavorite(question: (typeof questions)[number]) {
  practice.selectQuestion(question)
  const ready = await isDeviceReady(auth.user?.email)
  practice.deviceReady = ready
  await router.push(ready ? '/practice/new' : '/device-check')
}
function openItem(id: string) {
  const item = favorites.favorites.find((favorite) => favorite.id === id)
  if (!item) return
  if (item.type === 'question') {
    const question = questions.find((question) => question.id === item.targetId)
    if (question) {
      void openQuestionFromFavorite(question)
      return
    }
  }
  router.push(item.route)
}
function formatDate(timestamp: number) {
  return new Date(timestamp).toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
}
</script>

<template>
  <section class="favorites-section" aria-labelledby="favorites-title">
    <div class="favorites-heading"><div><p class="eyebrow">MY COLLECTION</p><h2 id="favorites-title">我的收藏</h2><p>本机演示收藏，按当前登录邮箱隔离保存，刷新后保留；不云同步。</p></div><span>{{ favorites.favorites.length }} 项</span></div>
    <p v-if="favorites.storageWarning" class="favorites-warning" role="status">{{ favorites.storageWarning }}</p>
    <div class="favorite-tabs" role="tablist" aria-label="收藏类型"><button v-for="tab in tabs" :key="tab.value" type="button" role="tab" :aria-selected="activeType === tab.value" :class="{ 'is-active': activeType === tab.value }" @click="setActiveType(tab.value)">{{ tab.label }} <span>{{ count(tab.value) }}</span></button></div>
    <div v-if="items.length" class="favorite-list">
      <article v-for="item in items" :key="item.id" class="favorite-row">
        <span class="favorite-type-icon"><component :is="typeIcon(item.type)" :size="19" /></span>
        <div class="favorite-content"><span class="favorite-type-badge">{{ typeNames[item.type] || item.type }}</span><h3>{{ item.title }}</h3><p>{{ item.subtitle }}</p><small>收藏于 {{ formatDate(item.createdAt) }} · 本机演示</small></div>
        <div class="favorite-actions"><button type="button" class="button button--secondary button--small" @click="openItem(item.id)">{{ item.type === 'question' ? '开始练习' : '查看' }} <ArrowRight :size="14" /></button><button type="button" class="icon-button" :aria-label="`取消收藏：${item.title}`" @click="favorites.removeFavorite(item.id)"><Trash2 :size="15" /></button></div>
      </article>
    </div>
    <div v-else class="favorite-empty"><span><Star :size="23" /></span><h3>{{ emptyCopy.title }}</h3><p>{{ emptyCopy.text }}</p><RouterLink :to="emptyCopy.route" class="button button--secondary button--small">{{ emptyCopy.action }} <ArrowRight :size="14" /></RouterLink></div>
  </section>
</template>

<style scoped>
.favorites-section { padding: 27px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); }
.favorites-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; }
.favorites-heading h2 { margin-top: 6px; font-size: 20px; }
.favorites-heading p:not(.eyebrow) { margin-top: 6px; color: var(--muted); font-size: var(--text-xs); }
.favorites-heading > span { padding: 4px 8px; border-radius: var(--radius-pill); color: var(--text-soft); background: var(--canvas); font-size: var(--text-2xs); }
.favorites-warning { margin-top: 12px; padding: 9px 11px; border-radius: var(--radius-md); color: var(--warning); background: var(--warning-soft-2); font-size: var(--text-2xs); line-height: 1.7; }
.favorite-tabs { display: flex; gap: 7px; margin-top: 22px; padding-bottom: 17px; border-bottom: 1px solid var(--line); }
.favorite-tabs button { min-height: 44px; display: inline-flex; align-items: center; gap: 5px; padding: 8px 14px; border: 1px solid transparent; border-radius: var(--radius-md); color: var(--text-soft); background: transparent; font-size: var(--text-xs); cursor: pointer; }
.favorite-tabs button span { color: var(--muted); font-size: var(--text-2xs); }
.favorite-tabs button.is-active { color: var(--forest); border-color: var(--mint-line-strong); background: var(--mint); font-weight: 650; }
.favorite-list { display: grid; }
.favorite-row { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 14px; padding: 19px 0; border-bottom: 1px solid var(--line-soft); }
.favorite-row:last-child { border-bottom: 0; padding-bottom: 0; }
.favorite-type-icon { display: inline-flex; padding: 11px; border-radius: var(--radius-lg); color: var(--forest); background: var(--mint); }
.favorite-type-badge { display: inline-block; margin-bottom: 5px; padding: 3px 6px; border-radius: 4px; color: var(--accent-dark); background: var(--accent-soft); font-size: var(--text-2xs); }
.favorite-content h3 { font-size: var(--text-sm); line-height: 1.6; overflow-wrap: anywhere; }
.favorite-content p { margin-top: 5px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.6; }
.favorite-content small { display: block; margin-top: 6px; color: var(--muted); font-size: var(--text-2xs); }
.favorite-actions { display: flex; align-items: center; gap: 7px; }
.favorite-empty { padding: 38px 15px 20px; text-align: center; }
.favorite-empty > span { display: inline-flex; padding: 13px; border-radius: 50%; color: var(--star-ink); background: var(--star-bg); }
.favorite-empty h3 { margin-top: 14px; font-size: var(--text-md); }
.favorite-empty p { margin: 7px auto 17px; color: var(--muted); font-size: var(--text-xs); line-height: 1.7; }
@media (max-width: 620px) { .favorites-section { padding: 21px 16px; } .favorite-tabs { overflow-x: auto; } .favorite-tabs button { flex: 0 0 auto; } .favorite-row { grid-template-columns: auto 1fr; } .favorite-actions { grid-column: 2; } }
</style>
