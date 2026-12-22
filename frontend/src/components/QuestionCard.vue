<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUpRight, Clock3, Layers3, Star } from '@lucide/vue'
import type { Question } from '../types'
import { useAuthStore } from '../stores/auth'
import { useFavoritesStore } from '../stores/favorites'

const props = defineProps<{ question: Question; compact?: boolean }>()
const emit = defineEmits<{ select: [question: Question] }>()
const auth = useAuthStore()
const favorites = useFavoritesStore()
const isFavorite = computed(() => favorites.isFavorite('question', props.question.id))
function toggleFavorite() {
  favorites.toggleFavorite({
    id: `question:${props.question.id}`,
    type: 'question',
    targetId: props.question.id,
    title: props.question.title,
    subtitle: `${props.question.exam} · ${props.question.task} · ${props.question.topic}`,
    exam: props.question.exam,
    route: `/questions?exam=${props.question.exam}&question=${props.question.id}`,
    createdAt: Date.now(),
  })
}
</script>

<template>
  <article class="question-card" :class="{ 'question-card--compact': compact }">
    <div class="question-card__top">
      <div class="question-card__badges"><span class="exam-badge" :class="question.exam === 'TOEFL' ? 'is-toefl' : ''">{{ question.exam }}</span><span>{{ question.task }}</span></div>
      <div class="question-card__actions"><span class="difficulty">{{ question.difficulty }}</span><button v-if="auth.isLoggedIn" type="button" class="favorite-button" :class="{ 'is-active': isFavorite }" :aria-pressed="isFavorite" :aria-label="`${isFavorite ? '取消收藏' : '收藏'}题目：${question.title}`" @click.stop="toggleFavorite"><Star :size="18" :fill="isFavorite ? 'currentColor' : 'none'" /></button></div>
    </div>
    <div class="question-card__content">
      <p class="question-card__topic">{{ question.topic }}</p>
      <h3>{{ question.title }}</h3>
      <p v-if="question.titleZh" class="question-card__zh">{{ question.titleZh }}</p>
      <p v-if="!compact" class="question-card__description">{{ question.description }}</p>
    </div>
    <div class="question-card__footer">
      <div class="question-card__meta"><span><Clock3 :size="14" />{{ question.duration }}</span><span><Layers3 :size="14" />{{ question.items }} {{ question.items > 1 ? '项任务' : '道题目' }}</span></div>
      <button type="button" class="round-action" :aria-label="`选择题目：${question.title}`" @click="emit('select', question)"><ArrowUpRight :size="19" /></button>
    </div>
  </article>
</template>

<style scoped>
.question-card { min-height: 285px; display: flex; flex-direction: column; padding: 22px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); transition: transform .2s, border-color .2s, box-shadow .2s; }
.question-card:hover { transform: translateY(-2px); border-color: var(--mint-line-strong); box-shadow: var(--shadow-md); }
.question-card__top, .question-card__footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.question-card__badges { display: flex; align-items: center; gap: 8px; color: var(--text-soft); font-size: var(--text-xs); font-weight: 600; }
.question-card__actions { display: flex; align-items: center; gap: 4px; }
.exam-badge { padding: 4px 7px; border-radius: var(--radius-xs); color: var(--forest); background: var(--mint); font-size: var(--text-2xs); font-weight: 800; letter-spacing: .6px; }
.exam-badge.is-toefl { color: #625021; background: #f3ecd5; }
.difficulty { color: var(--muted); font-size: var(--text-2xs); }
.favorite-button { width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; padding: 0; border: 0; border-radius: 50%; color: var(--muted); background: transparent; cursor: pointer; }
.favorite-button:hover { color: var(--star-ink); background: var(--star-soft); }
.favorite-button.is-active { color: #9a671e; }
.question-card__content { margin: 20px 0 23px; }
.question-card__topic { margin-bottom: 8px; color: var(--accent-dark); font-size: var(--text-xs); font-weight: 650; }
.question-card h3 { max-width: 340px; font-size: 18px; line-height: 1.4; letter-spacing: -.35px; }
.question-card__zh { margin-top: 6px; color: var(--text-soft); font-size: var(--text-sm); }
.question-card__description { margin-top: 14px; color: var(--muted); font-size: var(--text-xs); line-height: 1.75; }
.question-card__footer { margin-top: auto; padding-top: 16px; border-top: 1px solid var(--line-soft); }
.question-card__meta { display: flex; align-items: center; flex-wrap: wrap; gap: 10px 14px; color: var(--muted); font-size: var(--text-2xs); }
.question-card__meta span { display: inline-flex; align-items: center; gap: 5px; }
.round-action { width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; border: 0; border-radius: 50%; color: var(--forest); background: var(--primary); cursor: pointer; transition: transform var(--transition-fast), background var(--transition-fast); }
.round-action:hover { transform: rotate(6deg); background: var(--primary-hover); }
.question-card--compact { min-height: 230px; }
.question-card--compact .question-card__content { margin: 18px 0; }
@media (max-width: 520px) { .question-card { min-height: 260px; } }
@media (pointer: coarse) { .favorite-button, .round-action { width: 44px; height: 44px; } }
</style>
