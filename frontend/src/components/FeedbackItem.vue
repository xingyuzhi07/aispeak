<script setup lang="ts">
import { ref, watch } from 'vue'
import { BookMarked, ChevronDown, Lightbulb, Quote, RotateCcw, Star, WandSparkles } from '@lucide/vue'
import type { Improvement } from '../types'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'

const props = withDefaults(defineProps<{
  item: Improvement
  index: number
  reportId: string
  reportTitle: string
  exam?: 'IELTS' | 'TOEFL'
  initiallyExpanded?: boolean
}>(), { exam: 'IELTS', initiallyExpanded: undefined })
const auth = useAuthStore()
const favorites = useFavoritesStore()
const expanded = ref(props.initiallyExpanded ?? props.index === 0)
watch(() => props.initiallyExpanded, (value) => {
  if (value) expanded.value = true
})
function targetKey() {
  return `${props.reportId}:rewrite:${props.item.priority}`
}
function toggleExpression() {
  const targetId = targetKey()
  favorites.toggleFavorite({
    id: `expression:${targetId}`,
    type: 'expression',
    targetId,
    title: props.item.rewrite,
    subtitle: `${props.reportTitle} · ${props.item.dimension}改写`,
    exam: props.exam,
    route: `/report/${props.reportId}?focus=expression-${props.item.priority}`,
    createdAt: Date.now(),
  })
}
</script>

<template>
  <article :id="`feedback-${item.priority}`" class="feedback-item">
    <button type="button" class="feedback-item__header" :aria-expanded="expanded" :aria-controls="`feedback-body-${item.priority}-${index}`" @click="expanded = !expanded">
      <span class="priority">0{{ index + 1 }}</span>
      <span class="feedback-item__heading"><small>优先改进 · {{ item.dimension }}</small><strong>{{ item.issue }}</strong></span>
      <ChevronDown :size="19" :class="{ 'is-rotated': expanded }" />
    </button>
    <div v-if="expanded" :id="`feedback-body-${item.priority}-${index}`" class="feedback-item__body">
      <div class="evidence"><Quote :size="17" /><div><span>你的原话（已在转写中高亮）</span><blockquote>{{ item.evidence }}</blockquote></div></div>
      <div class="coaching-grid">
        <section><span class="coaching-label"><Lightbulb :size="15" /> 怎么改</span><p>{{ item.suggestion }}</p></section>
        <section class="rewrite">
          <div class="rewrite-heading">
            <span class="coaching-label"><WandSparkles :size="15" /> 保持原意的改写示例</span>
            <button v-if="auth.isLoggedIn" type="button" class="rewrite-favorite" :aria-pressed="favorites.isFavorite('expression', targetKey())" :aria-label="favorites.isFavorite('expression', targetKey()) ? '取消收藏改写表达' : '收藏改写表达'" @click="toggleExpression"><Star :size="16" :fill="favorites.isFavorite('expression', targetKey()) ? 'currentColor' : 'none'" /></button>
          </div>
          <p>{{ item.rewrite }}</p>
        </section>
      </div>
      <div class="next-drill"><RotateCcw :size="17" /><div><strong>下一次这样练</strong><p>{{ item.nextDrill }}</p></div></div>
      <p class="citation"><BookMarked :size="13" /> 教学依据：{{ item.citation }}</p>
    </div>
  </article>
</template>

<style scoped>
.feedback-item { border-bottom: 1px solid var(--line); }
.feedback-item:last-child { border-bottom: 0; }
.feedback-item__header { width: 100%; min-height: 48px; display: grid; grid-template-columns: auto 1fr auto; align-items: start; gap: 15px; padding: 23px 0; border: 0; text-align: left; background: transparent; cursor: pointer; }
.priority { display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px; border: 1px solid var(--line); border-radius: 50%; color: var(--accent-dark); font-size: var(--text-2xs); font-weight: 750; }
.feedback-item__heading small, .feedback-item__heading strong { display: block; }
.feedback-item__heading small { margin-bottom: 6px; color: var(--forest-light); font-size: var(--text-2xs); font-weight: 700; letter-spacing: .4px; }
.feedback-item__heading strong { max-width: 610px; font-size: var(--text-md); font-weight: 600; line-height: 1.65; }
.feedback-item__header > svg { margin-top: 7px; color: var(--muted); transition: transform .2s; flex: 0 0 auto; }
.feedback-item__header > svg.is-rotated { transform: rotate(180deg); }
.feedback-item__body { padding: 0 0 24px 47px; animation: reveal .22s ease; }
.evidence { display: flex; gap: 11px; padding: 16px 18px; border-left: 3px solid var(--line-strong); border-radius: 0 var(--radius-lg) var(--radius-lg) 0; background: var(--canvas); color: var(--text-soft); }
.evidence > svg { flex: 0 0 auto; margin-top: 2px; color: var(--muted); }
.evidence span { display: block; margin-bottom: 5px; color: var(--muted); font-size: var(--text-2xs); }
.evidence blockquote { margin: 0; font-family: var(--font-editorial); font-size: var(--text-md); line-height: 1.7; overflow-wrap: anywhere; }
.coaching-grid { display: grid; gap: 18px; margin-top: 20px; }
.coaching-label { display: flex; align-items: center; gap: 6px; margin-bottom: 7px; color: var(--ink); font-size: var(--text-xs); font-weight: 700; }
.coaching-grid p { color: var(--text-soft); font-size: var(--text-sm); line-height: 1.85; overflow-wrap: anywhere; }
.rewrite { padding: 16px; border-radius: var(--radius-lg); background: var(--mint-soft); }
.rewrite-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.rewrite-favorite { display: inline-flex; align-items: center; justify-content: center; width: 40px; height: 40px; flex: 0 0 auto; margin: -8px -8px 0 0; padding: 0; border: 0; border-radius: 50%; color: var(--star-ink); background: transparent; cursor: pointer; }
.rewrite-favorite:hover { background: var(--star-soft); }
.rewrite p { color: var(--forest); font-family: var(--font-editorial); font-size: var(--text-md); }
.next-drill { display: flex; gap: 11px; margin-top: 18px; padding: 15px 16px; border: 1px dashed var(--mint-line-strong); border-radius: var(--radius-lg); }
.next-drill > svg { flex: 0 0 auto; color: var(--accent-dark); }
.next-drill strong { display: block; margin-bottom: 4px; font-size: var(--text-xs); }
.next-drill p { color: var(--text-soft); font-size: var(--text-sm); line-height: 1.7; }
.citation { display: flex; align-items: flex-start; gap: 5px; margin-top: 14px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; overflow-wrap: anywhere; }
@keyframes reveal { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
@media (max-width: 560px) { .feedback-item__body { padding-left: 0; } .feedback-item__header { gap: 10px; } }
@media (pointer: coarse) { .rewrite-favorite { width: 44px; height: 44px; } }
@media (prefers-reduced-motion: reduce) { .feedback-item__body { animation: none; } }
</style>
