<script setup lang="ts">
import { nextTick, onUnmounted, ref, watch } from 'vue'
import { X } from '@lucide/vue'

const props = withDefaults(defineProps<{
  open: boolean
  labelledby: string
  describedby?: string
  size?: 'sm' | 'md' | 'lg'
  closeLabel?: string
  closeOnBackdrop?: boolean
}>(), {
  size: 'md',
  closeLabel: '关闭弹窗',
  closeOnBackdrop: true,
})

const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLElement | null>(null)
let previousFocus: HTMLElement | null = null
let previousOverflow = ''
let locked = false

function focusableElements() {
  if (!dialog.value) return []
  return Array.from(dialog.value.querySelectorAll<HTMLElement>(
    'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
  ))
}

function release() {
  if (!locked) return
  locked = false
  document.body.style.overflow = previousOverflow
  const target = previousFocus
  previousFocus = null
  if (target && document.contains(target)) target.focus()
}

function close() {
  emit('close')
}

function onBackdrop() {
  if (props.closeOnBackdrop) close()
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    close()
    return
  }
  if (event.key !== 'Tab') return
  const focusable = focusableElements()
  if (!focusable.length) {
    event.preventDefault()
    dialog.value?.focus()
    return
  }
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  const active = document.activeElement
  if (event.shiftKey && (active === first || active === dialog.value || !dialog.value?.contains(active))) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && (active === last || !dialog.value?.contains(active))) {
    event.preventDefault()
    first.focus()
  }
}

watch(() => props.open, async (open) => {
  if (open) {
    if (document.activeElement instanceof HTMLElement) previousFocus = document.activeElement
    if (!locked) {
      previousOverflow = document.body.style.overflow
      document.body.style.overflow = 'hidden'
      locked = true
    }
    await nextTick()
    const preferred = dialog.value?.querySelector<HTMLElement>('[data-autofocus]:not(:disabled)')
    const focusable = focusableElements()
    ;(preferred ?? focusable[0] ?? dialog.value)?.focus()
  } else {
    release()
  }
}, { immediate: true })

onUnmounted(release)
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="base-modal" role="presentation" @click.self="onBackdrop">
      <section
        ref="dialog"
        class="base-modal__dialog"
        :class="`base-modal__dialog--${size}`"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="labelledby"
        :aria-describedby="describedby"
        tabindex="-1"
        @keydown="onKeydown"
      >
        <button type="button" class="icon-button base-modal__close" :aria-label="closeLabel" @click="close"><X :size="19" /></button>
        <slot />
      </section>
    </div>
  </Teleport>
</template>

<style scoped>
.base-modal { position: fixed; inset: 0; z-index: var(--z-modal); display: flex; align-items: center; justify-content: center; padding: 20px; background: var(--overlay-strong); backdrop-filter: blur(5px); overflow-y: auto; }
.base-modal__dialog { position: relative; width: min(100%, 480px); max-height: calc(100dvh - 40px); overflow-y: auto; padding: 30px; border-radius: var(--radius-4xl); background: var(--surface); box-shadow: var(--shadow-modal); text-align: left; }
.base-modal__dialog--sm { width: min(100%, 420px); }
.base-modal__dialog--md { width: min(100%, 560px); }
.base-modal__dialog--lg { width: min(100%, 720px); }
.base-modal__close { position: absolute; top: 12px; right: 12px; z-index: 1; }
@media (max-width: 560px) {
  .base-modal { align-items: flex-end; padding: 0; }
  .base-modal__dialog { width: 100%; max-height: 92dvh; padding: 26px 20px 22px; border-radius: var(--radius-4xl) var(--radius-4xl) 0 0; }
}
</style>
