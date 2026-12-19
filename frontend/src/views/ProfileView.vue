<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDownToLine, Check, ChevronDown, CircleAlert, FileAudio, FileText, Globe2, ImagePlus, LoaderCircle, LockKeyhole, LogOut, Pencil, ShieldCheck, Trash2 } from '@lucide/vue'
import { transcript } from '../data/mock'
import { useAuthStore } from '../stores/auth'
import { useActivityStore } from '../stores/activity'
import { useFeedbackStore } from '../stores/feedback'
import { useProfileStore, type ProfileSettings } from '../stores/profile'
import { fetchReports, getReport, type PracticeReport, type PracticeReportListItem } from '../api/practice'
import { deleteAccount } from '../api/me'
import { buildPracticeExportText } from '../lib/exportText'
import type { FeedbackType } from '../types'
import BaseModal from '../components/BaseModal.vue'
import PracticeHeatmap from '../components/PracticeHeatmap.vue'
import FavoriteCollection from '../components/FavoriteCollection.vue'
import UserAvatar from '../components/UserAvatar.vue'
import AvatarDialog from '../components/AvatarDialog.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const activity = useActivityStore()
const feedbackStore = useFeedbackStore()
const profileStore = useProfileStore()
const form = ref<ProfileSettings>({ ...profileStore.settings })
const saved = ref(false)
const profileError = ref('')
let savedTimer: ReturnType<typeof setTimeout> | undefined
const exported = ref(false)
const exporting = ref(false)
const exportError = ref('')
const exportSummary = ref('')
const recordingDeleted = ref(false)
const deleteRecordingOpen = ref(false)
const deleteAccountOpen = ref(false)
const deleteConfirmation = ref('')
const accountDeleteRequested = ref(false)
const accountDeleting = ref(false)
const accountDeleteError = ref('')
const realDeletePhrase = 'DELETE_MY_ACCOUNT'
const editOpen = ref(false)
const editNickname = ref('')
const editError = ref('')
const avatarOpen = ref(false)
const avatarTrigger = ref<HTMLElement | null>(null)
const identityAvatarButton = ref<HTMLButtonElement | null>(null)
const feedbackType = ref<FeedbackType>('suggestion')
const feedbackDescription = ref('')
const feedbackContact = ref('')
const feedbackSaved = ref(false)
const feedbackError = ref('')
const typeNames: Record<FeedbackType, string> = { system_error: '系统错误', suggestion: '优化建议', other: '其他' }

const maskedEmail = computed(() => {
  const email = auth.user?.email ?? 'demo@aispeak.cn'
  const [name, domain] = email.split('@')
  return `${name.slice(0, 1)}***@${domain}`
})
const canConfirmDelete = computed(() => auth.isRealSession
  ? deleteConfirmation.value.trim() === realDeletePhrase
  : deleteConfirmation.value.trim() === '删除')
const totalTime = computed(() => formatMinutes(activity.totalMinutes))
watch(() => profileStore.settings, (value) => { form.value = { ...value } })
watch(() => route.query.avatar, (value) => {
  if (value !== '1') return
  avatarOpen.value = true
  void nextTick(() => { avatarTrigger.value = identityAvatarButton.value })
  const query = { ...route.query }
  delete query.avatar
  void router.replace({ path: route.path, query })
}, { immediate: true })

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
  editError.value = ''
  editOpen.value = true
}
function saveNickname() {
  const next = editNickname.value.trim()
  if (!next) return
  editError.value = ''
  try {
    auth.updateProfile(next)
    editOpen.value = false
  } catch (error) {
    editError.value = error instanceof Error && error.message ? error.message : '昵称保存失败，请重试。'
  }
}
function logout() {
  auth.logout()
  void router.push('/')
}
function saveProfile() {
  profileError.value = ''
  try {
    profileStore.updateSettings({ ...form.value })
    form.value = { ...profileStore.settings }
    saved.value = true
    if (savedTimer) clearTimeout(savedTimer)
    savedTimer = setTimeout(() => { saved.value = false }, 2200)
  } catch (error) {
    saved.value = false
    profileError.value = error instanceof Error && error.message ? error.message : '设置保存失败，请重试。'
  }
}
function downloadText(content: string, filename: string) {
  const url = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}
async function exportText() {
  if (exporting.value) return
  exported.value = false
  exportError.value = ''
  exportSummary.value = ''
  if (!auth.isRealSession) {
    const content = `AISpeak爱说 · 练习文本导出（本地演示）\n\n题目：Describe a skill you learned from someone\n考试：IELTS Part 2\n日期：2026-12-15\n\n原始转写：\n${transcript}\n\nAI 练习反馈，非官方成绩。`
    downloadText(content, 'AISpeak爱说-演示文本.txt')
    exported.value = true
    exportSummary.value = '演示文本已导出（本地演示示例，不是真实练习报告）。'
    return
  }
  exporting.value = true
  try {
    const all: PracticeReportListItem[] = []
    let cursor: string | undefined
    let pages = 0
    do {
      const page = await fetchReports(cursor)
      all.push(...page.reports)
      cursor = page.next_cursor ?? undefined
      pages += 1
    } while (cursor && pages < 50)
    if (!all.length) {
      exportSummary.value = '还没有可导出的真实练习报告。'
      return
    }
    const details: PracticeReport[] = []
    for (const item of all) details.push(await getReport(item.id))
    downloadText(buildPracticeExportText(details), 'AISpeak爱说-练习文本导出.txt')
    exported.value = true
    exportSummary.value = `已导出 ${details.length} 份真实报告文本（仅包含你的练习数据）。`
  } catch (error) {
    exportError.value = error instanceof Error && error.message ? `导出失败：${error.message}` : '导出失败，请稍后重试。'
  } finally {
    exporting.value = false
  }
}
function submitFeedback() {
  feedbackError.value = ''
  feedbackSaved.value = false
  try {
    feedbackStore.submitFeedback({ type: feedbackType.value, description: feedbackDescription.value, contact: feedbackContact.value, path: route.fullPath })
    feedbackDescription.value = ''
    feedbackContact.value = ''
    feedbackSaved.value = true
  } catch (error) {
    feedbackError.value = error instanceof Error && error.message ? error.message : '反馈保存失败，请重试。'
  }
}
function openDeleteAccount() {
  deleteConfirmation.value = ''
  accountDeleteError.value = ''
  deleteAccountOpen.value = true
}
function closeDeleteAccount() {
  if (accountDeleting.value) return
  deleteAccountOpen.value = false
}
async function submitDeleteAccount() {
  if (!canConfirmDelete.value || accountDeleting.value) return
  if (!auth.isRealSession) {
    accountDeleteRequested.value = true
    deleteAccountOpen.value = false
    deleteConfirmation.value = ''
    return
  }
  accountDeleting.value = true
  accountDeleteError.value = ''
  try {
    await deleteAccount()
    accountDeleteOpenSuccess()
  } catch (error) {
    accountDeleteError.value = error instanceof Error && error.message ? error.message : '账号删除失败，请稍后重试；你的账号尚未被删除。'
    accountDeleting.value = false
  }
}
function accountDeleteOpenSuccess() {
  accountDeleting.value = false
  deleteAccountOpen.value = false
  deleteConfirmation.value = ''
  auth.logout()
  void router.push({ path: '/login', query: { notice: 'deleted' } })
}
onUnmounted(() => { if (savedTimer) clearTimeout(savedTimer) })
</script>

<template>
  <div class="profile-page page-enter">
    <section class="profile-heading"><p class="eyebrow">PERSONAL CENTER</p><h1>个人中心</h1><p>管理你的练习节奏、收藏、偏好与本机演示数据。</p></section>

    <section class="profile-card profile-section">
      <div class="identity"><button ref="identityAvatarButton" type="button" class="identity-avatar-button" aria-label="查看或更换头像" @click="openAvatarDialog"><UserAvatar :size="76" /></button><div><h2>{{ auth.user?.nickname }}</h2><p>{{ maskedEmail }}</p><span>{{ auth.isRealSession ? 'Supabase 云端账号' : '前端演示账号 · 非云端登录' }}</span></div></div>
      <div class="identity-actions"><button type="button" class="button button--secondary button--small" @click="openAvatarDialog"><ImagePlus :size="14" /> 更换头像</button><button type="button" class="button button--secondary button--small" @click="openEditor"><Pencil :size="14" /> 编辑资料</button><button type="button" class="button button--secondary button--small" @click="logout"><LogOut :size="14" /> 退出登录</button></div>
      <div class="profile-stats"><article><span>累计练习天数</span><strong>{{ activity.practicedDays }}<small>天</small></strong></article><article><span>累计有效时长</span><strong>{{ totalTime }}</strong></article><article><span>累计完成次数</span><strong>{{ activity.totalCompleted }}<small>次</small></strong></article><article><span>当前备考目标</span><strong>{{ profileStore.settings.exam === 'TOEFL 2026' ? 'TOEFL' : profileStore.settings.exam }} · {{ profileStore.settings.target }}</strong></article></div>
      <p class="demo-caption">活动统计与备考目标保存在本机（按当前登录邮箱隔离，不云同步）；真实练习报告以服务端为准。</p>
      <RouterLink v-if="auth.isRealSession" to="/history" class="recent-report"><span><FileText :size="18" /></span><div><small>真实练习记录</small><strong>查看真实报告与录音管理</strong><p>进入练习复盘查看真实报告、发起复练或删除私人录音。</p></div><span>前往练习复盘 →</span></RouterLink>
      <RouterLink v-else to="/report/demo-report" class="recent-report"><span><FileText :size="18" /></span><div><small>最近完成 · 演示报告</small><strong>Describe a skill you learned from someone</strong><p>本题流利度与连贯性练习估计 6.0</p></div><span>查看报告 →</span></RouterLink>
    </section>

    <PracticeHeatmap />
    <FavoriteCollection />

    <section class="settings-section profile-section">
      <div class="section-title"><p class="eyebrow">SYSTEM SETTINGS</p><h2>系统设置</h2><p>备考目标、偏好、隐私与数据统一在这里管理；本页设置只保存在当前浏览器。</p></div>
      <details open class="settings-group">
        <summary><span><Globe2 :size="18" /> 备考目标与偏好</span><ChevronDown :size="17" /></summary>
        <form @submit.prevent="saveProfile">
          <div class="form-heading"><p>用于推荐任务，不会改变题目的正式规则；按当前邮箱保存在本机，不云同步。</p><span v-if="saved" class="saved-badge" role="status"><Check :size="14" /> 已保存到本机</span></div>
          <p v-if="profileError" class="profile-error" role="alert"><CircleAlert :size="14" /> {{ profileError }}</p>
          <p v-if="profileStore.storageWarning" class="profile-warning" role="status">{{ profileStore.storageWarning }}</p>
          <div class="form-grid">
            <label><span>备考考试</span><div class="field-select"><select v-model="form.exam"><option>IELTS</option><option>TOEFL 2026</option></select><ChevronDown :size="15" /></div></label>
            <label><span>目标练习等级</span><div class="field-select"><select v-model="form.target"><option>6.5</option><option>7.0</option><option>7.5</option><option>8.0</option></select><ChevronDown :size="15" /></div><small>这是学习目标，不是 AI 预测成绩</small></label>
            <label><span>预计考试日期</span><input v-model="form.date" type="date" /></label>
            <label><span>反馈语言</span><div class="field-select"><select v-model="form.language"><option>中文反馈 + 英文示例</option><option>全英文反馈</option><option>全中文反馈</option></select><ChevronDown :size="15" /></div></label>
            <label><span>题目音频</span><div class="field-select"><select v-model="form.playback"><option>自动播放考官问题</option><option>手动播放考官问题</option></select><ChevronDown :size="15" /></div></label>
          </div>
          <div class="toggle-list">
            <label class="toggle-row"><span><strong>计时结束提醒</strong><small>偏好仅保存本机；界面同时使用文字与视觉提示，不仅依赖颜色或动画</small></span><input v-model="form.reminders" type="checkbox" role="switch" /></label>
            <label class="toggle-row"><span><strong>减少动态效果</strong><small>仅保存偏好；页面动画始终跟随系统 prefers-reduced-motion 设置</small></span><input v-model="form.reducedMotion" type="checkbox" role="switch" /></label>
          </div>
          <div class="form-actions"><button type="submit" class="button button--primary">保存设置 <Check :size="16" /></button></div>
        </form>
      </details>

      <details open class="settings-group">
        <summary><span><ShieldCheck :size="18" /> 隐私与数据</span><ChevronDown :size="17" /></summary>
        <div class="privacy-summary"><ShieldCheck :size="23" /><div><h3>你的练习数据由你掌控</h3><p>{{ auth.isRealSession ? '录音仅用于提供练习、转写与反馈，默认保留 30 天，可提前删除。第三方处理包括 Supabase（认证与私有存储）、MOSS（实时语音）、DeepSeek（分析反馈）与嵌入检索服务；不用于捆绑营销。' : '录音仅用于提供练习、转写与反馈，默认保留 30 天并支持提前删除。当前为本地演示/未连接真实服务，不代表已上传；真实服务使用 Supabase 私有存储与后端代理的第三方模型。' }}</p></div><span class="private-badge"><LockKeyhole :size="13" /> {{ auth.isRealSession ? '私有存储' : '本地演示' }}</span></div>
        <div class="privacy-row"><div><h3>录音保留偏好</h3><p>真实服务当前固定默认保留 30 天并支持提前删除；此处偏好只保存在本机，不会改变服务端保留策略。</p></div><div class="field-select field-select--small"><select v-model="form.retention" aria-label="录音保留时间"><option>30 天</option><option>7 天</option><option>练习完成后立即删除</option></select><ChevronDown :size="14" /></div></div>
        <div v-if="!auth.isRealSession && !recordingDeleted" class="recording-row"><span><FileAudio :size="19" /></span><div><strong>Describe a skill you learned from someone</strong><p>今天 14:32 · 2 分钟 · 预计 2027-01-14 删除 · 本地演示</p></div><button type="button" class="icon-button" aria-label="删除这条演示录音" @click="deleteRecordingOpen = true"><Trash2 :size="16" /></button></div>
        <div v-else-if="!auth.isRealSession" class="deleted-state"><Check :size="17" /><div><strong>演示录音已删除</strong><p>对应的演示音频访问链接已失效；文本报告继续保留。</p></div></div>
        <div v-else class="recording-row"><span><FileAudio :size="19" /></span><div><strong>管理真实练习录音</strong><p>在报告或练习复盘中查看并提前删除私人录音；删除后音频与访问链接失效，文本报告保留。</p></div><RouterLink to="/history" class="button button--secondary button--small">去练习复盘</RouterLink></div>
        <div class="data-action">
          <span class="data-action__icon"><FileText :size="20" /></span>
          <div>
            <h3>导出我的文本数据</h3>
            <p>{{ auth.isRealSession ? '下载你全部真实报告的题目、转写、反馈与教学依据文本，不包含其他用户信息。' : '下载本地演示示例文本；离线演示不包含真实练习报告。' }}</p>
            <small v-if="exported" role="status"><Check :size="12" /> {{ exportSummary || '导出完成' }}</small>
            <small v-if="exportSummary && !exported" role="status">{{ exportSummary }}</small>
            <small v-if="exportError" class="inline-error-text" role="alert">{{ exportError }}</small>
          </div>
          <button type="button" class="button button--secondary button--small" :disabled="exporting" @click="exportText"><LoaderCircle v-if="exporting" :size="15" class="spin" /><ArrowDownToLine v-else :size="15" /> {{ exporting ? '正在整理…' : auth.isRealSession ? '导出真实文本' : '导出演示文本' }}</button>
        </div>
        <div class="data-action danger-zone">
          <span class="data-action__icon"><Trash2 :size="20" /></span>
          <div>
            <h3>删除账号</h3>
            <p>{{ auth.isRealSession ? '永久删除真实账号、私人录音、练习会话、报告与反馈；删除审计记录保留且不可恢复。' : '进入可追踪的演示删除流程；当前不会删除任何真实数据或服务器记录。' }}</p>
            <small v-if="accountDeleteRequested" class="delete-requested" role="status"><Check :size="13" /> 演示删除申请已记录，未提交服务器。</small>
          </div>
          <button type="button" class="button button--danger button--small" @click="openDeleteAccount">{{ auth.isRealSession ? '删除真实账号' : '申请删除' }}</button>
        </div>
        <button type="button" class="logout-link" @click="logout"><LogOut :size="15" /> {{ auth.isRealSession ? '退出登录' : '退出当前演示账号' }}</button>
      </details>
    </section>

    <section class="feedback-section profile-section">
      <div class="section-title"><p class="eyebrow">HELP &amp; FEEDBACK</p><h2>帮助与反馈</h2><p>{{ auth.isRealSession ? '本机帮助反馈仅保存在当前浏览器（按登录邮箱隔离），不会发送服务器；报告评分请使用报告页的真实评价接口。' : '当前为前端演示，反馈仅保存在本机浏览器，尚未发送到服务器。' }}</p></div>
      <form class="feedback-form" @submit.prevent="submitFeedback">
        <div class="feedback-form__row"><label><span>反馈类型</span><div class="field-select"><select v-model="feedbackType"><option value="system_error">系统错误</option><option value="suggestion">优化建议</option><option value="other">其他</option></select><ChevronDown :size="15" /></div></label><label><span>联系方式（可选）</span><input v-model="feedbackContact" type="text" placeholder="邮箱或其他联系方式" /></label></div>
        <label class="feedback-description"><span>问题或建议描述（必填）</span><textarea v-model="feedbackDescription" required rows="4" placeholder="请描述你遇到的问题、发生步骤或希望改进的地方…" /></label>
        <div class="feedback-meta"><span>将自动附带：{{ route.fullPath }} · 当前时间</span><button class="button button--primary" type="submit">保存到本机</button></div>
        <p v-if="feedbackSaved" class="feedback-saved" role="status"><Check :size="14" /> 已记录 · 演示；仅保存在本机，没有发送到服务器。</p>
        <p v-if="feedbackError" class="profile-error" role="alert"><CircleAlert :size="14" /> {{ feedbackError }}</p>
        <p v-if="feedbackStore.storageWarning" class="profile-warning" role="status">{{ feedbackStore.storageWarning }}</p>
      </form>
      <div class="feedback-records"><h3>我的反馈记录 <span>{{ feedbackStore.records.length }}</span></h3><p v-if="!feedbackStore.records.length" class="feedback-empty">还没有本机反馈记录。</p><article v-for="record in feedbackStore.records" :key="record.id"><div><strong>{{ typeNames[record.type] }}</strong><time>{{ formatTime(record.createdAt) }}</time></div><p>{{ record.description }}</p><small v-if="record.contact">联系方式：{{ record.contact }} · </small><small>{{ record.path }}</small><span>{{ record.status }}</span></article></div>
    </section>

    <BaseModal :open="deleteRecordingOpen" labelledby="delete-recording-title" describedby="delete-recording-desc" size="sm" close-label="关闭" @close="deleteRecordingOpen = false">
      <div class="profile-modal">
        <span class="modal-warning"><Trash2 :size="23" /></span>
        <h2 id="delete-recording-title">删除这条演示录音？</h2>
        <p id="delete-recording-desc">这是本地演示录音，不会删除服务器数据；正式产品中删除后音频与访问链接将失效，文本报告保留且不可恢复。</p>
        <div class="modal-actions"><button type="button" class="button button--secondary" data-autofocus @click="deleteRecordingOpen = false">取消</button><button type="button" class="button button--danger-solid" @click="recordingDeleted = true; deleteRecordingOpen = false">确认删除演示录音</button></div>
      </div>
    </BaseModal>

    <BaseModal :open="deleteAccountOpen" labelledby="delete-account-title" describedby="delete-account-desc" size="sm" close-label="关闭" @close="closeDeleteAccount">
      <div class="profile-modal">
        <span class="modal-warning"><CircleAlert :size="23" /></span>
        <h2 id="delete-account-title">{{ auth.isRealSession ? '删除真实账号与全部练习数据？' : '申请删除账号？' }}</h2>
        <p id="delete-account-desc">{{ auth.isRealSession ? '此操作不可恢复：将先写删除审计，再删除你的全部私人录音、账号及关联资料、会话、转写、报告与反馈；删除后旧登录令牌立即失效。审计记录保留。' : '这是前端演示，不会删除真实数据。正式流程会说明保留期限、处理进度和失败重试方式。' }}</p>
        <label class="confirm-field">{{ auth.isRealSession ? `输入 ${realDeletePhrase} 以确认` : '输入“删除”以确认' }}<input v-model="deleteConfirmation" autocomplete="off" :placeholder="auth.isRealSession ? realDeletePhrase : '删除'" :disabled="accountDeleting" /></label>
        <p v-if="accountDeleteError" class="profile-error" role="alert"><CircleAlert :size="14" /> {{ accountDeleteError }}</p>
        <div class="modal-actions">
          <button type="button" class="button button--secondary" data-autofocus :disabled="accountDeleting" @click="closeDeleteAccount">取消</button>
          <button type="button" class="button button--danger-solid" :disabled="!canConfirmDelete || accountDeleting" @click="submitDeleteAccount"><LoaderCircle v-if="accountDeleting" :size="15" class="spin" />{{ accountDeleting ? '正在删除账号…' : auth.isRealSession ? (accountDeleteError ? '重试删除账号' : '确认删除账号') : '提交演示申请' }}</button>
        </div>
      </div>
    </BaseModal>

    <BaseModal :open="editOpen" labelledby="edit-profile-title" describedby="edit-profile-desc" size="sm" close-label="关闭" @close="editOpen = false">
      <div class="profile-modal edit-modal">
        <h2 id="edit-profile-title">编辑个人资料</h2>
        <p id="edit-profile-desc">昵称保存在当前账号资料中；本地演示数据不会同步到云端。</p>
        <label class="confirm-field">昵称<input v-model="editNickname" maxlength="40" required :disabled="false" @keyup.enter="saveNickname" /></label>
        <p v-if="editError" class="profile-error" role="alert"><CircleAlert :size="14" /> {{ editError }}</p>
        <div class="modal-actions"><button type="button" class="button button--secondary" data-autofocus @click="editOpen = false">取消</button><button type="button" class="button button--primary" :disabled="!editNickname.trim()" @click="saveNickname">保存资料</button></div>
      </div>
    </BaseModal>

    <AvatarDialog :open="avatarOpen" @close="closeAvatarDialog" />
  </div>
</template>

<style scoped>
.profile-page { max-width: 1080px; display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; margin: 0 auto; }
.profile-page > * { min-width: 0; }
.profile-heading h1 { margin-top: 8px; font-size: 36px; letter-spacing: -1px; }
.profile-heading > p:last-child { margin-top: 10px; color: var(--text-soft); font-size: var(--text-md); }
.profile-section { padding: 28px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--surface); }
.profile-card { display: grid; grid-template-columns: 1fr auto; gap: 22px; }
.identity { display: flex; align-items: center; gap: 15px; }
.identity-avatar-button { display: inline-flex; flex: 0 0 auto; padding: 0; border: 0; border-radius: 50%; background: transparent; cursor: pointer; transition: transform var(--transition-fast); }
.identity-avatar-button:hover { transform: scale(1.035); }
.identity h2 { font-size: 22px; }
.identity p { margin-top: 5px; color: var(--text-soft); font-size: var(--text-sm); }
.identity div > span { display: inline-block; margin-top: 7px; color: var(--muted); font-size: var(--text-2xs); }
.identity-actions { display: flex; align-items: flex-start; flex-wrap: wrap; gap: 8px; }
.profile-stats { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4, 1fr); border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--canvas); }
.profile-stats article { padding: 18px; }
.profile-stats article + article { border-left: 1px solid var(--line); }
.profile-stats span { display: block; color: var(--muted); font-size: var(--text-2xs); }
.profile-stats strong { display: block; margin-top: 8px; font-size: 18px; }
.profile-stats strong small { margin-left: 4px; color: var(--text-soft); font-size: var(--text-2xs); font-weight: 500; }
.demo-caption { grid-column: 1 / -1; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.recent-report { grid-column: 1 / -1; display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; padding: 16px; border-radius: var(--radius-xl); background: var(--mint-soft); }
.recent-report > span:first-child { display: inline-flex; padding: 9px; border-radius: var(--radius-md); color: var(--forest); background: var(--mint); }
.recent-report small { color: var(--muted); font-size: var(--text-2xs); }
.recent-report strong { display: block; margin-top: 4px; font-size: var(--text-sm); }
.recent-report p { margin-top: 4px; color: var(--text-soft); font-size: var(--text-2xs); line-height: 1.6; }
.recent-report > span:last-child { color: var(--forest); font-size: var(--text-2xs); font-weight: 650; white-space: nowrap; }
.section-title { margin-bottom: 22px; }
.section-title h2 { margin-top: 6px; font-size: 21px; }
.section-title > p:last-child { margin-top: 7px; color: var(--muted); font-size: var(--text-sm); line-height: 1.7; }
.settings-group { padding: 0 0 22px; }
.settings-group + .settings-group { padding-top: 22px; border-top: 1px solid var(--line); }
.settings-group summary { display: flex; align-items: center; justify-content: space-between; min-height: 44px; margin-bottom: 14px; cursor: pointer; list-style: none; }
.settings-group summary::-webkit-details-marker { display: none; }
.settings-group summary > span { display: flex; align-items: center; gap: 8px; font-size: var(--text-lg); font-weight: 650; }
.form-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
.form-heading p { color: var(--muted); font-size: var(--text-xs); line-height: 1.6; }
.saved-badge { display: inline-flex; align-items: center; gap: 4px; color: var(--success); font-size: var(--text-xs); white-space: nowrap; }
.profile-error { display: flex; align-items: flex-start; gap: 6px; margin-bottom: 14px; padding: 10px 12px; border-radius: var(--radius-md); color: var(--danger); background: var(--danger-soft); font-size: var(--text-xs); line-height: 1.65; }
.profile-warning { margin-bottom: 14px; padding: 10px 12px; border-radius: var(--radius-md); color: var(--warning); background: var(--warning-soft); font-size: var(--text-xs); line-height: 1.65; }
.form-grid, .feedback-form__row { display: grid; grid-template-columns: 1fr 1fr; gap: 17px; }
.form-grid label > span, .feedback-form label > span { display: block; margin-bottom: 7px; color: var(--text-soft); font-size: var(--text-xs); }
.form-grid label > small { display: block; margin-top: 5px; color: var(--muted); font-size: var(--text-2xs); }
.form-grid input, .field-select select, .feedback-form input, .feedback-form textarea { width: 100%; box-sizing: border-box; border: 1px solid var(--line); border-radius: var(--radius-md); outline: none; color: var(--ink); background: var(--surface); font-size: var(--text-sm); }
.form-grid input:focus-visible, .field-select select:focus-visible, .feedback-form input:focus-visible, .feedback-form textarea:focus-visible, .confirm-field input:focus-visible { border-color: var(--forest-light); box-shadow: 0 0 0 3px rgba(44, 107, 86, .12); }
.form-grid input, .field-select select, .feedback-form input { height: 44px; padding: 0 12px; }
.field-select { position: relative; display: flex; align-items: center; }
.field-select select { appearance: none; padding-right: 32px; }
.field-select > svg { position: absolute; right: 11px; color: var(--muted); pointer-events: none; }
.field-select--small { width: 210px; }
.toggle-list { display: grid; gap: 16px; margin-top: 22px; }
.toggle-row { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.toggle-row strong { display: block; font-size: var(--text-sm); }
.toggle-row small { display: block; margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.toggle-row input { width: 40px; height: 24px; flex: 0 0 auto; accent-color: var(--forest); }
.form-actions { display: flex; justify-content: flex-end; margin-top: 22px; }
.privacy-summary { position: relative; display: flex; gap: 12px; padding: 18px; border-radius: var(--radius-xl); color: var(--forest); background: var(--mint-soft); }
.privacy-summary > svg { flex: 0 0 auto; }
.privacy-summary h3 { font-size: var(--text-sm); }
.privacy-summary p { margin-top: 6px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; padding-right: 90px; }
.private-badge { position: absolute; top: 14px; right: 14px; display: inline-flex; align-items: center; gap: 4px; color: var(--success); font-size: var(--text-2xs); }
.privacy-row { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-top: 22px; }
.privacy-row h3, .data-action h3 { font-size: var(--text-sm); }
.privacy-row p, .data-action p { margin-top: 5px; color: var(--muted); font-size: var(--text-xs); line-height: 1.7; }
.recording-row, .deleted-state { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; margin-top: 16px; padding: 15px; border: 1px solid var(--line); border-radius: var(--radius-lg); }
.recording-row > span { display: inline-flex; padding: 9px; border-radius: var(--radius-md); color: var(--forest); background: var(--mint); }
.recording-row strong, .deleted-state strong { display: block; font-size: var(--text-xs); }
.recording-row p, .deleted-state p { margin-top: 4px; color: var(--muted); font-size: var(--text-2xs); line-height: 1.6; }
.deleted-state { color: var(--success); background: var(--mint-soft); }
.data-action { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; margin-top: 22px; padding-top: 22px; border-top: 1px solid var(--line); }
.data-action__icon { display: inline-flex; padding: 10px; border-radius: var(--radius-lg); color: var(--forest); background: var(--canvas); }
.data-action small { display: flex; align-items: flex-start; gap: 4px; margin-top: 7px; color: var(--success); font-size: var(--text-2xs); line-height: 1.6; }
.data-action small.inline-error-text { color: var(--danger); }
.danger-zone .data-action__icon { color: var(--danger); background: var(--danger-soft); }
.logout-link { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; margin-top: 18px; padding: 0; border: 0; color: var(--forest); background: transparent; font-size: var(--text-xs); cursor: pointer; }
.feedback-form { display: grid; gap: 18px; }
.feedback-description textarea { padding: 12px; resize: vertical; line-height: 1.7; }
.feedback-meta { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.feedback-meta > span { color: var(--muted); font-size: var(--text-2xs); }
.feedback-saved { display: flex; align-items: center; gap: 5px; color: var(--success); font-size: var(--text-xs); }
.feedback-records { margin-top: 26px; }
.feedback-records > h3 { font-size: var(--text-md); }
.feedback-records > h3 span { margin-left: 5px; color: var(--muted); font-size: var(--text-2xs); }
.feedback-empty { margin-top: 13px; color: var(--muted); font-size: var(--text-xs); }
.feedback-records article { margin-top: 13px; padding: 15px; border: 1px solid var(--line); border-radius: var(--radius-lg); background: var(--canvas); }
.feedback-records article > div { display: flex; align-items: center; justify-content: space-between; }
.feedback-records strong { font-size: var(--text-xs); }
.feedback-records time { color: var(--muted); font-size: var(--text-2xs); }
.feedback-records article p { margin-top: 8px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.7; overflow-wrap: anywhere; }
.feedback-records article small { display: inline-block; margin-top: 8px; color: var(--muted); font-size: var(--text-2xs); }
.feedback-records article > span { display: inline-block; margin-left: 10px; color: var(--success); font-size: var(--text-2xs); }
.profile-modal { text-align: center; }
.modal-warning { display: inline-flex; padding: 14px; border-radius: 50%; color: var(--danger); background: var(--danger-soft); }
.profile-modal h2 { margin-top: 16px; font-size: 20px; }
.profile-modal > p { margin-top: 9px; color: var(--text-soft); font-size: var(--text-xs); line-height: 1.8; }
.profile-modal > .profile-error { margin-top: 14px; text-align: left; }
.modal-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 23px; }
.edit-modal { text-align: left; }
.confirm-field { display: block; margin-top: 18px; color: var(--text-soft); font-size: var(--text-xs); text-align: left; }
.confirm-field input { width: 100%; min-height: 44px; margin-top: 7px; padding: 11px; box-sizing: border-box; border: 1px solid var(--line); border-radius: var(--radius-md); outline: 0; }
@media (max-width: 760px) {
  .profile-stats { grid-template-columns: 1fr 1fr; }
  .profile-stats article + article { border-left: 0; }
  .profile-stats article:nth-child(even) { border-left: 1px solid var(--line); }
  .profile-stats article:nth-child(n+3) { border-top: 1px solid var(--line); }
  .privacy-summary p { padding-right: 0; }
  .private-badge { position: static; margin-left: auto; align-self: flex-start; }
}
@media (max-width: 560px) {
  .profile-section { padding: 22px 17px; }
  .profile-card { grid-template-columns: 1fr; }
  .identity-actions { flex-wrap: wrap; }
  .form-grid, .feedback-form__row { grid-template-columns: 1fr; }
  .recent-report { grid-template-columns: auto 1fr; }
  .recent-report > span:last-child { grid-column: 2; }
  .privacy-row { align-items: flex-start; flex-direction: column; }
  .field-select--small { width: 100%; }
  .data-action { grid-template-columns: auto 1fr; }
  .data-action > button, .data-action > a { grid-column: 1 / -1; width: 100%; }
  .recording-row { grid-template-columns: auto 1fr; }
  .recording-row > a { grid-column: 2; justify-self: start; }
  .feedback-meta { align-items: stretch; flex-direction: column; }
  .modal-actions { grid-template-columns: 1fr; }
  .profile-heading h1 { font-size: 30px; }
}
</style>
