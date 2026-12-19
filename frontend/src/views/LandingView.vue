<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, AudioLines, BookOpen, Check, ChevronDown, Clock3, Headphones, Menu, MessageSquareText, Mic2, MonitorCheck, MousePointer2, Play, Quote, RotateCcw, ShieldCheck, Sparkles, TrendingUp, X } from '@lucide/vue'
import BrandLogo from '../components/BrandLogo.vue'
import AvatarScene from '../components/AvatarScene.vue'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const mobileMenu = ref(false)
const freeStartTarget = computed(() => auth.isLoggedIn ? '/questions' : { path: '/login', query: { mode: 'register', redirect: '/questions' } })
function goHome() {
  mobileMenu.value = false
  if (route.path === '/') window.location.reload()
  else router.push('/')
}
const openFaq = ref(0)
let observer: IntersectionObserver | undefined
const revealReady = !window.matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window
const steps = [
  { number: '01', title: '选一个现行题目', text: '按考试、题型、话题与难度找到适合自己的任务。', icon: BookOpen },
  { number: '02', title: '花 30 秒检查设备', text: '确认麦克风、扬声器、网络与录音格式再开始。', icon: MonitorCheck },
  { number: '03', title: '和虚拟考官开口说', text: '遵循真实计时与题型规则，在引导下自然表达。', icon: Mic2 },
  { number: '04', title: '看懂反馈，立即复练', text: '从原话证据到修改示例，再针对薄弱点练一次。', icon: RotateCcw },
]
const faqs = [
  { question: 'AISpeak爱说是什么？', answer: 'AISpeak爱说是面向 IELTS 与 TOEFL 考生的 AI 口语练习产品。它不只给练习估计，更会指出你的原话证据、解释问题、给出保持原意的改写，并生成一次针对复练。' },
  { question: 'AI 给出的分数等于官方成绩吗？', answer: '不等于。所有分数都明确标注为“AI 练习反馈，非官方成绩”。单题不会生成完整 IELTS 口语分或 TOEFL section band；没有声学依据时，发音维度显示未评估。' },
  { question: '现在支持哪些题型？', answer: 'IELTS 支持 Part 1–3；TOEFL 采用 2026 现行 Listen and Repeat 与 Take an Interview，不混入旧 Task 1–4。' },
  { question: '虚拟考官会不会随时打断我？', answer: '不会。IELTS Part 2 独白和 TOEFL Listen and Repeat 作答中不会插入 AI 追问。只有适合的 guided 场景才提供追问，动画状态也会明确区分“考官说话”和“正在倾听”。' },
  { question: '录音和个人数据如何保留？', answer: '本地演示不会上传你的录音或账号信息；连接真实 Supabase 服务后，录音会存入私有存储并默认保留 30 天，可在报告或练习复盘中提前删除，文本导出与账号删除入口在个人中心。' },
]
function scrollTo(id: string) {
  mobileMenu.value = false
  document.getElementById(id)?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' })
}
onMounted(() => {
  if (!revealReady) return
  observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible')
        observer?.unobserve(entry.target)
      }
    })
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' })
  document.querySelectorAll('[data-reveal]').forEach((element) => observer?.observe(element))
})
onUnmounted(() => observer?.disconnect())
</script>

<template>
  <div class="landing" :class="{ 'reveal-ready': revealReady }">
    <header class="public-header">
      <div class="public-header__inner">
        <RouterLink to="/" class="public-brand"><BrandLogo /><span>说得更自然，进步更清楚</span></RouterLink>
        <nav class="public-nav" aria-label="官网导航"><button type="button" @click="goHome">首页</button><RouterLink v-if="!auth.isLoggedIn" to="/questions">学习空间</RouterLink><RouterLink v-if="!auth.isLoggedIn" to="/profile">个人中心</RouterLink></nav>
        <div class="public-actions"><RouterLink :to="freeStartTarget" class="button button--primary free-start">{{ auth.isLoggedIn ? '进入学习空间' : '注册/登录' }} <ArrowRight :size="15" /></RouterLink></div>
        <button type="button" class="mobile-menu-button" :aria-label="mobileMenu ? '关闭导航' : '打开导航'" :aria-expanded="mobileMenu" @click="mobileMenu = !mobileMenu"><X v-if="mobileMenu" :size="21" /><Menu v-else :size="21" /></button>
      </div>
      <nav v-if="mobileMenu" class="mobile-menu" aria-label="移动端官网导航"><button type="button" @click="goHome">首页</button><RouterLink to="/questions">学习空间</RouterLink><RouterLink to="/profile">个人中心</RouterLink><RouterLink :to="freeStartTarget" class="button button--primary">{{ auth.isLoggedIn ? '进入学习空间' : '注册/登录' }}</RouterLink></nav>
    </header>

    <main>
      <section class="hero">
        <div class="hero__inner">
          <div class="hero__copy">
            <div class="hero-pill"><Sparkles :size="14" /> IELTS · TOEFL 2026 现行题型</div>
            <p class="hero-product">AI 口语陪练与提分助手</p>
            <h1><span>AISpeak 爱说</span><br /><em>让每一次练习，都带来进步。</em></h1>
            <p class="hero-description">不只告诉你“哪里不好”，更指出你的原话、解释原因、给出改法，并陪你针对薄弱点再说一次。</p>
            <div class="hero-actions"><RouterLink :to="freeStartTarget" class="button button--primary button--hero free-start">免费开始 <ArrowRight :size="18" /></RouterLink><button type="button" class="watch-button" @click="scrollTo('method')"><span><Play :size="15" fill="currentColor" /></span> 看看如何练习</button></div>
            <p class="hero-free"><Check :size="14" /> 新人每月 3 次完整分析 + 2 次实时语音体验</p>
            <div class="hero-proof"><span><strong>1 + 3</strong>个亮点与优先改进</span><i /><span><strong>72h</strong>内完成针对复练</span><i /><span><strong>100%</strong>反馈基于原话证据</span></div>
          </div>
          <div class="hero__visual"><AvatarScene /></div>
        </div>
      </section>

      <section class="intro-section" data-reveal>
        <p class="section-kicker">WHY AISPEAK</p><h2>练习的终点，不是一份报告。<br />而是下一次说得更好。</h2><p>AISpeak爱说把“练习—证据化反馈—针对复练”连成一个完整闭环，<br class="desktop-break" />让每一次开口都有明确目的，也知道下一步该往哪里走。</p>
        <div class="intro-values"><span><Quote :size="18" /> 每条建议都有原话证据</span><span><MousePointer2 :size="18" /> 每次只聚焦最重要的改进</span><span><TrendingUp :size="18" /> 每次复练都能看见变化</span></div>
      </section>

      <section id="product" class="feature-section feature-section--mint" data-reveal>
        <div class="feature-visual feedback-mock" aria-label="证据化反馈界面示意">
          <div class="mock-window-bar"><span /><span /><span /><small>练习报告 · IELTS Part 2</small></div>
          <div class="feedback-mock__score"><div><small>本题维度练习估计</small><strong>6.0</strong><span>Fluency & Coherence</span></div><div class="mock-metrics"><span><b>1:46</b>作答时长</span><span><b>214</b>有效词数</span><span><b>126</b>WPM</span></div></div>
          <div class="mock-strength"><span><Check :size="15" /></span><div><small>这次最值得保留的亮点</small><strong>你用真实细节，让经历变得可信。</strong></div></div>
          <div class="mock-improvement"><span class="mock-number">01</span><div><small>优先改进 · 流利度与连贯性</small><strong>转折处出现重复，故事节奏被打断</strong><blockquote>“At first it was very difficult, but… but I kept practicing.”</blockquote><p><Sparkles :size="12" /> 用“困难—行动—变化”三个提示词重讲一次。</p></div></div>
          <div class="mock-disclaimer"><ShieldCheck :size="12" /> AI 练习反馈，非官方成绩</div>
        </div>
        <div class="feature-copy"><p class="section-kicker">EVIDENCE-BASED FEEDBACK</p><h2>不是一句“多练就好”，<br />而是告诉你具体怎么改。</h2><p>每次只突出 1 个亮点和最多 3 个优先问题。你能看到自己的原话、问题原因、保持原意的改写，以及下一次可以立刻完成的动作。</p><ul><li><Check :size="16" /> 原话证据可定位，不凭空评价</li><li><Check :size="16" /> 教学依据有来源，不伪造引用</li><li><Check :size="16" /> 发音没有声学依据时，明确显示未评估</li></ul><RouterLink to="/report/demo-report" class="text-cta">查看示例报告 <ArrowRight :size="16" /></RouterLink></div>
      </section>

      <section class="feature-section feature-section--reverse" data-reveal>
        <div class="feature-visual coach-mock">
          <div class="coach-mock__top"><span class="coach-avatar"><AudioLines :size="23" /></span><div><strong>Alex · AI 虚拟考官</strong><small><i /> 正在倾听你的回答</small></div><span class="coach-time">01:26</span></div>
          <div class="coach-dialog"><span>YOU</span><p>“My grandmother taught me how to make dumplings when I was young…”</p><div class="voice-lines"><i v-for="index in 28" :key="index" :style="{ height: `${8 + (index * 13) % 25}px` }" /></div></div>
          <div class="coach-state"><span><Headphones :size="16" /> 不打断你的独白</span><span><MessageSquareText :size="16" /> 字幕实时更新</span></div>
          <div class="coach-mic"><Mic2 :size="23" /><span>自然地说，不必追求完美</span></div>
        </div>
        <div class="feature-copy"><p class="section-kicker">YOUR VIRTUAL EXAMINER</p><h2>不是对着冰冷页面录音，<br />而是在和考官自然交流。</h2><p>3D 虚拟考官会用嘴型、眨眼和点头呈现说话与倾听状态。适合的 guided 场景给予追问，严格独作则保持安静，尊重每一种题型的真实边界。</p><ul><li><Check :size="16" /> 说话与倾听状态清晰可见</li><li><Check :size="16" /> 断线、重连与降级如实提示</li><li><Check :size="16" /> 动画不代表评分，不制造“正在听清”的假象</li></ul></div>
      </section>

      <section class="feature-section feature-section--peach" data-reveal>
        <div class="feature-visual retry-mock">
          <div class="retry-mock__header"><span><RotateCcw :size="18" /></span><div><small>针对复练</small><strong>把建议变成下一次动作</strong></div></div>
          <div class="retry-mock__drill"><small>这一次，只聚焦一件事</small><h3>用 60 秒重讲<br />“困难—行动—变化”</h3><div><span>只保留 3 个关键词</span><span>加入一个真实细节</span></div></div>
          <div class="retry-mock__compare"><div><small>上一次</small><strong>5.5</strong><span>113 WPM · 6 次停顿</span></div><ArrowRight :size="22" /><div class="is-after"><small>针对复练后</small><strong>6.0 <b>+0.5</b></strong><span>126 WPM · 3 次停顿</span></div></div>
          <p><ShieldCheck :size="12" /> 同题型、同维度、同版本比较，不夸大为官方提分</p>
        </div>
        <div class="feature-copy"><p class="section-kicker">PRACTICE. FEEDBACK. RETRY.</p><h2>看完建议就能马上复练，<br />让改变发生在 72 小时内。</h2><p>针对复练不会覆盖旧报告。你可以回到同题型、同维度、同评分版本的两次练习，比较语速、停顿和表达组织的具体变化。</p><RouterLink to="/history?compare=1" class="text-cta">看看复练对比 <ArrowRight :size="16" /></RouterLink></div>
      </section>

      <section id="method" class="steps-section">
        <div class="section-heading-centered" data-reveal><p class="section-kicker">START IN FOUR STEPS</p><h2>第一次使用，也很简单</h2><p>不需要研究复杂功能，跟着一条清楚的练习路径就好。</p></div>
        <div class="steps-grid"><article v-for="(step, index) in steps" :key="step.number" :data-reveal="true" :data-delay="index * 80"><div class="step-top"><span><component :is="step.icon" :size="22" /></span><small>{{ step.number }}</small></div><h3>{{ step.title }}</h3><p>{{ step.text }}</p><i v-if="index < steps.length - 1" class="step-connector" /></article></div>
      </section>

      <section id="tasks" class="tasks-section">
        <div class="section-heading-centered" data-reveal><p class="section-kicker">CURRENT EXAM FORMATS</p><h2>只练现行、值得练的题目</h2><p>不混用旧题型，不用来源不明的“机经”消耗你的备考时间。</p></div>
        <div class="exam-groups">
          <article class="exam-group exam-group--ielts" data-reveal><div class="exam-group__heading"><span>IELTS</span><div><h3>IELTS口语专项</h3><p>从自然回答到持续独白与观点展开</p></div></div><div class="task-list"><div><span>Part 1</span><p><strong>日常问答</strong><small>直接回答 + 适度展开</small></p><Clock3 :size="17" /></div><div><span>Part 2</span><p><strong>个人独白</strong><small>1 分钟准备 · 1–2 分钟表达</small></p><Clock3 :size="17" /></div><div><span>Part 3</span><p><strong>观点讨论</strong><small>观点 · 原因 · 例子 · 让步</small></p><Clock3 :size="17" /></div></div></article>
          <article class="exam-group exam-group--toefl" data-reveal data-delay="90"><div class="exam-group__heading"><span>TOEFL <small>2026</small></span><div><h3>新TOEFL口语专项</h3><p>聚焦准确复现与 45 秒面试表达</p></div></div><div class="task-list"><div><span>Listen & Repeat</span><p><strong>听句复现</strong><small>每场景 7 句 · 每句只听一次</small></p><Headphones :size="17" /></div><div><span>Take an Interview</span><p><strong>预录面试</strong><small>每场景 4 问 · 每问 45 秒</small></p><MessageSquareText :size="17" /></div><div class="task-note"><ShieldCheck :size="17" /><p><strong>不使用旧 Task 1–4</strong><small>单项只展示 0–5 练习估计</small></p></div></div></article>
        </div>
        <div class="tasks-cta" data-reveal><RouterLink to="/questions" class="button button--secondary">浏览IELTS 与 TOEFL题目 <ArrowRight :size="16" /></RouterLink></div>
      </section>

      <section id="faq" class="faq-section">
        <div class="faq-heading" data-reveal><p class="section-kicker">QUESTIONS & ANSWERS</p><h2>开始之前，<br />你可能还想知道</h2><p>诚实说明产品能做什么、不能做什么，<br />比一句“保分”更重要。</p></div>
        <div class="faq-list" data-reveal><article v-for="(item, index) in faqs" :key="item.question"><button type="button" :aria-expanded="openFaq === index" :aria-controls="`faq-answer-${index}`" @click="openFaq = openFaq === index ? -1 : index"><span>{{ item.question }}</span><ChevronDown :size="18" :class="{ 'is-open': openFaq === index }" /></button><p v-if="openFaq === index" :id="`faq-answer-${index}`">{{ item.answer }}</p></article></div>
      </section>

      <section class="final-cta" data-reveal><div><p class="section-kicker">YOUR NEXT ANSWER STARTS HERE</p><h2>下一次开口，<br />让进步真正发生。</h2><p>免费开始一次练习，拿到有原话证据的反馈。</p><RouterLink :to="freeStartTarget" class="button button--primary button--hero free-start">免费开始 <ArrowRight :size="18" /></RouterLink></div><div class="final-cta__art" aria-hidden="true"><span><Mic2 :size="45" /></span><i /><i /><i /></div></section>
    </main>
  </div>
</template>

<style scoped>
.landing { overflow-x: clip; color: var(--ink); background: var(--canvas); }
.public-header { position: sticky; top: 0; z-index: 60; border-bottom: 1px solid var(--line); background: rgba(251,248,243,.92); backdrop-filter: blur(16px); }
.public-header__inner { max-width: 1540px; height: 76px; display: flex; align-items: center; gap: 24px; margin: 0 auto; padding: 0 42px; }
.public-brand { display: flex; align-items: center; gap: 13px; }
.public-brand > span { padding-left: 13px; border-left: 1px solid var(--line); color: var(--muted); font-size: var(--text-2xs); }
.public-nav { display: flex; align-items: center; gap: 30px; margin-left: auto; white-space: nowrap; }
.public-nav button, .public-nav a { min-height: 44px; display: inline-flex; align-items: center; padding: 8px 0; border: 0; color: var(--text-soft); background: transparent; font-size: var(--text-md); cursor: pointer; }
.public-nav button:hover, .public-nav a:hover { color: var(--forest); }
.free-start:active { transform: scale(.96); }
.public-actions { display: flex; align-items: center; flex: 0 0 auto; }
.mobile-menu-button, .mobile-menu { display: none; }
.hero { position: relative; background: radial-gradient(circle at 84% 30%, rgba(221,205,240,.48), transparent 34%), radial-gradient(circle at 66% 70%, rgba(191,232,207,.42), transparent 31%), radial-gradient(circle at 18% 82%, rgba(255,215,190,.4), transparent 30%), var(--canvas); }
.hero::before { content: ''; position: absolute; inset: 0; pointer-events: none; opacity: .25; background-image: radial-gradient(var(--line-strong) 1px, transparent 1px); background-size: 30px 30px; mask-image: linear-gradient(to right, black, transparent 45%); }
.hero__inner { position: relative; max-width: 1540px; min-height: 735px; display: grid; grid-template-columns: .92fr 1.08fr; align-items: center; gap: 20px; margin: 0 auto; padding: 50px 42px 35px; }
.hero__copy { position: relative; z-index: 2; max-width: 650px; padding-left: clamp(0px, 3vw, 42px); animation: hero-enter .65s ease both; }
.hero-pill { display: inline-flex; align-items: center; gap: 6px; padding: 8px 12px; border: 1px solid var(--line-strong); border-radius: var(--radius-pill); color: var(--text-soft); background: rgba(255,253,249,.75); font-size: var(--text-xs); font-weight: 650; }
.hero-product { margin-top: 28px; color: var(--forest-light); font-size: var(--text-md); font-weight: 700; letter-spacing: .4px; }
.hero h1 { margin-top: 14px; color: var(--ink); font-size: clamp(44px, 4.6vw, 64px); font-weight: 750; line-height: 1.2; letter-spacing: -2.4px; }
.hero h1 em { display: inline-block; color: var(--accent-dark); font-family: var(--font-editorial); font-size: .65em; font-weight: 500; font-style: italic; letter-spacing: -1.4px; }
.hero-description { max-width: 565px; margin-top: 23px; color: var(--text-soft); font-size: var(--text-lg); line-height: 1.85; }
.hero-actions { display: flex; align-items: center; gap: 22px; margin-top: 30px; }
.button--hero { min-height: 51px; padding: 0 23px; border-radius: var(--radius-lg); font-size: var(--text-md); }
.watch-button { min-height: 44px; display: inline-flex; align-items: center; gap: 9px; padding: 0; border: 0; color: var(--text-soft); background: transparent; font-size: var(--text-md); cursor: pointer; }
.watch-button > span { width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--line-strong); border-radius: 50%; color: var(--forest); background: var(--surface-raised); }
.hero-free { display: flex; align-items: center; gap: 6px; margin-top: 17px; color: var(--muted-strong); font-size: var(--text-xs); }
.hero-free svg { color: var(--success); }
.hero-proof { display: flex; align-items: center; flex-wrap: wrap; gap: 19px; margin-top: 42px; color: var(--muted-strong); font-size: var(--text-xs); }
.hero-proof span { display: flex; flex-direction: column; gap: 5px; }
.hero-proof strong { color: var(--ink-strong); font-size: 20px; font-weight: 650; }
.hero-proof i { width: 1px; height: 34px; background: var(--line); }
.hero__visual { position: relative; min-width: 0; animation: hero-enter .75s .1s ease both; }
.intro-section { max-width: 1100px; margin: 0 auto; padding: 115px 35px 105px; text-align: center; }
.section-kicker { color: var(--forest-light); font-size: var(--text-2xs); font-weight: 750; letter-spacing: 1.8px; }
.intro-section h2, .section-heading-centered h2 { margin-top: 14px; font-size: clamp(31px, 3.4vw, 45px); line-height: 1.35; letter-spacing: -1.5px; }
.intro-section > p:not(.section-kicker) { margin-top: 21px; color: var(--text-soft); font-size: 15px; line-height: 1.9; }
.intro-values { display: flex; align-items: center; justify-content: center; gap: 50px; margin-top: 43px; }
.intro-values span { display: inline-flex; align-items: center; gap: 8px; color: var(--text-soft); font-size: var(--text-sm); }
.intro-values svg { color: var(--forest-light); }
.feature-section { max-width: 1370px; display: grid; grid-template-columns: 1.07fr .93fr; align-items: center; gap: clamp(55px, 7vw, 105px); margin: 0 auto 110px; padding: 65px 70px; border-radius: 28px; scroll-margin-top: 100px; }
.feature-section--mint { background: var(--mint-faint); }
.feature-section--peach { background: var(--warm-peach); }
.feature-section--reverse { grid-template-columns: 1fr 1fr; padding-right: 35px; padding-left: 70px; background: var(--warm-lilac); }
.feature-section--reverse .feature-visual { order: 2; }
.feature-visual { min-width: 0; }
.feature-copy h2 { margin-top: 13px; font-size: clamp(29px, 3vw, 39px); line-height: 1.42; letter-spacing: -1.1px; }
.feature-copy > p:not(.section-kicker) { margin-top: 20px; color: var(--text-soft); font-size: 15px; line-height: 1.95; }
.feature-copy ul { display: grid; gap: 12px; margin: 25px 0 0; padding: 0; list-style: none; }
.feature-copy li { display: flex; align-items: center; gap: 8px; color: var(--text-soft); font-size: var(--text-sm); }
.feature-copy li svg { color: var(--success); }
.text-cta { min-height: 44px; display: inline-flex; align-items: center; gap: 7px; margin-top: 22px; color: var(--forest); font-size: var(--text-sm); font-weight: 700; }
.mock-window-bar { display: flex; align-items: center; gap: 6px; padding: 13px 17px; border-bottom: 1px solid var(--line-soft); }
.mock-window-bar > span { width: 7px; height: 7px; border-radius: 50%; background: var(--line-strong); }
.mock-window-bar small { margin-left: auto; color: var(--muted); font-size: 13px; }
.feedback-mock { overflow: hidden; border: 1px solid var(--mint-line-soft); border-radius: 17px; background: white; box-shadow: var(--shadow-md); transform: rotate(-1.5deg); }
.feedback-mock__score { display: flex; align-items: center; justify-content: space-between; padding: 25px; }
.feedback-mock__score > div:first-child small, .feedback-mock__score > div:first-child span { display: block; color: var(--muted); font-size: 13px; }
.feedback-mock__score > div:first-child strong { display: block; margin: 5px 0; color: var(--forest); font-size: 40px; }
.mock-metrics { display: flex; gap: 17px; }
.mock-metrics span { color: var(--muted); font-size: 13px; }
.mock-metrics b { display: block; margin-bottom: 3px; color: var(--ink-strong); font-size: 16px; }
.mock-strength { display: flex; gap: 10px; margin: 0 20px; padding: 15px; border-radius: 10px; background: var(--success-soft); }
.mock-strength > span { color: var(--success); }
.mock-strength small, .mock-strength strong { display: block; }
.mock-strength small { color: var(--forest-light); font-size: 13px; }
.mock-strength strong { margin-top: 5px; font-size: 13px; }
.mock-improvement { display: flex; gap: 13px; padding: 24px; }
.mock-number { width: 27px; height: 27px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; border: 1px solid var(--line); border-radius: 50%; color: var(--accent-dark); font-size: 13px; }
.mock-improvement small { color: var(--forest-light); font-size: 13px; }
.mock-improvement strong { display: block; margin-top: 5px; font-size: 13px; }
.mock-improvement blockquote { margin: 12px 0 0; padding: 10px; color: var(--text-soft); background: var(--canvas); font-family: var(--font-editorial); font-size: 13px; }
.mock-improvement p { display: flex; align-items: center; gap: 5px; margin-top: 10px; color: var(--forest); font-size: 13px; }
.mock-disclaimer { display: flex; align-items: center; justify-content: center; gap: 5px; padding: 11px; border-top: 1px solid var(--line-soft); color: var(--muted); font-size: 13px; }
.coach-mock { padding: 27px; border: 1px solid var(--line); border-radius: var(--radius-4xl); color: var(--ink); background: var(--surface); box-shadow: var(--shadow-md); }
.coach-mock__top { display: flex; align-items: center; gap: 12px; }
.coach-avatar { display: inline-flex; padding: 12px; border-radius: 12px; color: var(--forest); background: var(--lime); }
.coach-mock__top strong, .coach-mock__top small { display: block; }
.coach-mock__top strong { font-size: 13px; }
.coach-mock__top small { margin-top: 4px; color: var(--text-soft); font-size: var(--text-2xs); }
.coach-mock__top small i { display: inline-block; width: 5px; height: 5px; margin-right: 4px; border-radius: 50%; background: var(--lime); }
.coach-time { margin-left: auto; font-size: 19px; font-variant-numeric: tabular-nums; }
.coach-dialog { margin-top: 25px; padding: 22px; border: 1px solid var(--line); border-radius: var(--radius-xl); background: var(--canvas); }
.coach-dialog > span { color: var(--lime); font-size: 13px; letter-spacing: 1px; }
.coach-dialog p { margin-top: 10px; color: var(--text-soft); font-family: var(--font-editorial); font-size: 15px; line-height: 1.75; }
.voice-lines { height: 40px; display: flex; align-items: center; gap: 4px; margin-top: 20px; }
.voice-lines i { width: 3px; border-radius: var(--radius-xs); background: var(--mint-line-strong); }
.coach-state { display: flex; gap: 17px; margin-top: 19px; color: var(--text-soft); font-size: var(--text-2xs); }
.coach-state span { display: flex; align-items: center; gap: 5px; }
.coach-mic { display: flex; align-items: center; justify-content: center; gap: 9px; margin-top: 24px; color: var(--lime); }
.coach-mic span { color: var(--text-soft); font-size: 13px; }
.coach-mock__top small i { background: var(--success); }
.retry-mock { padding: 27px; border: 1px solid var(--accent-line); border-radius: 18px; background: white; box-shadow: var(--shadow-md); transform: rotate(1.3deg); }
.retry-mock__header { display: flex; align-items: center; gap: 10px; }
.retry-mock__header > span { display: inline-flex; padding: 10px; border-radius: 9px; color: var(--accent-dark); background: var(--accent-soft); }
.retry-mock__header small, .retry-mock__header strong { display: block; }
.retry-mock__header small { color: var(--accent-dark); font-size: 13px; }
.retry-mock__header strong { margin-top: 3px; font-size: 13px; }
.retry-mock__drill { margin-top: 22px; padding: 23px; border-radius: 12px; color: var(--forest); background: var(--mint-card); }
.retry-mock__drill > small { color: var(--text-soft); font-size: 13px; }
.retry-mock__drill h3 { margin-top: 8px; font-size: 22px; line-height: 1.45; }
.retry-mock__drill > div { display: flex; gap: 9px; margin-top: 15px; }
.retry-mock__drill span { padding: 5px 7px; border-radius: 5px; color: var(--forest); background: rgba(255,253,249,.7); font-size: 13px; }
.retry-mock__compare { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 13px; margin-top: 20px; }
.retry-mock__compare > div { padding: 15px; border-radius: 9px; background: var(--canvas); }
.retry-mock__compare > div.is-after { background: var(--success-tint); }
.retry-mock__compare small, .retry-mock__compare span { display: block; color: var(--muted); font-size: 13px; }
.retry-mock__compare strong { display: block; margin: 4px 0; font-size: 28px; }
.retry-mock__compare strong b { color: var(--success); font-size: 13px; }
.retry-mock > p { display: flex; align-items: center; gap: 5px; margin-top: 16px; color: var(--muted); font-size: 13px; }
.steps-section, .tasks-section { max-width: 1370px; margin: 0 auto; padding: 20px 45px 110px; scroll-margin-top: 90px; }
.section-heading-centered { text-align: center; }
.section-heading-centered > p:last-child { margin-top: 13px; color: var(--text-soft); font-size: 13px; }
.steps-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin-top: 48px; }
.steps-grid article { position: relative; min-height: 215px; padding: 26px; border: 1px solid var(--line); border-radius: 16px; background: white; }
.step-top { display: flex; align-items: center; justify-content: space-between; }
.step-top > span { display: inline-flex; padding: 11px; border-radius: 10px; color: var(--forest); background: var(--mint); }
.step-top small { color: var(--line-strong); font-family: var(--font-editorial); font-size: 27px; }
.steps-grid h3 { margin-top: 25px; font-size: 16px; }
.steps-grid p { margin-top: 9px; color: var(--muted); font-size: 13px; line-height: 1.8; }
.step-connector { position: absolute; top: 45px; right: -19px; z-index: 2; width: 20px; height: 1px; background: var(--mint-line-strong); }
.exam-groups { display: grid; grid-template-columns: 1fr 1fr; gap: 23px; margin-top: 45px; }
.exam-group { padding: 32px; border: 1px solid var(--line); border-radius: 19px; background: var(--mint-faint); }
.exam-group--toefl { border-color: var(--line); background: var(--surface-warm-soft); }
.exam-group__heading { display: flex; align-items: center; gap: 16px; }
.exam-group__heading > span { padding: 12px; border-radius: 10px; color: var(--forest); background: var(--primary); font-size: 13px; font-weight: 800; }
.exam-group--toefl .exam-group__heading > span { color: var(--gold-ink); background: var(--warm-cream); }
.exam-group__heading > span small { font-size: 13px; }
.exam-group__heading h3 { font-size: 18px; }
.exam-group__heading p { margin-top: 5px; color: var(--text-soft); font-size: 13px; }
.task-list { display: grid; gap: 10px; margin-top: 25px; }
.task-list > div { display: flex; align-items: center; gap: 12px; padding: 16px; border: 1px solid var(--line); border-radius: 10px; background: white; }
.task-list > div > span { min-width: 105px; color: var(--forest); font-size: 13px; font-weight: 700; }
.task-list p { flex: 1; }
.task-list strong, .task-list small { display: block; }
.task-list strong { font-size: 13px; }
.task-list small { margin-top: 4px; color: var(--muted); font-size: 13px; }
.task-list svg { color: var(--forest-light); }
.task-list .task-note { color: var(--warning-ink); background: var(--warning-soft); }
.task-note p { flex: 1; }
.tasks-cta { margin-top: 30px; text-align: center; }
.faq-section { max-width: 1240px; display: grid; grid-template-columns: .75fr 1.25fr; gap: 90px; margin: 0 auto; padding: 35px 45px 120px; scroll-margin-top: 90px; }
.faq-heading h2 { margin-top: 13px; font-size: 36px; line-height: 1.4; letter-spacing: -1px; }
.faq-heading > p:last-child { margin-top: 17px; color: var(--text-soft); font-size: 13px; line-height: 1.9; }
.faq-list { border-top: 1px solid var(--line); }
.faq-list article { border-bottom: 1px solid var(--line); }
.faq-list button { width: 100%; min-height: 56px; display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 20px 3px; border: 0; background: transparent; font-size: var(--text-md); font-weight: 650; text-align: left; cursor: pointer; }
.faq-list button svg { flex: 0 0 auto; color: var(--muted); transition: transform .25s; }
.faq-list button svg.is-open { transform: rotate(180deg); }
.faq-list article > p { padding: 0 35px 23px 3px; color: var(--text-soft); font-size: var(--text-sm); line-height: 1.9; animation: faq-enter .3s ease; }
.final-cta { position: relative; max-width: 1370px; min-height: 360px; display: flex; align-items: center; justify-content: space-between; overflow: hidden; margin: 0 auto 90px; padding: 60px 75px; border-radius: 26px; color: var(--forest); background: linear-gradient(135deg, var(--mint-soft), var(--primary)); }
.final-cta .section-kicker { color: var(--forest-light); }
.final-cta h2 { margin-top: 12px; color: var(--forest); font-size: 41px; line-height: 1.35; letter-spacing: -1px; }
.final-cta p:not(.section-kicker) { margin: 14px 0 25px; color: var(--text-soft); font-size: var(--text-md); }
.final-cta__art { position: relative; width: 280px; height: 280px; }
.final-cta__art > span { position: absolute; inset: 85px; z-index: 2; display: flex; align-items: center; justify-content: center; border-radius: 50%; color: var(--forest); background: var(--lime); }
.final-cta__art i { position: absolute; inset: 35px; border: 1px solid rgba(221,246,111,.22); border-radius: 50%; }
.final-cta__art i:nth-of-type(2) { inset: 0; }
.final-cta__art i:nth-of-type(3) { inset: -45px; }
.reveal-ready [data-reveal] { opacity: 0; transform: translateY(30px); transition: opacity .55s cubic-bezier(.22,.61,.36,1), transform .55s cubic-bezier(.22,.61,.36,1); transition-delay: attr(data-delay type(<integer>), 0ms); }
.reveal-ready [data-reveal][data-delay="80"] { transition-delay: 80ms; }
.reveal-ready [data-reveal][data-delay="90"] { transition-delay: 90ms; }
.reveal-ready [data-reveal][data-delay="160"] { transition-delay: 160ms; }
.reveal-ready [data-reveal][data-delay="240"] { transition-delay: 240ms; }
.reveal-ready [data-reveal].is-visible { opacity: 1; transform: none; }
@keyframes hero-enter { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
@keyframes faq-enter { from { opacity: 0; transform: translateY(-5px); } to { opacity: 1; transform: none; } }
@media (max-width: 1180px) { .public-brand > span { display: none; } .public-nav { gap: 30px; } .hero__inner { min-height: 650px; } .hero h1 { font-size: 53px; } .feature-section { gap: 45px; margin-right: 30px; margin-left: 30px; padding: 45px; } .steps-grid { grid-template-columns: 1fr 1fr; } .step-connector { display: none; } }
@media (max-width: 900px) { .public-header__inner { padding: 0 24px; } .public-nav, .public-actions { display: none; } .mobile-menu-button { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; margin-left: auto; border: 1px solid var(--line); border-radius: 8px; background: white; } .mobile-menu { display: grid; gap: 4px; padding: 10px 24px 20px; border-top: 1px solid var(--line); background: white; } .mobile-menu > button, .mobile-menu > a:not(.button) { min-height: 44px; display: flex; align-items: center; padding: 12px 4px; border: 0; color: var(--text-soft); background: transparent; font-size: var(--text-md); text-align: left; } .mobile-menu .button { margin-top: 6px; } .hero__inner { grid-template-columns: 1fr; padding-top: 75px; text-align: center; } .hero__copy { max-width: 700px; margin: 0 auto; padding-left: 0; } .hero-description { margin-right: auto; margin-left: auto; } .hero-actions, .hero-free, .hero-proof { justify-content: center; } .hero__visual { width: min(100%, 700px); margin: 0 auto; } .feature-section, .feature-section--reverse { grid-template-columns: 1fr; gap: 42px; padding: 45px; } .feature-section--reverse .feature-visual { order: 0; } .feature-copy { max-width: 650px; } .exam-groups { grid-template-columns: 1fr; } .faq-section { grid-template-columns: 1fr; gap: 35px; } .final-cta { margin-right: 30px; margin-left: 30px; } }
@media (max-width: 620px) { .public-header__inner { height: 66px; padding: 0 18px; } .hero__inner { min-height: 0; padding: 52px 19px 25px; } .hero-product { margin-top: 23px; font-size: 13px; } .hero h1 { font-size: 43px; letter-spacing: -2px; } .hero h1 em { font-size: .58em; } .hero-description { font-size: 14px; } .hero-actions { flex-direction: column; gap: 17px; } .hero-actions .button { width: 100%; } .hero-proof { gap: 12px; margin-top: 30px; } .hero-proof strong { font-size: 17px; } .hero-proof span { font-size: 13px; } .intro-section { padding: 80px 22px; } .intro-section h2, .section-heading-centered h2 { font-size: 29px; } .desktop-break { display: none; } .intro-values { align-items: flex-start; flex-direction: column; gap: 15px; margin-left: 20px; } .feature-section, .feature-section--reverse { gap: 32px; margin: 0 15px 65px; padding: 25px 18px; border-radius: 20px; } .feature-copy h2 { font-size: 28px; } .feature-copy > p:not(.section-kicker) { font-size: 13px; } .feature-copy li { align-items: flex-start; font-size: 13px; line-height: 1.7; } .feedback-mock__score { align-items: flex-start; flex-direction: column; gap: 18px; padding: 19px; } .mock-metrics { width: 100%; justify-content: space-between; } .mock-improvement { padding: 18px; } .coach-mock { padding: 19px; } .coach-time { font-size: 15px; } .coach-state { flex-direction: column; gap: 8px; } .retry-mock { padding: 18px; } .retry-mock__compare { gap: 7px; } .retry-mock__compare > div { padding: 11px; } .steps-section, .tasks-section { padding: 10px 20px 75px; } .steps-grid { grid-template-columns: 1fr; margin-top: 35px; } .steps-grid article { min-height: 0; } .exam-group { padding: 22px 16px; } .exam-group__heading { align-items: flex-start; } .task-list > div { align-items: flex-start; flex-wrap: wrap; } .task-list > div > span { min-width: 0; width: 100%; } .faq-section { gap: 25px; padding: 20px 22px 80px; } .faq-heading h2 { font-size: 29px; } .final-cta { min-height: 420px; margin: 0 15px 60px; padding: 40px 27px; } .final-cta h2 { font-size: 32px; } .final-cta__art { position: absolute; right: -90px; bottom: -70px; opacity: .35; } }
@media (prefers-reduced-motion: reduce) { .hero__copy, .hero__visual, .faq-list article > p { animation: none; } .reveal-ready [data-reveal] { opacity: 1; transform: none; transition: none; } }
</style>
