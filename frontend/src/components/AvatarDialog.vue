<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { Check, ImagePlus, RefreshCw, Shuffle, Upload, X } from '@lucide/vue'
import { avatarPresets, fallbackAvatar, getAvatarPreset } from '../data/avatars'
import { isValidAvatar, useAuthStore } from '../stores/auth'
import type { AvatarValue } from '../types'
import UserAvatar from './UserAvatar.vue'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const auth = useAuthStore()
const dialog = ref<HTMLElement | null>(null)
const closeButton = ref<HTMLButtonElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const activeTab = ref<'preset' | 'custom'>('preset')
const draft = ref<AvatarValue>(fallbackAvatar())
const error = ref('')
const processing = ref(false)
const dragging = ref(false)
const maxFileSize = 2 * 1024 * 1024
const acceptedTypes = ['image/png', 'image/jpeg', 'image/webp']

const currentPreset = computed(() => draft.value.kind === 'preset' ? getAvatarPreset(draft.value.presetId) : null)
const dirty = computed(() => {
  const saved = auth.avatar
  if (!saved || saved.kind !== draft.value.kind) return true
  return saved.kind === 'preset' && draft.value.kind === 'preset'
    ? saved.presetId !== draft.value.presetId
    : saved.kind === 'custom' && draft.value.kind === 'custom' && saved.dataUrl !== draft.value.dataUrl
})
const sourceDescription = computed(() => currentPreset.value ? `默认头像 · ${currentPreset.value.name}` : '自定义图片 · 仅保存在本机')

function defaultForUser(): AvatarValue {
  return fallbackAvatar(auth.user?.email, auth.user?.nickname)
}
function emitClose() {
  emit('close')
}
function setTab(tab: 'preset' | 'custom') {
  activeTab.value = tab
}
function onTabKeydown(event: KeyboardEvent) {
  if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
  event.preventDefault()
  activeTab.value = activeTab.value === 'preset' ? 'custom' : 'preset'
  void nextTick(() => {
    document.getElementById(activeTab.value === 'preset' ? 'avatar-tab-preset' : 'avatar-tab-custom')?.focus()
  })
}
function selectPreset(presetId: string) {
  draft.value = { kind: 'preset', presetId }
  error.value = ''
}
function randomPreset() {
  const currentId = draft.value.kind === 'preset' ? draft.value.presetId : ''
  const candidates = avatarPresets.filter((preset) => preset.id !== currentId)
  selectPreset(candidates[Math.floor(Math.random() * candidates.length)].id)
}
function restoreDefault() {
  draft.value = defaultForUser()
  error.value = ''
}
function chooseFile() {
  fileInput.value?.click()
}
function onFileInput(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) void processFile(file)
  input.value = ''
}
function onDrop(event: DragEvent) {
  dragging.value = false
  const file = event.dataTransfer?.files[0]
  if (file) void processFile(file)
}
function loadImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error('无法读取这张图片，请换一张试试'))
    image.src = url
  })
}
async function processFile(file: File) {
  error.value = ''
  if (!acceptedTypes.includes(file.type)) {
    error.value = '仅支持 PNG、JPG 或 WebP 图片。'
    return
  }
  if (file.size > maxFileSize) {
    error.value = '图片不能超过 2MB，请压缩后再试。'
    return
  }
  processing.value = true
  const objectUrl = URL.createObjectURL(file)
  try {
    const image = await loadImage(objectUrl)
    const side = Math.min(image.naturalWidth, image.naturalHeight)
    if (!side) throw new Error('图片内容为空，请换一张试试')
    const canvas = document.createElement('canvas')
    canvas.width = 256
    canvas.height = 256
    const context = canvas.getContext('2d')
    if (!context) throw new Error('当前浏览器无法处理图片，请换用新版浏览器')
    context.fillStyle = '#fff8ef'
    context.fillRect(0, 0, 256, 256)
    context.drawImage(image, (image.naturalWidth - side) / 2, (image.naturalHeight - side) / 2, side, side, 0, 0, 256, 256)
    let dataUrl = canvas.toDataURL('image/webp', .86)
    if (!dataUrl.startsWith('data:image/webp')) dataUrl = canvas.toDataURL('image/jpeg', .88)
    if (!isValidAvatar({ kind: 'custom', dataUrl })) throw new Error('压缩后的图片无效，请换一张更小的图片')
    draft.value = { kind: 'custom', dataUrl }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '图片处理失败，请重试。'
  } finally {
    URL.revokeObjectURL(objectUrl)
    processing.value = false
  }
}
function saveAvatar() {
  try {
    auth.setAvatar(draft.value)
    emit('close')
  } catch (cause) {
    error.value = cause instanceof Error && cause.message.includes('头像')
      ? cause.message
      : '头像保存失败，可能是本机存储空间不足；原头像未改变。'
  }
}
function onKeydown(event: KeyboardEvent) {
  if (!props.open) return
  if (event.key === 'Escape') {
    event.preventDefault()
    emitClose()
    return
  }
  if (event.key !== 'Tab' || !dialog.value) return
  const focusable = Array.from(dialog.value.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), [tabindex="0"]'))
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last?.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first?.focus()
  }
}

watch(() => props.open, async (open) => {
  if (!open) return
  draft.value = auth.avatar ? { ...auth.avatar } : defaultForUser()
  activeTab.value = draft.value.kind === 'custom' ? 'custom' : 'preset'
  error.value = ''
  processing.value = false
  dragging.value = false
  await nextTick()
  closeButton.value?.focus()
}, { immediate: true })
onMounted(() => document.addEventListener('keydown', onKeydown))
onUnmounted(() => document.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Teleport to="body">
    <Transition name="avatar-modal">
      <div v-if="open" class="avatar-modal-backdrop" @click.self="emitClose">
        <section ref="dialog" class="avatar-dialog" role="dialog" aria-modal="true" aria-labelledby="avatar-dialog-title">
          <button ref="closeButton" class="icon-button avatar-dialog__close" aria-label="关闭头像设置" @click="emitClose"><X :size="19" /></button>
          <div class="avatar-dialog__preview">
            <UserAvatar :avatar="draft" :size="88" />
            <div><p class="eyebrow">MY AVATAR</p><h2 id="avatar-dialog-title">我的头像</h2><p>{{ auth.user?.nickname }} · {{ sourceDescription }}</p></div>
          </div>
          <div class="avatar-tabs" role="tablist" aria-label="头像来源" @keydown="onTabKeydown">
            <button id="avatar-tab-preset" type="button" role="tab" aria-controls="avatar-panel-preset" :tabindex="activeTab === 'preset' ? 0 : -1" :aria-selected="activeTab === 'preset'" :class="{ 'is-active': activeTab === 'preset' }" @click="setTab('preset')">默认头像</button>
            <button id="avatar-tab-custom" type="button" role="tab" aria-controls="avatar-panel-custom" :tabindex="activeTab === 'custom' ? 0 : -1" :aria-selected="activeTab === 'custom'" :class="{ 'is-active': activeTab === 'custom' }" @click="setTab('custom')">上传图片</button>
          </div>

          <div v-if="activeTab === 'preset'" id="avatar-panel-preset" class="avatar-panel" role="tabpanel" aria-labelledby="avatar-tab-preset">
            <div class="avatar-preset-grid">
              <button v-for="preset in avatarPresets" :key="preset.id" class="avatar-preset" :class="{ 'is-selected': currentPreset?.id === preset.id }" :aria-label="`选择${preset.name}`" :aria-pressed="currentPreset?.id === preset.id" @click="selectPreset(preset.id)">
                <UserAvatar :avatar="{ kind: 'preset', presetId: preset.id }" :size="64" :aria-label="preset.name" />
                <span>{{ preset.name }}</span>
                <i v-if="currentPreset?.id === preset.id" aria-hidden="true"><Check :size="12" /></i>
              </button>
            </div>
            <button class="random-avatar" @click="randomPreset"><Shuffle :size="15" /> 随机换一个</button>
          </div>

          <div v-else id="avatar-panel-custom" class="avatar-panel upload-panel" role="tabpanel" aria-labelledby="avatar-tab-custom">
            <input ref="fileInput" class="sr-only" type="file" accept="image/png,image/jpeg,image/webp" @change="onFileInput" />
            <button class="avatar-dropzone" :class="{ 'is-dragging': dragging }" :disabled="processing" @click="chooseFile" @dragenter.prevent="dragging = true" @dragover.prevent @dragleave.prevent="dragging = false" @drop.prevent="onDrop">
              <Upload :size="25" />
              <strong>{{ processing ? '正在生成 256 × 256 预览…' : '点击选择或拖拽图片到这里' }}</strong>
              <span>PNG、JPG、WebP · 最大 2MB</span>
            </button>
            <p class="avatar-upload-note"><ImagePlus :size="15" /> 图片会在浏览器内居中裁切并压缩为 256 × 256；不会上传服务器。</p>
            <p v-if="draft.kind === 'custom'" class="avatar-upload-success" role="status"><Check :size="14" /> 已生成本地预览，保存后生效。</p>
            <button class="remove-custom" :disabled="draft.kind !== 'custom'" @click="restoreDefault"><RefreshCw :size="14" /> 移除自定义图片，恢复默认</button>
          </div>

          <p v-if="error" class="avatar-error" role="alert">{{ error }}</p>
          <p class="avatar-local-note">头像仅保存在当前浏览器，不代表已上传或云端同步。</p>
          <div class="avatar-dialog__actions">
            <button class="button button--secondary" @click="restoreDefault">恢复默认</button>
            <button class="button button--secondary" @click="emitClose">取消</button>
            <button class="button button--primary" :disabled="!dirty || processing" @click="saveAvatar">保存头像</button>
          </div>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.avatar-modal-backdrop { position: fixed; inset: 0; z-index: 120; display: flex; align-items: center; justify-content: center; padding: 20px; background: var(--overlay); backdrop-filter: blur(5px); }
.avatar-dialog { position: relative; width: min(100%, 650px); max-height: min(90dvh, 790px); overflow-y: auto; padding: 30px; border: 1px solid rgba(255,255,255,.7); border-radius: var(--radius-4xl); background: var(--surface); box-shadow: var(--shadow-modal); }
.avatar-dialog__close { position: absolute; top: 15px; right: 15px; z-index: 1; }
.avatar-dialog__preview { display: flex; align-items: center; gap: 18px; padding-right: 35px; }
.avatar-dialog__preview h2 { margin-top: 5px; font-size: 25px; }
.avatar-dialog__preview > div > p:last-child { margin-top: 7px; color: var(--text-soft); font-size: var(--text-xs); }
.avatar-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 25px; padding: 4px; border-radius: var(--radius-xl); background: var(--canvas); }
.avatar-tabs button { min-height: 44px; border: 0; border-radius: 8px; color: var(--muted); background: transparent; font-size: var(--text-sm); cursor: pointer; }
.avatar-tabs button.is-active { color: var(--forest); background: var(--surface); box-shadow: 0 2px 9px rgba(75,57,40,.09); font-weight: 650; }
.avatar-panel { padding-top: 22px; }
.avatar-preset-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
.avatar-preset { position: relative; display: flex; align-items: center; flex-direction: column; gap: 8px; padding: 13px 7px 10px; border: 2px solid transparent; border-radius: var(--radius-2xl); color: var(--text-soft); background: var(--canvas); cursor: pointer; transition: transform .18s, border-color .18s, background .18s; }
.avatar-preset:hover { transform: translateY(-2px) scale(1.025); background: var(--mint-soft); }
.avatar-preset.is-selected { border-color: var(--forest-light); color: var(--forest); background: var(--mint-soft); }
.avatar-preset > span { font-size: var(--text-2xs); }
.avatar-preset > i { position: absolute; top: 7px; right: 7px; width: 20px; height: 20px; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; color: white; background: var(--forest-light); }
.random-avatar, .remove-custom { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-height: 44px; margin-top: 12px; padding: 7px 0; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); font-weight: 650; cursor: pointer; }
.random-avatar { width: 100%; }
.avatar-dropzone { width: 100%; min-height: 155px; display: flex; align-items: center; justify-content: center; flex-direction: column; gap: 10px; padding: 24px; border: 1px dashed var(--mint-line-strong); border-radius: var(--radius-2xl); color: var(--forest); background: var(--mint-soft); cursor: pointer; transition: background .18s, border-color .18s; }
.avatar-dropzone.is-dragging { border-color: var(--forest); background: var(--mint); }
.avatar-dropzone strong { font-size: var(--text-sm); }
.avatar-dropzone span { color: var(--muted); font-size: var(--text-2xs); }
.avatar-upload-note, .avatar-upload-success { display: flex; align-items: flex-start; gap: 6px; margin-top: 13px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.7; }
.avatar-upload-note svg, .avatar-upload-success svg { flex: 0 0 auto; margin-top: 2px; }
.avatar-upload-success { color: var(--success); }
.remove-custom:disabled { opacity: .45; cursor: not-allowed; }
.avatar-error { margin-top: 15px; padding: 11px 13px; border-radius: var(--radius-md); color: var(--danger); background: var(--danger-soft); font-size: var(--text-xs); line-height: 1.6; }
.avatar-local-note { margin-top: 19px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.7; }
.avatar-dialog__actions { display: grid; grid-template-columns: 1fr 1fr 1.25fr; gap: 9px; margin-top: 17px; }
.avatar-modal-enter-active, .avatar-modal-leave-active { transition: opacity .18s; }
.avatar-modal-enter-active .avatar-dialog, .avatar-modal-leave-active .avatar-dialog { transition: transform .18s, opacity .18s; }
.avatar-modal-enter-from, .avatar-modal-leave-to { opacity: 0; }
.avatar-modal-enter-from .avatar-dialog, .avatar-modal-leave-to .avatar-dialog { opacity: 0; transform: translateY(8px) scale(.985); }
@media (max-width: 560px) {
  .avatar-modal-backdrop { align-items: flex-end; padding: 10px; }
  .avatar-dialog { max-height: 92dvh; padding: 24px 17px 18px; border-radius: 20px; }
  .avatar-dialog__preview { gap: 13px; }
  .avatar-dialog__preview h2 { font-size: 22px; }
  .avatar-preset-grid { grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .avatar-preset { padding: 10px 3px 8px; }
  .avatar-preset :deep(.user-avatar) { width: 56px !important; height: 56px !important; }
  .avatar-dialog__actions { grid-template-columns: 1fr 1fr; }
  .avatar-dialog__actions .button--primary { grid-column: 1 / -1; grid-row: 1; }
}
@media (prefers-reduced-motion: reduce) {
  .avatar-modal-enter-active, .avatar-modal-leave-active, .avatar-modal-enter-active .avatar-dialog, .avatar-modal-leave-active .avatar-dialog, .avatar-preset, .avatar-dropzone { transition: none; }
}
</style>
