<script setup lang="ts">
import { computed, type Component } from 'vue'
import { CircleAlert, CircleCheck, Info, LoaderCircle, WifiOff } from '@lucide/vue'

const props = withDefaults(defineProps<{
  tone?: 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'offline' | 'loading'
  title?: string
  message?: string
  icon?: Component
  role?: 'status' | 'alert'
  inline?: boolean
  centered?: boolean
}>(), {
  tone: 'neutral',
  inline: false,
  centered: false,
})

const icons: Record<string, Component> = {
  neutral: Info,
  info: Info,
  success: CircleCheck,
  warning: CircleAlert,
  danger: CircleAlert,
  offline: WifiOff,
  loading: LoaderCircle,
}
const resolvedIcon = computed(() => props.icon ?? icons[props.tone])
const resolvedRole = computed(() => props.role ?? (props.tone === 'danger' || props.tone === 'offline' ? 'alert' : 'status'))
</script>

<template>
  <div class="state-notice" :class="[`state-notice--${tone}`, { 'is-inline': inline, 'is-centered': centered }]" :role="resolvedRole">
    <component :is="resolvedIcon" :size="inline ? 17 : 24" :class="{ spin: tone === 'loading' }" aria-hidden="true" />
    <div class="state-notice__content">
      <strong v-if="title">{{ title }}</strong>
      <p v-if="message">{{ message }}</p>
      <slot />
    </div>
    <div v-if="$slots.actions" class="state-notice__actions"><slot name="actions" /></div>
  </div>
</template>

<style scoped>
.state-notice { display: flex; align-items: flex-start; gap: 12px; padding: 18px 20px; border: 1px solid var(--line); border-radius: var(--radius-xl); color: var(--text-soft); background: var(--surface); font-size: var(--text-sm); line-height: 1.75; }
.state-notice > svg { flex: 0 0 auto; margin-top: 2px; }
.state-notice__content { min-width: 0; flex: 1; }
.state-notice__content strong { display: block; color: var(--ink); font-size: var(--text-md); }
.state-notice__content p { margin-top: 4px; }
.state-notice__actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; flex: 0 0 auto; }
.state-notice.is-inline { align-items: center; padding: 11px 14px; border-radius: var(--radius-lg); font-size: var(--text-xs); }
.state-notice.is-inline > svg { margin-top: 0; }
.state-notice.is-inline .state-notice__content strong { font-size: var(--text-xs); }
.state-notice.is-inline .state-notice__content p { margin-top: 2px; }
.state-notice.is-centered { flex-direction: column; align-items: center; text-align: center; padding: 38px 24px; }
.state-notice.is-centered .state-notice__actions { justify-content: center; }
.state-notice--info, .state-notice--loading { color: var(--forest); border-color: var(--mint-line); background: var(--mint-soft); }
.state-notice--info .state-notice__content strong, .state-notice--loading .state-notice__content strong { color: var(--forest); }
.state-notice--success { color: var(--success); border-color: var(--success-line); background: var(--success-soft); }
.state-notice--success .state-notice__content strong { color: var(--success); }
.state-notice--warning { color: var(--warning); border-color: var(--warning-line); background: var(--warning-soft); }
.state-notice--warning .state-notice__content strong { color: var(--warning); }
.state-notice--danger { color: var(--danger); border-color: var(--danger-line); background: var(--danger-soft-2); }
.state-notice--danger .state-notice__content strong { color: var(--danger); }
.state-notice--offline { color: var(--warning); border-color: var(--warning-line); background: var(--warning-soft-2); }
.state-notice--offline .state-notice__content strong { color: var(--warning); }
@media (max-width: 560px) {
  .state-notice:not(.is-centered) { flex-wrap: wrap; }
  .state-notice__actions { width: 100%; padding-left: 29px; }
  .state-notice.is-inline .state-notice__actions { padding-left: 27px; }
}
</style>
