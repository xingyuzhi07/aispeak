import { createWebHashHistory, createRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { usePracticeStore } from '../stores/practice'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/login', component: () => import('../views/LoginView.vue'), meta: { bare: true, title: '注册 / 登录' } },
    { path: '/', component: () => import('../views/LandingView.vue'), meta: { bare: true, title: 'AI 口语陪练与提分助手' } },
    { path: '/questions', component: () => import('../views/QuestionsView.vue'), meta: { requiresAuth: true, title: '学习空间' } },
    { path: '/device-check', component: () => import('../views/DeviceCheckView.vue'), meta: { requiresAuth: true, title: '设备检测' } },
    { path: '/practice/:sessionId', component: () => import('../views/PracticeView.vue'), meta: { focused: true, requiresAuth: true, title: '专注练习' } },
    { path: '/analysis/:sessionId', component: () => import('../views/AnalysisView.vue'), meta: { focused: true, requiresAuth: true, title: '分析作答' } },
    { path: '/report/:reportId', component: () => import('../views/ReportView.vue'), meta: { requiresAuth: true, title: '练习报告' } },
    { path: '/history', component: () => import('../views/HistoryView.vue'), meta: { requiresAuth: true, title: '练习复盘' } },
    { path: '/profile', component: () => import('../views/ProfileView.vue'), meta: { requiresAuth: true, title: '个人中心' } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

function redirectTarget(value: unknown) {
  return typeof value === 'string' && value.startsWith('/') ? value : '/questions'
}

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.initialize()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.path === '/practice/new' && !usePracticeStore().deviceReady) {
    return { path: '/device-check' }
  }
  if (to.path === '/login' && auth.isLoggedIn) {
    return redirectTarget(to.query.redirect)
  }
  return true
})

router.afterEach((to) => {
  document.title = `${String(to.meta.title ?? '口语练习')} · AISpeak爱说`
})

export { redirectTarget }
export default router
