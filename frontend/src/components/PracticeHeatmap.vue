<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ArrowRight, Check, ChevronLeft, ChevronRight, Clock3, Flame, Info } from '@lucide/vue'
import { localDateKey, practiceLevel, useActivityStore } from '../stores/activity'
import { useAuthStore } from '../stores/auth'

const activity = useActivityStore()
const auth = useAuthStore()
const today = new Date()
today.setHours(0, 0, 0, 0)
const todayKey = localDateKey(today)
const levelColors = ['var(--heat-0)', 'var(--heat-1)', 'var(--heat-2)', 'var(--heat-3)', 'var(--heat-4)', 'var(--heat-5)']

interface HeatDay { key: string; date: Date; minutes: number; completed: number; actual: boolean; demo: boolean; level: number }
const isReal = computed(() => auth.isRealSession)
function demoMinutes(key: string, index: number) {
  if (key === todayKey) return 0
  const value = (index * 19 + Number(key.slice(-2)) * 7) % 23
  if (value < 8) return 0
  return [7, 35, 75, 135, 200][value % 5]
}
const days = computed<HeatDay[]>(() => {
  const start = new Date(today)
  start.setDate(start.getDate() - 363)
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))
  const result: HeatDay[] = []
  const cursor = new Date(start)
  let index = 0
  while (cursor <= today) {
    const key = localDateKey(cursor)
    const actual = activity.days[key]
    const synthetic = !actual && !isReal.value
    const minutes = actual?.minutes ?? (synthetic ? demoMinutes(key, index) : 0)
    const completed = actual?.completed ?? (synthetic && minutes > 0 ? 1 : 0)
    result.push({ key, date: new Date(cursor), minutes, completed, actual: Boolean(actual), demo: synthetic, level: practiceLevel(minutes) })
    cursor.setDate(cursor.getDate() + 1)
    index += 1
  }
  return result
})
const scrollContainer = ref<HTMLDivElement | null>(null)
const selectedIndex = ref(days.value.length - 1)
const selectedDay = computed(() => days.value[selectedIndex.value] ?? days.value[days.value.length - 1])
onMounted(() => {
  if (scrollContainer.value) scrollContainer.value.scrollLeft = scrollContainer.value.scrollWidth
})
const weeks = computed(() => {
  const result: HeatDay[][] = []
  for (let index = 0; index < days.value.length; index += 7) result.push(days.value.slice(index, index + 7))
  return result
})
const monthLabels = computed(() => weeks.value.map((week, index) => {
  const current = week[0].date
  const previous = weeks.value[index - 1]?.[0].date
  return !previous || current.getMonth() !== previous.getMonth() ? `${current.getMonth() + 1}月` : ''
}))
const todayMinutes = computed(() => activity.todayMinutes)
const todayCompleted = computed(() => activity.todayCompleted)
const todayDuration = computed(() => formatDuration(todayMinutes.value))
const weekDuration = computed(() => formatDuration(activity.weekMinutes))
const totalDuration = computed(() => formatDuration(activity.totalMinutes))
const yearPracticedDays = computed(() => days.value.filter((day) => day.minutes > 0).length)
const yearTotalMinutes = computed(() => days.value.reduce((sum, day) => sum + day.minutes, 0))
const headerNote = computed(() => isReal.value ? '本机活动数据 · 不云同步' : '历史演示数据 · 今日实时统计')
function formatDuration(minutes: number) {
  const normalized = Math.max(0, Math.floor(minutes))
  const hours = Math.floor(normalized / 60)
  const remainder = normalized % 60
  return hours ? `${hours} 小时 ${remainder} 分钟` : `${normalized} 分钟`
}
function dayLabel(day: HeatDay) {
  const suffix = day.demo ? '（演示数据）' : day.actual ? '（本机记录）' : isReal.value ? '（本机无记录）' : ''
  return `${day.key}：学习 ${formatDuration(day.minutes)}，完成 ${day.completed} 次${suffix}`
}
function selectDay(index: number, scroll = false) {
  selectedIndex.value = Math.max(0, Math.min(days.value.length - 1, index))
  if (!scroll) return
  void nextTick(() => {
    document.getElementById(`heat-day-${selectedIndex.value}`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  })
}
function onGridKeydown(event: KeyboardEvent) {
  const offsets: Record<string, number> = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7 }
  if (event.key in offsets) selectDay(selectedIndex.value + offsets[event.key], true)
  else if (event.key === 'Home') selectDay(0, true)
  else if (event.key === 'End') selectDay(days.value.length - 1, true)
  else return
  event.preventDefault()
}
</script>

<template>
  <section class="heatmap-card" aria-labelledby="heatmap-title">
    <div class="heatmap-header">
      <div><p class="eyebrow">PRACTICE CONSISTENCY</p><h2 id="heatmap-title">我的练习热力图</h2><p>只统计有效练习活动（设备检测、正式作答/提交、报告阅读），不把登录和页面放置算进去；按当前登录邮箱保存在本机，不云同步。</p></div>
      <span class="heatmap-note"><Info :size="13" /> {{ headerNote }}</span>
    </div>
    <p v-if="activity.storageWarning" class="storage-warning" role="status">{{ activity.storageWarning }}</p>
    <div class="today-summary">
      <div class="today-status" :class="{ 'has-practiced': todayMinutes > 0 }"><span><Check :size="20" /></span><div><strong>{{ todayMinutes > 0 ? '今天已有练习活动' : '今天还未练习' }}</strong><p>{{ todayMinutes > 0 ? '保持这个节奏，每一次开口都算数。' : '从一个 2 分钟的回答开始就好。' }}</p></div></div>
      <div class="today-metric"><Clock3 :size="17" /><span>今日<strong>{{ todayDuration }}</strong></span></div>
      <div class="today-metric"><Clock3 :size="17" /><span>本周<strong>{{ weekDuration }}</strong></span></div>
      <div class="today-metric total-metric"><Clock3 :size="17" /><span>累计<strong>{{ totalDuration }}</strong><small>{{ activity.practicedDays }} 天 · {{ activity.totalCompleted }} 次完成</small></span></div>
      <div class="today-metric"><Flame :size="17" /><span>今日完成<strong>{{ todayCompleted }} 次</strong></span></div>
      <RouterLink to="/questions" class="button button--primary button--small">{{ todayMinutes > 0 ? '继续练习' : '开始练习' }} <ArrowRight :size="14" /></RouterLink>
    </div>
    <div ref="scrollContainer" class="heatmap-scroll" aria-label="近一年练习热力图，可横向滚动">
      <div class="heatmap-content">
        <div class="heatmap-months"><span v-for="(label, index) in monthLabels" :key="index">{{ label }}</span></div>
        <div class="heatmap-body">
          <div class="weekday-labels"><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span></div>
          <div class="heatmap-grid" role="grid" tabindex="0" aria-label="近一年每日有效练习时长，使用方向键查看每一天" :aria-activedescendant="`heat-day-${selectedIndex}`" @keydown="onGridKeydown">
            <span v-for="(day, index) in days" :id="`heat-day-${index}`" :key="day.key" class="heat-cell" :class="{ 'is-today': day.key === todayKey, 'is-selected': selectedIndex === index }" :style="{ background: levelColors[day.level] }" :title="dayLabel(day)" role="gridcell" :aria-label="dayLabel(day)" :aria-selected="selectedIndex === index" @mouseenter="selectDay(index)" @click="selectDay(index)" />
          </div>
        </div>
      </div>
    </div>
    <div class="heatmap-nav">
      <button type="button" class="icon-button heatmap-step" aria-label="查看前一天" :disabled="selectedIndex <= 0" @click="selectDay(selectedIndex - 1, true)"><ChevronLeft :size="17" /></button>
      <p class="heatmap-selection" aria-live="polite">{{ selectedDay ? dayLabel(selectedDay) : '聚焦热力图后，可用方向键查看每日记录。' }}</p>
      <button type="button" class="icon-button heatmap-step" aria-label="查看后一天" :disabled="selectedIndex >= days.length - 1" @click="selectDay(selectedIndex + 1, true)"><ChevronRight :size="17" /></button>
    </div>
    <div class="heatmap-footer"><div class="year-stats"><span>近一年 <strong>{{ yearPracticedDays }}</strong> 天有练习</span><span>近一年累计 <strong>{{ yearTotalMinutes }}</strong> 分钟</span></div><div class="heatmap-legend"><span>少</span><i v-for="color in levelColors" :key="color" :style="{ background: color }" /><span>多</span></div></div>
    <div class="level-explanation"><span>1级 1–29分钟</span><span>2级 30–59分钟</span><span>3级 1–2小时</span><span>4级 2–3小时</span><span>5级 ≥3小时</span></div>
  </section>
</template>

<style scoped>
.heatmap-card { padding: 27px; border: 1px solid var(--line); border-radius: var(--radius-2xl); background: var(--surface); }
.heatmap-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; }
.heatmap-header h2 { margin-top: 6px; font-size: 18px; }
.heatmap-header > div > p:last-child { margin-top: 6px; color: var(--muted); font-size: var(--text-xs); line-height: 1.6; }
.heatmap-note { display: inline-flex; align-items: center; gap: 4px; padding: 5px 8px; border-radius: var(--radius-pill); color: var(--text-soft); background: var(--canvas); font-size: var(--text-2xs); white-space: nowrap; }
.today-summary { display: grid; grid-template-columns: minmax(190px, 1fr) repeat(4, auto) auto; align-items: center; gap: 18px; margin-top: 22px; padding: 18px; border-radius: var(--radius-xl); background: var(--canvas); }
.today-status { display: flex; align-items: center; gap: 11px; }
.today-status > span { display: inline-flex; padding: 9px; border-radius: 50%; color: var(--muted); background: #e4e9e4; }
.today-status.has-practiced > span { color: var(--on-dark); background: var(--success); }
.today-status strong { display: block; font-size: var(--text-xs); }
.today-status p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); }
.today-metric { display: flex; align-items: center; gap: 8px; color: var(--forest-light); }
.today-metric span { color: var(--muted); font-size: var(--text-2xs); }
.today-metric strong { display: block; margin-top: 4px; color: var(--ink); font-size: var(--text-xs); white-space: nowrap; }
.today-metric small { display: block; margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); white-space: nowrap; }
.heatmap-scroll { margin-top: 25px; padding-bottom: 8px; overflow-x: auto; }
.heatmap-content { min-width: 830px; }
.heatmap-months { display: grid; grid-auto-flow: column; grid-auto-columns: 12px; gap: 3px; margin-left: 28px; height: 17px; }
.heatmap-months span { color: var(--muted); font-size: var(--text-2xs); white-space: nowrap; }
.heatmap-body { display: flex; gap: 8px; }
.weekday-labels { width: 20px; display: grid; grid-template-rows: repeat(7, 12px); gap: 3px; color: var(--muted); font-size: var(--text-2xs); line-height: 12px; }
.weekday-labels span:nth-child(even) { visibility: hidden; }
.heatmap-grid { display: grid; grid-template-rows: repeat(7, 12px); grid-auto-flow: column; grid-auto-columns: 12px; gap: 3px; }
.heat-cell { width: 12px; height: 12px; border-radius: 2px; box-shadow: inset 0 0 0 1px rgba(27, 75, 62, .035); cursor: pointer; touch-action: manipulation; }
.heat-cell:hover { outline: 2px solid var(--forest-light); outline-offset: 1px; }
.heat-cell.is-today { outline: 2px solid var(--accent); outline-offset: 1px; }
.heat-cell.is-selected { box-shadow: inset 0 0 0 2px var(--forest); }
.heatmap-grid:focus-visible { outline: 2px solid var(--forest-light); outline-offset: 5px; border-radius: 3px; }
.heatmap-nav { display: flex; align-items: center; gap: 8px; margin-top: 10px; }
.heatmap-selection { min-height: 20px; flex: 1; min-width: 0; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.6; overflow-wrap: anywhere; }
.heatmap-step { width: 44px; height: 44px; flex: 0 0 auto; }
.storage-warning { margin-top: 15px; padding: 10px 12px; border-radius: var(--radius-md); color: var(--warning); background: var(--warning-soft-2); font-size: var(--text-xs); line-height: 1.7; }
.heatmap-footer { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 12px; }
.year-stats { display: flex; flex-wrap: wrap; gap: 16px; color: var(--muted); font-size: var(--text-2xs); }
.year-stats strong { color: var(--forest); font-weight: 650; }
.heatmap-legend { display: flex; align-items: center; gap: 4px; color: var(--muted); font-size: var(--text-2xs); }
.heatmap-legend i { width: 11px; height: 11px; border-radius: 2px; }
.level-explanation { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 14px; padding-top: 13px; border-top: 1px solid var(--line-soft); color: var(--muted); font-size: var(--text-2xs); }
@media (max-width: 1200px) { .today-summary { grid-template-columns: repeat(3, 1fr); } .today-status { grid-column: span 2; } .today-summary > .button { justify-self: start; } }
@media (max-width: 560px) { .heatmap-card { padding: 21px 16px; } .heatmap-header { flex-direction: column; gap: 10px; } .today-summary { grid-template-columns: 1fr; gap: 15px; } .today-status { grid-column: auto; } .today-summary > .button { width: 100%; } .heatmap-footer { align-items: flex-start; flex-direction: column; } .year-stats { flex-wrap: wrap; } }
</style>
