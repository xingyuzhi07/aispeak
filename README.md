# AISpeak 爱说

> AI 口语陪练与提分助手：有原话证据的反馈，有明确动作的复练。面向 IELTS 与 TOEFL 2026 口语练习，保留暖色视觉与可离线打开的单文件构建。

AISpeak 把“练一次口语”做成可验证的闭环：**设备检测 → 选题（IELTS / TOEFL）→ 引导/strict 作答 → 实时语音或录音上传 → 异步转写 + RAG + DeepSeek 反馈报告 → 针对薄弱点复练 → 历史与个人中心**。报告要求 1 个亮点与最多 3 个优先改进、证据必须能在转写原文中定位、引用必须来自本次检索白名单；没有声学依据时音素/发音显示“未评估”，不靠文本猜分。

仓库同时提供两种运行方式：连接真实 Supabase / FastAPI / Redis / arq / DeepSeek / MOSS 的完整服务模式，以及明确标注“本地演示/离线”的 `frontend/dist/index.html` 单文件模式。

## 真实界面截图

以下截图均来自 **2026-12-22 本机真实运行界面**（Edge 无头浏览器直接截取，未合成、未拼贴）：真实 Supabase Auth、FastAPI、arq worker、Redis 7、DeepSeek `deepseek-flash`、BGE-M3 检索与真实 MOSS 实时会话；使用路演演示测试账号，截图不含密码、密钥、完整转写或真实个人邮箱。

### 1. 官网首页（公开页面，暖色视觉）

![AISpeak 爱说官网首页](docs/screenshots/landing-desktop.png)

### 2. 学习空间（真实题库；10 套已授权题目）

![学习空间真实题库](docs/screenshots/questions-real.png)

### 3. 设备检测（真实服务环境四项检测通过）

![设备检测真实采样](docs/screenshots/device-check-real.png)

### 4. 实时练习（真实 MOSS 会话：实时字幕、考官状态、录音中）

![真实 MOSS 实时练习](docs/screenshots/practice-realtime.png)

### 5. 练习报告（真实 DeepSeek 报告：三维度练习估计、原话证据与发音/音素未评估）

![真实 DeepSeek 练习报告](docs/screenshots/report-real.png)

### 6. 练习复盘（真实练习记录；真实数据与离线演示分离）

![真实练习复盘](docs/screenshots/history-real.png)

> 报告页的证据高亮、改进卡片与白名单引用均已在真实 UI 中验收；为遵守“截图不包含完整转写”的约束，未将展开后的完整转写截图收入仓库。

更多截图见 [`docs/screenshots/`](docs/screenshots/)：登录页（`login-real.png`）、题目详情弹窗（`question-detail-real.png`）、试录回放（`practice-review.png`）、个人中心与数据入口（`profile-real.png`、`profile-data-real.png`）、账号删除确认（`account-delete-confirm.png`）、移动端官网（`landing-mobile.png`）。

## 功能一览

- **公开官网**：暖色品牌视觉、九段内容、IELTS/TOEFL 题型说明、公开示例报告与隐私入口；桌面与 375/390 移动宽度无横向溢出。
- **登录与账号**：Supabase 邮箱密码登录；注册时由后端经真实 SMTP 发送 6 位验证码（10 分钟有效、5 次尝试、60 秒重发冷却），验证通过后自动登录并进入工作区；已有账号注册在密码栏下方内联提示“账号已经存在”并按邮箱验证状态提示直接登录或重置，仅此时显示“返回登录”；未验证账号登录可直接重发验证码；登录密码错误时提供保留邮箱的“用邮箱验证码重置密码”入口；找回密码为两步内联流程（邮箱→6 位验证码+新密码+确认密码），由同一 SMTP 发送重置码，重置成功后自动登录并进入工作区；登录页不提供本地演示入口。
- **题库**：后端只返回 `published/current` 题目，前端逐页消费 `next_cursor` 并按 ID 去重；支持搜索、筛选、收藏、题目详情、练习模式选择与深链 `?question=`。
- **设备检测**：检测安全上下文、麦克风真实峰值 dBFS、语音合成能力、在线与 MediaRecorder 格式；支持 5 秒试录回放；权限拒绝/静音/设备占用有明确分类提示。**首次通过后按账号记住设备检测结果**（`aispeak-device-readiness-v1`），后续题目与收藏入口直接进入练习，不再重复检测或反复请求麦克风授权；检测页保留“重新检测”，权限被拒绝、离线、能力/录音格式变化或练习麦克风失败时自动失效。练习录音与实时采集复用同一条已获授权的音频流。
- **练习状态机**：引导模式与 strict 模式；多子题逐项准备/作答/回放/重录/上传；服务器规则快照计时；零准备时间题目等待显式点击；刷新与退出区分 `cancelled` / `interrupted`。
- **实时语音（MOSS-Live）**：后端 WebSocket 代理与一次性 ticket；`session_attached` 握手、三次重连、失败降级录音上传；实时字幕按角色替换；48 kHz PCM 播放器支持 chunk/final/stopped 回执与打断清理；后端固定女声考官音色（`MOSS_VOICE_NAME`）。
- **语音与文字两种作答**：练习页支持麦克风实时/录音作答，也可点击“改用文字作答”输入英文答案；文字答案经 `POST /responses/{id}/text` 进入同一分析、证据校验与报告流程，报告中时长显示“文字作答”，不记录语速。
- **上传与分析**：私有 Storage signed upload（SHA-256、25 MiB 上限、MIME 白名单）；FasterWhisper 本地转写；BGE-M3 1024 维混合检索；DeepSeek `deepseek-flash` JSON 输出与一次校验修复；arq 条件抢占、幂等、退避与死信；分析页区分读取失败与任务失败。
- **报告**：1 个亮点 + 1–3 个优先改进，证据连续子串校验与引用白名单；无维度分/学科限制时显示空态与“未评估”，不伪造分数；转写证据高亮（普通文本 `<mark>`，不用 `v-html`）；支持复练、收藏、评分反馈、录音删除与错误重试。
- **历史与复练**：真实报告 cursor 分页、筛选、空/错态、行级录音删除；`针对复练` 标识与 `retry_of_session_id`；演示数据与真实记录明确分区。
- **个人中心**：真实文本导出（全部报告题目、转写、反馈、引用，不含他人信息）；真实账号删除（输入 `DELETE_MY_ACCOUNT` 二次确认、失败可重试、保留删除审计）；按邮箱隔离的头像/收藏/反馈/活动/设置与旧键迁移；真实账号热力图不使用演示数据填充。
- **健壮性与可访问性**：统一设计令牌与 44px 触摸目标；`BaseModal` 焦点陷阱/Esc/焦点返回/滚动锁定；`StateNotice` 状态提示；全局错误与路由错误可重试兜底；API 30 秒超时与友好网络错误；离线提示条。
- **离线单文件**：`vite-plugin-singlefile` 把 JS/CSS 内联到 `dist/index.html`，可用 Edge `file://` 打开并走 hash 深链、公开页、示例报告、个人中心与无 WebGL 回退；登录页不提供本地演示按钮，离线本机演示态仅作为既有本地存储回退。

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3 + TypeScript + Vite + Pinia + Vue Router（hash history）+ Three.js 粒子环境层与写实 AI 考官人像 + `vite-plugin-singlefile` + Lucide 图标 |
| 后端 | Python 3.11 + FastAPI + Pydantic v2 + asyncpg + HTTPX / OpenAI SDK + arq worker + PyJWT（JWKS） |
| 数据与存储 | Supabase Auth / Postgres（RLS + pgvector + pg_trgm）/ 私有 Storage；Redis 7（ticket `GETDEL`、限流、active 锁、arq） |
| 模型与语音 | 本地 FasterWhisper small；BGE-M3 Embedding（1024 维，默认 `BAAI/bge-m3`）；DeepSeek `deepseek-flash`；MOSS-Live 1.1 服务端代理 |
| 测试 | pytest（FastAPI 合约/安全/状态机）、Vitest + @vue/test-utils、Playwright（本机 Edge，离线/响应式/真实 Supabase 边界） |

未引入 PRD 之外的新框架或运行时依赖。

## 架构

```mermaid
flowchart LR
  U[Edge / 移动浏览器] -->|Hash SPA| FE[Vue 3 + Pinia + Three.js]
  FE -->|Supabase Auth JS| SA[Supabase Auth]
  FE -->|Bearer JWT / REST| API[FastAPI /api/v1]
  FE -->|WSS ticket 一次性| WS[FastAPI WS 代理]
  WS <-->|MOSS-Live 1.1| MOSS[MOSS 实时语音]
  API -->|JWKS 验签 + 删除审计| SA
  API -->|asyncpg / RLS 边界| PG[(Supabase Postgres)]
  API -->|private bucket admin| ST[(Supabase Storage)]
  API -->|ticket / 限流 / active 锁| RD[(Redis 7)]
  API -->|arq enqueue| WK[arq worker]
  WK -->|下载私有录音| ST
  WK -->|本地 ASR| FW[FasterWhisper small]
  WK -->|Embedding 检索| EMB[BGE-M3]
  WK -->|JSON 分析 / 校验修复| DS[DeepSeek deepseek-flash]
  WK -->|报告 / usage_events| PG
  API -->|额度 / 报告 / 录音删除| PG
```

关键约束：

- 业务数据查询全部绑定已验证的 `user_id`；跨用户资源按 404 处理；Postgres 是会话、报告与用量的唯一事实源。
- 前端只允许 `VITE_SUPABASE_URL`、`VITE_SUPABASE_PUBLISHABLE_KEY`、`VITE_API_URL`；所有后端密钥只在 `backend/.env`，绝不下发浏览器。
- 实时链路关闭时等待 `session.closed` 排空（10 秒），事件队列跳过被覆盖的中间态转写与瞬态音频事件并复用会话级数据库连接，避免 usage 事件丢失。

## 真实服务 vs 本地演示

| 能力 | 真实服务模式（Supabase + API 已连接） | 离线单文件 / 本地演示模式 | 当前证据 |
|---|---|---|---|
| 登录注册 | Supabase 邮箱密码登录、会话持久化、退出清理；注册与找回密码均由后端 SMTP 发送 6 位真实验证码，验证/重置后自动登录 | 无本地演示入口；离线本机回退态不发送邮件、不冒充云端登录 | 真实 Supabase + 本机 FastAPI 跑通“注册→验证码→自动登录”“已有未验证账号→重发→验证→登录”与“重置码→改密→旧密码拒绝/新密码登录”；已用本机 163 SMTP 向临时外部邮箱真实投递并自动登录 |
| 题库 | `GET /api/v1/questions` 分页读取 10 套已授权题目 | 请求失败或离线时回退明确标注的本地演示题库 | 真实返回 10 套；分页/错误重试 Vitest 与 E2E |
| 设备检测 | 真实麦克风采样峰值 dBFS、四项检测、5 秒试录回放；首次通过后按账号记住，后续题目跳过重复检测/授权，可手动重新检测 | 同一套本地检测与记忆；不上传音频 | 真实验收峰值 -3 dBFS、四项通过；Playwright 覆盖拒绝、回退与第二次练习直接进入 `/practice/new` |
| 练习与上传 | 服务端创建会话与规则计时、私有 signed upload、幂等提交 | 只可浏览、设备检测、查看示例报告与个人中心；**不提供离线练习/上传分支** | 4 题 Interview guided 真实上传、分析、复练闭环 |
| 实时语音 | 后端代理真实 MOSS：字幕、考官音频、播放回执、三次重连、失败降级 | 无真实 MOSS 连接；静态考官与明确提示，不伪造字幕 | 3 次真实会话：字幕、考官音频、重连复用 provider session、21 次 chunk 回执；打断/`playback.stopped` 未真实复现 |
| 分析报告 | FasterWhisper + RAG + DeepSeek；失败可重试；无维度/音素不伪造 | `/report/demo-report` 固定为演示；真实报告读取失败只显示重试与错误态，不回退演示数据 | 2 次真实 4 子题报告（2,233 / 2,116 tokens）与复练；报告空态/证据/引用真实 UI 验收 |
| 历史与复练 | 真实 `GET /reports` cursor 分页；针对复练；真实录音删除 | 演示历史与真实记录明确分区 | 真实 2 条历史、复练标识、报告与历史删除 8 段录音、Storage 对象 0 残留 |
| 账号删除与导出 | 真实账号删除 202 + 审计；导出全部真实报告文本 | 导出演示文本；删除仅本地演示提示，不提交服务器 | 真实 UI 删除账号：审计 `deleted`、用户及关联数据 0 行、Storage 0；真实导出 6,835 字节 / 2 份报告且不含邮箱 |
| 收藏/反馈/活动/头像/设置 | 浏览器本地保存，按规范化邮箱隔离，不云同步 | 仅本地演示账号下保存 | Vitest 覆盖跨邮箱隔离与旧键迁移；真实个人中心热力图不填充演示历史 |
| 额度 | 每月 3 次完整分析 + 2×5 分钟实时语音（服务端 `usage_events` 计算） | 不扣减、不显示假额度 | 真实侧栏额度 1/3、剩余 9 分钟；额度单测与 UI |
| 离线包 | — | `frontend/dist/index.html` 单文件，Edge `file://` 可打开；hash 深链、无 WebGL 回退 | Playwright 离线包与资源释放回归 |

## 目录结构

```text
AISpeak/
├── backend/          FastAPI 后端、arq worker、模型与存储适配、评分规则快照
├── frontend/         Vue 3 + TypeScript + Vite 前端
├── supabase/         Postgres / RLS / Storage / 验证码迁移
├── knowledge/        本地知识库资料（IELTS / TOEFL / Coaching Playbook）
├── data/             题型化题库 seed/schema 与检索金标
├── scripts/          迁移、题库、知识库、安全与部署辅助脚本
├── docs/             工程开发过程文档、测试/验收清单与真实截图
├── PRD.md            产品与技术设计文档
└── README.md         项目简介
```

## 提交材料路径（赛题第六章第 1–3 项）

1. **项目源代码**：`backend/`、`frontend/`、`supabase/`、`scripts/`、`data/`
2. **本地知识库资料**：`knowledge/`、`backend/app/rubrics/`、`data/questions_seed.json`
3. **工程开发过程文档及相关材料**：`PRD.md`、`docs/`（进度记录、架构与接口文档、测试与验收清单、真实界面截图）

## 基本运行方法

本地开发、测试与部署命令见 [`docs/deploy.md`](docs/deploy.md)；开发过程与验证记录见 [`docs/progress.md`](docs/progress.md)。
