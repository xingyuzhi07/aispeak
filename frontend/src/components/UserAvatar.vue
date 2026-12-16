<script setup lang="ts">
import { computed } from 'vue'
import { defaultAvatarPreset, fallbackAvatar, getAvatarPreset } from '../data/avatars'
import { isValidAvatar, useAuthStore } from '../stores/auth'
import type { AvatarValue } from '../types'

const props = withDefaults(defineProps<{
  avatar?: AvatarValue | null
  size?: number
  alt?: string
  ariaLabel?: string
}>(), { size: 40 })

const auth = useAuthStore()
const source = computed(() => props.avatar === undefined ? auth.avatar : props.avatar)
const resolved = computed<AvatarValue>(() => {
  if (source.value && isValidAvatar(source.value)) return source.value
  if (auth.user) return fallbackAvatar(auth.user.email, auth.user.nickname)
  return { kind: 'preset', presetId: defaultAvatarPreset.id }
})
const preset = computed(() => resolved.value.kind === 'preset' ? getAvatarPreset(resolved.value.presetId) ?? defaultAvatarPreset : null)
const accessibleLabel = computed(() => props.ariaLabel ?? (preset.value ? `当前头像：${preset.value.name}` : '当前头像：自定义图片'))
const initial = computed(() => auth.user?.nickname.trim().slice(0, 1) || '林')
</script>

<template>
  <span class="user-avatar" :style="{ width: `${size}px`, height: `${size}px`, backgroundColor: preset?.bg ?? '#fff0e5' }">
    <span v-if="preset" class="user-avatar__preset" role="img" :aria-label="accessibleLabel" v-html="preset.svg" />
    <img v-else-if="resolved.kind === 'custom'" class="user-avatar__image" :src="resolved.dataUrl" :alt="alt || '用户头像'" :aria-label="accessibleLabel" />
    <span v-else class="user-avatar__initial" role="img" :aria-label="accessibleLabel">{{ initial }}</span>
  </span>
</template>

<style scoped>
.user-avatar { position: relative; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; overflow: hidden; border: 2px solid rgba(255,253,249,.95); border-radius: 50%; box-shadow: 0 0 0 1px rgba(18,63,51,.2); vertical-align: middle; }
.user-avatar__preset, .user-avatar__image { width: 100%; height: 100%; display: block; }
.user-avatar__preset :deep(svg) { width: 100%; height: 100%; display: block; }
.user-avatar__image { object-fit: cover; }
.user-avatar__initial { color: var(--forest); font-size: 40%; font-weight: 700; }
</style>
