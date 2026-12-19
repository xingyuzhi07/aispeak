<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDownToLine, Check, ChevronDown, CircleAlert, FileAudio, FileText, Globe2, ImagePlus, LockKeyhole, LogOut, Pencil, ShieldCheck, Trash2, X } from '@lucide/vue'
import { transcript } from '../data/mock'
import { useAuthStore } from '../stores/auth'
import { useActivityStore } from '../stores/activity'
import { useFeedbackStore } from '../stores/feedback'
import type { FeedbackType } from '../types'
import PracticeHeatmap from '../components/PracticeHeatmap.vue'
import FavoriteCollection from '../components/FavoriteCollection.vue'
import UserAvatar from '../components/UserAvatar.vue'
import AvatarDialog from '../components/AvatarDialog.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const activity = useActivityStore()
const feedbackStore = useFeedbackStore()
const saved = ref(false)
const exported = ref(false)
const recordingDeleted = ref(false)
const deleteRecordingOpen = ref(false)
const deleteAccountOpen = ref(false)
const deleteConfirmation = ref('')
const accountDeleteRequested = ref(false)
const editOpen = ref(false)
const editNickname = ref('')
const avatarOpen = ref(false)
const avatarTrigger = ref<HTMLElement | null>(null)
const identityAvatarButton = ref<HTMLButtonElement | null>(null)
const form = ref({ exam: 'IELTS', target: '7.0', date: '2027-01-30', language: '中文反馈 + 英文示例', playback: '自动播放考官问题', retention: '30 天' })
const feedbackType = ref<FeedbackType>('suggestion')
const feedbackDescription = ref('')
const feedbackContact = ref('')
const feedbackSaved = ref(false)
const typeNames: Record<FeedbackType, string> = { system_error: '系统错误', suggestion: '优化建议', other: '其他' }
const maskedEmail = computed(() => {
  const email = auth.user?.email ?? 'demo@aispeak.cn'
  const [name, domain] = email.split('@')
  return `${name.slice(0, 1)}***@${domain}`
})
const totalTime = computed(() => formatMinutes(activity.totalMinutes))
function formatMinutes(minutes: number) {
  if (minutes < 60) return `${minutes} 分钟`
  return `${Math.floor(minutes / 60)} 小时 ${minutes % 60} 分钟`
}
function formatTime(timestamp: number) {
  return new Date(timestamp).toLocaleString('zh-CN', { hour12: false })
}
function openAvatarDialog(event?: MouseEvent) {
  avatarTrigger.value = event?.currentTarget instanceof HTMLElement ? event.currentTarget : identityAvatarButton.value
  avatarOpen.value = true
}
function closeAvatarDialog() {
  avatarOpen.value = false
  void nextTick(() => avatarTrigger.value?.focus())
}
function openEditor() {
  editNickname.value = auth.user?.nickname ?? ''
  editOpen.value = true
}
function saveNickname() {
  auth.updateProfile(editNickname.value)
  editOpen.value = false
}
function logout() {
  auth.logout()
  router.push('/')
}
function saveProfile() {
  saved.value = true
  setTimeout(() => { saved.value = false }, 2200)
}
function exportText() {
  const content = `AISpeak爱说 · 练习文本导出\n\n题目：Describe a skill you learned from someone\n考试：IELTS Part 2\n日期：2026-12-15\n\n原始转写：\n${transcript}\n\nAI 练习反馈，非官方成绩。`
  const url = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = 'AISpeak爱说-练习文本.txt'
  anchor.click()
  URL.revokeObjectURL(url)
  exported.value = true
}
function submitFeedback() {
  feedbackStore.submitFeedback({ type: feedbackType.value, description: feedbackDescription.value, contact: feedbackContact.value, path: route.fullPath })
  feedbackDescription.value = ''
  feedbackContact.value = ''
  feedbackSaved.value = true
}
watch(() => route.query.avatar, (value) => {
  if (value !== '1') return
  avatarOpen.value = true
  void nextTick(() => { avatarTrigger.value = identityAvatarButton.value })
  const query = { ...route.query }
  delete query.avatar
  void router.replace({ path: route.path, query })
}, { immediate: true })
</script>

<template>
  <div class="profile-page page-enter">
    <section class="profile-heading"><p class="eyebrow">PERSONAL CENTER</p><h1>个人中心</h1><p>管理你的练习节奏、收藏、偏好与本机演示数据。</p></section>

    <section class="profile-card profile-section">
      <div class="identity"><button ref="identityAvatarButton" class="identity-avatar-button" aria-label="查看或更换头像" @click="openAvatarDialog"><UserAvatar :size="76" /></button><div><h2>{{ auth.user?.nickname }}</h2><p>{{ maskedEmail }}</p><span>{{ auth.isRealSession ? 'Supabase 云端账号' : '前端演示账号 · 非云端登录' }}</span></div></div>
      <div class="identity-actions"><button class="button button--secondary button--small" @click="openAvatarDialog"><ImagePlus :size="14" /> 更换头像</button><button class="button button--secondary button--small" @click="openEditor"><Pencil :size="14" /> 编辑资料</button><button class="button button--secondary button--small" @click="logout"><LogOut :size="14" /> 退出登录</button></div>
      <div class="profile-stats"><article><span>累计练习天数</span><strong>{{ activity.practicedDays }}<small>天</small></strong></article><article><span>累计有效时长</span><strong>{{ totalTime }}</strong></article><article><span>累计完成次数</span><strong>{{ activity.totalCompleted }}<small>次</small></strong></article><article><span>当前备考目标</span><strong>{{ form.exam }} · {{ form.target }}</strong></article></div>
      <p class="demo-caption">活动统计为本机数据（按当前登录邮箱隔离保存，不云同步）；界面中的历史报告与备考目标为演示内容。</p>
      <RouterLink to="/report/demo-report" class="recent-report"><span><FileText :size="18" /></span><div><small>最近完成 · 演示报告</small><strong>Describe a skill you learned from someone</strong><p>本题流利度与连贯性练习估计 6.0</p></div><span>查看报告 →</span></RouterLink>
    </section>

    <PracticeHeatmap />
    <FavoriteCollection />

    <section class="settings-section profile-section">
      <div class="section-title"><p class="eyebrow">SYSTEM SETTINGS</p><h2>系统设置</h2><p>备考目标、偏好、隐私与数据统一在这里管理。</p></div>
      <details open class="settings-group">
        <summary><span><Globe2 :size="18" /> 备考目标与偏好</span><ChevronDown :size="17" /></summary>
        <form @submit.prevent="saveProfile">
          <div class="form-heading"><p>用于推荐任务，不会改变题目的正式规则。</p><span v-if="saved" class="saved-badge"><Check :size="14" /> 已保存</span></div>
          <div class="form-grid"><label><span>备考考试</span><div class="field-select"><select v-model="form.exam"><option>IELTS</option><option>TOEFL 2026</option></select><ChevronDown :size="15" /></div></label><label><span>目标练习等级</span><div class="field-select"><select v-model="form.target"><option>6.5</option><option>7.0</option><option>7.5</option><option>8.0</option></select><ChevronDown :size="15" /></div><small>这是学习目标，不是 AI 预测成绩</small></label><label><span>预计考试日期</span><input v-model="form.date" type="date" /></label><label><span>反馈语言</span><div class="field-select"><select v-model="form.language"><option>中文反馈 + 英文示例</option><option>全英文反馈</option><option>全中文反馈</option></select><ChevronDown :size="15" /></div></label><label><span>题目音频</span><div class="field-select"><select v-model="form.playback"><option>自动播放考官问题</option><option>手动播放考官问题</option></select><ChevronDown :size="15" /></div></label></div>
          <div class="toggle-list"><label class="toggle-row"><span><strong>计时结束提醒</strong><small>同时显示文字和视觉提示，不仅依赖颜色或动画</small></span><input type="checkbox" checked role="switch" /></label><label class="toggle-row"><span><strong>减少动态效果</strong><small>跟随系统设置，降低波形与过渡动画</small></span><input type="checkbox" checked role="switch" /></label></div>
          <div class="form-actions"><button type="submit" class="button button--primary">保存设置 <Check :size="16" /></button></div>
        </form>
      </details>

      <details open class="settings-group">
        <summary><span><ShieldCheck :size="18" /> 隐私与数据</span><ChevronDown :size="17" /></summary>
        <div class="privacy-summary"><ShieldCheck :size="23" /><div><h3>你的练习数据由你掌控</h3><p>录音仅用于提供练习、转写与反馈。第三方处理包括语音、分析与云存储服务；不用于捆绑营销。当前页面为前端演示，不代表已上传。</p></div><span class="private-badge"><LockKeyhole :size="13" /> 私有存储</span></div>
        <div class="privacy-row"><div><h3>录音保留</h3><p>到期后自动删除，也可以提前删除单条录音。</p></div><div class="field-select field-select--small"><select v-model="form.retention" aria-label="录音保留时间"><option>30 天</option><option>7 天</option><option>练习完成后立即删除</option></select><ChevronDown :size="14" /></div></div>
        <div v-if="!recordingDeleted" class="recording-row"><span><FileAudio :size="19" /></span><div><strong>Describe a skill you learned from someone</strong><p>今天 14:32 · 2 分钟 · 预计 2027-01-14 删除 · 演示</p></div><button class="icon-button" aria-label="删除这条录音" @click="deleteRecordingOpen = true"><Trash2 :size="16" /></button></div><div v-else class="deleted-state"><Check :size="17" /><div><strong>录音已删除</strong><p>对应的音频访问链接已失效；文本报告按你的设置保留。</p></div></div>
        <div class="data-action"><span class="data-action__icon"><FileText :size="20" /></span><div><h3>导出我的文本数据</h3><p>下载题目、原始转写和报告文本，不包含其他用户信息。</p><small v-if="exported"><Check :size="12" /> 演示文本已导出</small></div><button class="button button--secondary button--small" @click="exportText"><ArrowDownToLine :size="15" /> 导出文本</button></div>
        <div class="data-action danger-zone"><span class="data-action__icon"><Trash2 :size="20" /></span><div><h3>删除账号</h3><p>进入可追踪的删除流程，清除个人资料、练习文本与录音。</p><small v-if="accountDeleteRequested" class="delete-requested"><Check :size="13" /> 演示删除申请已记录，未提交服务器。</small></div><button class="button button--danger button--small" @click="deleteAccountOpen = true">申请删除</button></div>
        <button class="logout-link" @click="logout"><LogOut :size="15" /> 退出当前演示账号</button>
      </details>
    </section>

    <section class="feedback-section profile-section">
      <div class="section-title"><p class="eyebrow">HELP & FEEDBACK</p><h2>帮助与反馈</h2><p>当前为前端演示，反馈仅保存在本机浏览器，尚未发送到服务器。</p></div>
      <form class="feedback-form" @submit.prevent="submitFeedback">
        <div class="feedback-form__row"><label><span>反馈类型</span><div class="field-select"><select v-model="feedbackType"><option value="system_error">系统错误</option><option value="suggestion">优化建议</option><option value="other">其他</option></select><ChevronDown :size="15" /></div></label><label><span>联系方式（可选）</span><input v-model="feedbackContact" type="text" placeholder="邮箱或其他联系方式" /></label></div>
        <label class="feedback-description"><span>问题或建议描述（必填）</span><textarea v-model="feedbackDescription" required rows="4" placeholder="请描述你遇到的问题、发生步骤或希望改进的地方…" /></label>
        <div class="feedback-meta"><span>将自动附带：{{ route.fullPath }} · 当前时间</span><button class="button button--primary" type="submit">保存到本机</button></div>
        <p v-if="feedbackSaved" class="feedback-saved" role="status"><Check :size="14" /> 已记录 · 演示；没有发送到服务器。</p>
      </form>
      <div class="feedback-records"><h3>我的反馈记录 <span>{{ feedbackStore.records.length }}</span></h3><p v-if="!feedbackStore.records.length" class="feedback-empty">还没有本机反馈记录。</p><article v-for="record in feedbackStore.records" :key="record.id"><div><strong>{{ typeNames[record.type] }}</strong><time>{{ formatTime(record.createdAt) }}</time></div><p>{{ record.description }}</p><small v-if="record.contact">联系方式：{{ record.contact }} · </small><small>{{ record.path }}</small><span>{{ record.status }}</span></article></div>
    </section>

    <Teleport to="body"><div v-if="deleteRecordingOpen" class="profile-modal-backdrop"><section class="profile-modal" role="dialog" aria-modal="true" aria-labelledby="delete-recording-title"><button class="icon-button modal-close" aria-label="关闭" @click="deleteRecordingOpen = false"><X :size="18" /></button><span class="modal-warning"><Trash2 :size="23" /></span><h2 id="delete-recording-title">删除这条录音？</h2><p>音频和访问链接将失效，文本报告会保留。此操作在正式产品中不可撤销。</p><div><button class="button button--secondary" @click="deleteRecordingOpen = false">取消</button><button class="button button--danger-solid" @click="recordingDeleted = true; deleteRecordingOpen = false">确认删除录音</button></div></section></div></Teleport>
    <Teleport to="body"><div v-if="deleteAccountOpen" class="profile-modal-backdrop"><section class="profile-modal" role="dialog" aria-modal="true" aria-labelledby="delete-account-title"><button class="icon-button modal-close" aria-label="关闭" @click="deleteAccountOpen = false"><X :size="18" /></button><span class="modal-warning"><CircleAlert :size="23" /></span><h2 id="delete-account-title">申请删除账号？</h2><p>这是前端演示，不会删除真实数据。正式流程将说明保留期限、处理进度和失败重试方式。</p><label class="confirm-field">输入“删除”以确认<input v-model="deleteConfirmation" placeholder="删除" /></label><div><button class="button button--secondary" @click="deleteAccountOpen = false">取消</button><button class="button button--danger-solid" :disabled="deleteConfirmation !== '删除'" @click="accountDeleteRequested = true; deleteAccountOpen = false; deleteConfirmation = ''">提交演示申请</button></div></section></div></Teleport>
    <Teleport to="body"><div v-if="editOpen" class="profile-modal-backdrop"><section class="profile-modal" role="dialog" aria-modal="true" aria-labelledby="edit-profile-title"><button class="icon-button modal-close" aria-label="关闭" @click="editOpen = false"><X :size="18" /></button><h2 id="edit-profile-title">编辑个人资料</h2><p>昵称仅保存在本机演示账号中。</p><label class="confirm-field">昵称<input v-model="editNickname" maxlength="40" required @keyup.enter="saveNickname" /></label><div><button class="button button--secondary" @click="editOpen = false">取消</button><button class="button button--primary" :disabled="!editNickname.trim()" @click="saveNickname">保存资料</button></div></section></div></Teleport>
    <AvatarDialog :open="avatarOpen" @close="closeAvatarDialog" />
  </div>
</template>

<style scoped>
.profile-page { max-width: 1080px; display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; margin: 0 auto; }
.profile-page > * { min-width: 0; }
.profile-heading h1 { margin-top: 8px; font-size: 36px; letter-spacing: -1px; }
.profile-heading > p:last-child { margin-top: 10px; color: var(--text-soft); font-size: 14px; }
.profile-section { padding: 28px; border: 1px solid var(--line); border-radius: 17px; background: var(--surface); }
.profile-card { display: grid; grid-template-columns: 1fr auto; gap: 22px; }
.identity { display: flex; align-items: center; gap: 15px; }
.identity-avatar-button { display: inline-flex; flex: 0 0 auto; padding: 0; border: 0; border-radius: 50%; background: transparent; cursor: pointer; transition: transform .18s; }
.identity-avatar-button:hover { transform: scale(1.035); }
.identity h2 { font-size: 22px; }
.identity p { margin-top: 5px; color: var(--text-soft); font-size: 13px; }
.identity div > span { display: inline-block; margin-top: 7px; color: var(--muted); font-size: 11px; }
.identity-actions { display: flex; align-items: flex-start; gap: 8px; }
.profile-stats { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4, 1fr); border: 1px solid var(--line); border-radius: 12px; background: var(--canvas); }
.profile-stats article { padding: 18px; }
.profile-stats article + article { border-left: 1px solid var(--line); }
.profile-stats span { display: block; color: var(--muted); font-size: 11px; }
.profile-stats strong { display: block; margin-top: 8px; font-size: 18px; }
.profile-stats strong small { margin-left: 4px; color: var(--text-soft); font-size: 11px; font-weight: 500; }
.demo-caption { grid-column: 1 / -1; color: var(--muted); font-size: 11px; }
.recent-report { grid-column: 1 / -1; display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; padding: 16px; border-radius: 11px; background: var(--mint-soft); }
.recent-report > span:first-child { display: inline-flex; padding: 9px; border-radius: 8px; color: var(--forest); background: var(--mint); }
.recent-report small { color: var(--muted); font-size: 10px; }
.recent-report strong { display: block; margin-top: 4px; font-size: 13px; }
.recent-report p { margin-top: 4px; color: var(--text-soft); font-size: 11px; }
.recent-report > span:last-child { color: var(--forest); font-size: 11px; font-weight: 650; }
.section-title { margin-bottom: 22px; }
.section-title h2 { margin-top: 6px; font-size: 21px; }
.section-title > p:last-child { margin-top: 7px; color: var(--muted); font-size: 13px; }
.settings-group { padding: 0 0 22px; }
.settings-group + .settings-group { padding-top: 22px; border-top: 1px solid var(--line); }
.settings-group summary { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; cursor: pointer; list-style: none; }
.settings-group summary::-webkit-details-marker { display: none; }
.settings-group summary > span { display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 650; }
.form-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px; }
.form-heading p { color: var(--muted); font-size: 12px; }
.saved-badge { display: inline-flex; align-items: center; gap: 4px; color: var(--success); font-size: 11px; }
.form-grid, .feedback-form__row { display: grid; grid-template-columns: 1fr 1fr; gap: 17px; }
.form-grid label > span, .feedback-form label > span { display: block; margin-bottom: 7px; color: var(--text-soft); font-size: 12px; }
.form-grid label > small { display: block; margin-top: 5px; color: var(--muted); font-size: 10px; }
.form-grid input, .field-select select, .feedback-form input, .feedback-form textarea { width: 100%; box-sizing: border-box; border: 1px solid var(--line); border-radius: 8px; outline: none; color: var(--ink); background: var(--surface); font-size: 13px; }
.form-grid input, .field-select select, .feedback-form input { height: 43px; padding: 0 12px; }
.field-select { position: relative; display: flex; align-items: center; }
.field-select select { appearance: none; padding-right: 32px; }
.field-select > svg { position: absolute; right: 11px; color: var(--muted); pointer-events: none; }
.field-select--small { width: 190px; }
.toggle-list { display: grid; gap: 16px; margin-top: 22px; }
.toggle-row { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.toggle-row strong { display: block; font-size: 13px; }
.toggle-row small { display: block; margin-top: 4px; color: var(--muted); font-size: 11px; }
.toggle-row input { width: 35px; height: 20px; accent-color: var(--forest); }
.form-actions { display: flex; justify-content: flex-end; margin-top: 22px; }
.privacy-summary { position: relative; display: flex; gap: 12px; padding: 18px; border-radius: 11px; color: var(--forest); background: var(--mint-soft); }
.privacy-summary > svg { flex: 0 0 auto; }
.privacy-summary h3 { font-size: 13px; }
.privacy-summary p { margin-top: 6px; color: var(--text-soft); font-size: 12px; line-height: 1.8; }
.private-badge { position: absolute; top: 14px; right: 14px; display: inline-flex; align-items: center; gap: 4px; color: var(--success); font-size: 10px; }
.privacy-row { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 22px; }
.privacy-row h3, .data-action h3 { font-size: 13px; }
.privacy-row p, .data-action p { margin-top: 5px; color: var(--muted); font-size: 11px; line-height: 1.7; }
.recording-row, .deleted-state { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; margin-top: 16px; padding: 15px; border: 1px solid var(--line); border-radius: 10px; }
.recording-row > span { display: inline-flex; padding: 9px; border-radius: 8px; color: var(--forest); background: var(--mint); }
.recording-row strong, .deleted-state strong { display: block; font-size: 12px; }
.recording-row p, .deleted-state p { margin-top: 4px; color: var(--muted); font-size: 10px; }
.deleted-state { color: var(--success); background: var(--mint-soft); }
.data-action { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; margin-top: 22px; padding-top: 22px; border-top: 1px solid var(--line); }
.data-action__icon { display: inline-flex; padding: 10px; border-radius: 9px; color: var(--forest); background: var(--canvas); }
.data-action small { display: flex; align-items: center; gap: 4px; margin-top: 7px; color: var(--success); font-size: 10px; }
.danger-zone .data-action__icon { color: var(--danger); background: #fff0eb; }
.logout-link { display: inline-flex; align-items: center; gap: 6px; margin-top: 24px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: 12px; cursor: pointer; }
.feedback-form { display: grid; gap: 18px; }
.feedback-description textarea { padding: 12px; resize: vertical; line-height: 1.7; }
.feedback-meta { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.feedback-meta > span { color: var(--muted); font-size: 11px; }
.feedback-saved { display: flex; align-items: center; gap: 5px; color: var(--success); font-size: 12px; }
.feedback-records { margin-top: 26px; }
.feedback-records > h3 { font-size: 14px; }
.feedback-records > h3 span { margin-left: 5px; color: var(--muted); font-size: 11px; }
.feedback-empty { margin-top: 13px; color: var(--muted); font-size: 12px; }
.feedback-records article { margin-top: 13px; padding: 15px; border: 1px solid var(--line); border-radius: 10px; background: var(--canvas); }
.feedback-records article > div { display: flex; align-items: center; justify-content: space-between; }
.feedback-records strong { font-size: 12px; }
.feedback-records time { color: var(--muted); font-size: 10px; }
.feedback-records article p { margin-top: 8px; color: var(--text-soft); font-size: 12px; line-height: 1.7; }
.feedback-records article small { display: inline-block; margin-top: 8px; color: var(--muted); font-size: 10px; }
.feedback-records article > span { display: inline-block; margin-left: 10px; color: var(--success); font-size: 10px; }
.profile-modal-backdrop { position: fixed; inset: 0; z-index: 100; display: flex; align-items: center; justify-content: center; padding: 20px; background: rgba(42,38,34,.42); backdrop-filter: blur(4px); }
.profile-modal { position: relative; width: min(100%, 440px); padding: 31px; border-radius: 17px; background: var(--surface); text-align: center; }
.modal-close { position: absolute; top: 10px; right: 10px; }
.modal-warning { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: #fff0eb; }
.profile-modal h2 { margin-top: 16px; font-size: 20px; }
.profile-modal > p { margin-top: 9px; color: var(--text-soft); font-size: 12px; line-height: 1.8; }
.profile-modal > div:last-child { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 23px; }
.confirm-field { display: block; margin-top: 18px; color: var(--text-soft); font-size: 12px; text-align: left; }
.confirm-field input { width: 100%; margin-top: 7px; padding: 11px; box-sizing: border-box; border: 1px solid var(--line); border-radius: 8px; outline: 0; }
@media (max-width: 760px) { .profile-stats { grid-template-columns: 1fr 1fr; } .profile-stats article + article { border-left: 0; } .profile-stats article:nth-child(even) { border-left: 1px solid var(--line); } .profile-stats article:nth-child(n+3) { border-top: 1px solid var(--line); } }
@media (max-width: 560px) { .profile-section { padding: 22px 17px; } .profile-card { grid-template-columns: 1fr; } .identity-actions { flex-wrap: wrap; } .form-grid, .feedback-form__row { grid-template-columns: 1fr; } .recent-report { grid-template-columns: auto 1fr; } .recent-report > span:last-child { grid-column: 2; } .privacy-row { align-items: flex-start; flex-direction: column; } .field-select--small { width: 100%; } .data-action { grid-template-columns: auto 1fr; } .data-action > button { grid-column: 1 / -1; width: 100%; } .feedback-meta { align-items: stretch; flex-direction: column; } }
</style>
