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
      <div class="question-card__actions"><span class="difficulty">{{ question.difficulty }}</span><button v-if="auth.isLoggedIn" class="favorite-button" :class="{ 'is-active': isFavorite }" :aria-pressed="isFavorite" :aria-label="`${isFavorite ? '取消收藏' : '收藏'}题目：${question.title}`" @click.stop="toggleFavorite"><Star :size="17" :fill="isFavorite ? 'currentColor' : 'none'" /></button></div>
    </div>
    <div class="question-card__content">
      <p class="question-card__topic">{{ question.topic }}</p>
      <h3>{{ question.title }}</h3>
      <p class="question-card__zh">{{ question.titleZh }}</p>
      <p v-if="!compact" class="question-card__description">{{ question.description }}</p>
    </div>
    <div class="question-card__footer">
      <div class="question-card__meta"><span><Clock3 :size="14" />{{ question.duration }}</span><span><Layers3 :size="14" />{{ question.items }} {{ question.items > 1 ? '项任务' : '道题目' }}</span></div>
      <button class="round-action" :aria-label="`选择题目：${question.title}`" @click="emit('select', question)"><ArrowUpRight :size="19" /></button>
    </div>
  </article>
</template>

<style scoped>
.question-card { min-height: 285px; display: flex; flex-direction: column; padding: 22px; border: 1px solid var(--line); border-radius: 16px; background: var(--surface); transition: transform .2s, border-color .2s, box-shadow .2s; }
.question-card:hover { transform: translateY(-2px); border-color: #b8c8bd; box-shadow: 0 10px 30px rgba(75,57,40,.07); }
.question-card__top, .question-card__footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.question-card__badges { display: flex; align-items: center; gap: 8px; color: var(--text-soft); font-size: 11px; font-weight: 600; }
.question-card__actions { display: flex; align-items: center; gap: 7px; }
.exam-badge { padding: 4px 7px; border-radius: 5px; color: var(--forest); background: var(--mint); font-size: 9px; font-weight: 800; letter-spacing: .6px; }
.exam-badge.is-toefl { color: #625021; background: #f3ecd5; }
.difficulty { color: var(--muted); font-size: 10px; }
.favorite-button { width: 29px; height: 29px; display: inline-flex; align-items: center; justify-content: center; padding: 0; border: 1px solid var(--line); border-radius: 50%; color: var(--muted); background: var(--surface); cursor: pointer; }
.favorite-button.is-active { color: #9a671e; border-color: #e4c78d; background: #fff5d9; }
.question-card__content { margin: 23px 0; }
.question-card__topic { margin-bottom: 8px; color: var(--accent-dark); font-size: 11px; font-weight: 650; }
.question-card h3 { max-width: 340px; font-size: 18px; line-height: 1.4; letter-spacing: -.35px; }
.question-card__zh { margin-top: 6px; color: var(--text-soft); font-size: 12px; }
.question-card__description { margin-top: 14px; color: var(--muted); font-size: 12px; line-height: 1.75; }
.question-card__footer { margin-top: auto; padding-top: 16px; border-top: 1px solid var(--line-soft); }
.question-card__meta { display: flex; align-items: center; gap: 14px; color: var(--muted); font-size: 10px; }
.question-card__meta span { display: inline-flex; align-items: center; gap: 5px; }
.round-action { width: 34px; height: 34px; display: inline-flex; align-items: center; justify-content: center; border: 0; border-radius: 50%; color: var(--forest); background: var(--primary); cursor: pointer; transition: transform .18s, background .18s; }
.round-action:hover { transform: rotate(6deg); background: var(--primary-hover); }
.question-card--compact { min-height: 230px; }
.question-card--compact .question-card__content { margin: 18px 0; }
@media (max-width: 520px) { .question-card { min-height: 260px; } }
</style>
