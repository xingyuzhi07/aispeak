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
| 实时语音 | 后端代理真实 MOSS：字幕、考官音频、播放回执、三次重连、失败降级 | 无真实 MOSS 连接；静态考官与明确提示，不伪造字幕 | 5 次真实会话（12-19 3 次 + 12-22 2 次）：字幕、考官音频、播放回执、重连复用 provider session；打断/`playback.stopped` 未真实复现 |
| 分析报告 | FasterWhisper + RAG + DeepSeek；失败可重试；无维度/音素不伪造 | `/report/demo-report` 固定为演示；真实报告读取失败只显示重试与错误态，不回退演示数据 | 2 次真实 4 子题报告与复练；12-22 新增 2 次文字作答真实报告（三维度练习估计 6.5 / 6.5 / 6.5 + 发音未评估）；报告空态/证据/引用真实 UI 验收 |
| 历史与复练 | 真实 `GET /reports` cursor 分页；针对复练；真实录音删除 | 演示历史与真实记录明确分区 | 真实 2 条历史、复练标识、报告与历史删除 8 段录音、Storage 对象 0 残留 |
| 账号删除与导出 | 真实账号删除 202 + 审计；导出全部真实报告文本 | 导出演示文本；删除仅本地演示提示，不提交服务器 | 真实 UI 删除账号：审计 `deleted`、用户及关联数据 0 行、Storage 0；真实导出 6,835 字节 / 2 份报告且不含邮箱 |
| 收藏/反馈/活动/头像/设置 | 浏览器本地保存，按规范化邮箱隔离，不云同步 | 仅本地演示账号下保存 | Vitest 覆盖跨邮箱隔离与旧键迁移；真实个人中心热力图不填充演示历史 |
| 额度 | 每月 3 次完整分析 + 2×5 分钟实时语音（服务端 `usage_events` 计算） | 不扣减、不显示假额度 | 真实侧栏额度 1/3、剩余 9 分钟；额度单测与 UI |
| 离线包 | — | `frontend/dist/index.html` 单文件，Edge `file://` 可打开；hash 深链、无 WebGL 回退 | Playwright 离线包与资源释放回归 |

## 快速开始

### 前置条件

- Node.js 20+（本机验证 Node.js v26.15.0）与 npm
- Python 3.11 + [uv](https://docs.astral.sh/uv/)
- Redis 7+（实时 ticket 使用 `GETDEL`，Redis 5 不支持；本机验收使用 WSL 便携 Redis 7.0.15）
- 一个 Supabase 项目，按顺序执行 `supabase/migrations/0001`–`0009`，配置私有 `recordings` 桶与公开 `question-prompts` 桶
- 一个可发信的 SMTP 账号用于注册与找回密码验证码：163/QQ 邮箱开启 SMTP 后获取“授权码”（不是登录密码），或使用 Resend/Brevo 等 SMTP 服务
- 可选：FFmpeg（音频处理/测试转码）；Docker 仅用于容器部署（当前项目未在容器内构建验收）

### 1. 配置环境变量（只列变量名，不含任何值）

后端在 `backend/.env`：

```dotenv
SUPABASE_URL=
SUPABASE_PUBLISHABLE_KEY=
SUPABASE_SECRET_KEY=
DATABASE_URL=
REDIS_URL=
MOSS_API_KEY=
DEEPSEEK_API_KEY=
EMBEDDING_API_KEY=
EMBEDDING_BASE_URL=
# 注册验证码 SMTP（163 示例：smtp.163.com / 465 / SSL；QQ：smtp.qq.com）
SMTP_HOST=
SMTP_PORT=465
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_FROM_NAME=AISpeak 爱说
SMTP_USE_SSL=true
SMTP_STARTTLS=true
# 可选：ENVIRONMENT / MOSS_WS_URL / MOSS_MODEL / DEEPSEEK_BASE_URL / DEEPSEEK_MODEL /
# EMBEDDING_MODEL / EMBEDDING_DIM / WHISPER_MODEL_PATH / CORS_ORIGINS / TRUST_PROXY_HEADERS
```

> 注册与找回密码验证码都走 `backend/.env` 的 `SMTP_*`，不依赖 Supabase 内置邮件（默认每小时仅 2 封，QQ 等邮箱容易拦截）。`SMTP_PASSWORD` 填邮箱授权码；未配置时注册/重置会明确返回“邮箱验证服务尚未配置”，不会伪装发送成功。163 等公共 SMTP 的投递延迟可能从十余秒到数分钟，请同时检查垃圾邮件；如 163→QQ 长期收不到，可改用 QQ 邮箱 SMTP 授权码（`SMTP_HOST=smtp.qq.com`）并重启后端。SMTP 凭据只保存在本机 `backend/.env`，不进入仓库或前端。

前端在 `frontend/.env`：

```dotenv
VITE_SUPABASE_URL=
VITE_SUPABASE_PUBLISHABLE_KEY=
VITE_API_URL=http://127.0.0.1:8000
```

> 后端缺少必需变量会在启动时报错；前端未配置 Supabase 时登录页会提示服务未配置，不再提供本地演示登录入口。`SMTP_*` 未配置时其他功能仍可运行，但注册无法发送验证码。可用 `python scripts/check_env.py` 只检查已有设置状态，不会输出变量值。

### 2. 启动本机服务

```bash
# 1) 安装后端依赖
uv sync --project backend --frozen

# 2) 启动 Redis（本机任选其一；必须支持 GETDEL）
redis-server --bind 127.0.0.1 --port 6379

# 3) 启动 API（在 backend 目录）
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4) 启动 arq worker（另一个终端，在 backend 目录）
uv run arq app.workers.analysis.WorkerSettings

# 5) 启动前端（另一个终端，在 frontend 目录）
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

打开 `http://127.0.0.1:5173/`；就绪检查：

```bash
curl http://127.0.0.1:8000/api/v1/health/ready
```

本机无管理员权限时，可用 WSL 或项目外便携版 Redis 7（参考 `docs/full-project-report.md` §8）。系统里若已有其他 Redis 5 实例占用 6379，请先停止或把 `REDIS_URL` 指向 Redis 7。

> 开发环境即使 Redis 未启动也不会再让练习入口直接 500：`POST /sessions` 与上传授权的限流在 1.5 秒后告警降级放行，`realtime-ticket` 返回 503 `REALTIME_UNAVAILABLE` 并由前端立即降级为“录音后上传分析”，提交/重试入队失败仍返回 202 并保留 `queued` job。但**完整实时字幕与异步分析报告仍要求 Redis 7 与 `arq` worker 持续运行**（reconciler 每 30 秒补偿未入队 job）；生产环境 Redis 不可用时限流按 503 失败关闭。

### 3. 离线单文件

```bash
cd frontend
npm run build
# 用 Edge 直接打开 frontend/dist/index.html（file://）
```

离线包内联全部 JS/CSS（约 1.38 MB，gzip 约 413 kB），支持 hash 路由深链、公开官网、登录页、示例报告、个人中心与无 WebGL 静态考官回退；不会访问 Supabase / FastAPI，也不会展示“Supabase 已连接”。登录页不提供“使用本地演示账号”按钮；离线单文件按设计不能连接真实注册/登录服务，页内会明确提示改用 `http://localhost:5173`，离线回归通过预置本机演示存储验证隔离回退。

### 4. 测试与检查

```bash
# 后端
cd backend && uv run pytest -q

# 前端单元测试与生产构建
cd frontend && npm run test
cd frontend && npm run build

# 本机 Edge Playwright（离线包、响应式、真实 Supabase 边界、降级路径；不调用付费模型）
cd frontend && npm run test:e2e:local

# 安全检查（只报告类型，不输出匹配内容）
python scripts/security_scan.py
```

最近一次基线（2026-12-22，v2.65；提交见 `git log`）：

| 检查 | 结果 |
|---|---|
| 后端 `uv run pytest` | **132 passed**（22 个测试文件；含文字作答接口/worker 分支、限流降级、入队补偿、JWKS 超时/畸形负载重试、实时 lease 重连与每日硬停止测试） |
| 前端 `npm run test`（Vitest） | **100 passed**（17 个测试文件；含设备记忆、音频流复用、实时 503/429 降级测试） |
| 前端 `npm run build` | 通过，`dist/index.html` 约 1.38 MB（gzip 约 413 kB，单文件内联） |
| 认证 UX Playwright | **9 passed**（移除本地演示入口、密码图标语义、已有账号内联报错/`email_verified` 指引、注册弹窗/重发/错误码/自动登录、未验证登录重发、已有账号验证码重置并自动登录、错误密码→重置入口） |
| 离线/演示/UI E2E 回归 | **29 passed**（`auth-ux` 9、`batch2` 12、`device-guard` 2、`final-ui` 5、`history` 1：登录/注册/重置、离线深链、响应式、热力图、设备记忆、麦克风拒绝、题库降级、分析/报告错误态等）；真实端到端：文字作答公网流程与本地 MOSS 实时语音会话各已实测 |
| 真实邮箱验证端到端 | 真实 Supabase + 本机 FastAPI 跑通注册/未验证重发/重置三条链路；163 SMTP 已向临时外部邮箱真实投递注册码与重置码（重置码 14.4 秒到达），确认重置后旧密码 400 拒绝、新密码 200 登录，测试账号与验证码行已清理 |
| 真实练习链路冒烟 | 真实 Supabase + Redis 7 + arq worker：一次性账号登录 200 → `POST /sessions` 201（4 子题 guided）→ 上传凭证 201 → 取消 200 → Admin 删除账号；清理后 `auth.users=5`、`sessions=79` 与测试前一致，无残留业务行；未调用付费模型 |
| `python scripts/security_scan.py` | 未发现常见密钥、数据库密码或私钥形状 |
| 真实服务调用 | 2026-12-19：DeepSeek `deepseek-flash` 2 次分析（4,349 tokens）、BGE-M3 2 次嵌入、MOSS 3 个会话（≤60 秒/个）；2026-12-22 用户授权后：文字作答真实报告 2 次（1,572+739 / 1,739+778 tokens，修复后含三维度分 + 发音未评估）、DeepSeek 提示词直测 1 次（1,010+761 tokens）、本地 MOSS 实时语音 2 个会话（25,158 ms / 26,791 ms，含字幕、考官语音响应、播放回执、turns/usage 持久化） |

## 赛题提交材料索引（对应赛题第六章第 1–3 项）

本项目按《AI 托福雅思口语陪练与提分平台（实训题目与组织实施要求）》完成，选择将原题“AI 模拟面试”替换为英语口语陪练方向。提交材料在仓库中的具体路径如下：

1. **项目源代码**：`backend/`（FastAPI + Pydantic v2 + arq worker + 模型/存储适配）、`frontend/`（Vue 3 + TypeScript + Vite + Pinia + Vue Router 前端）、`supabase/migrations/`（数据库、RLS、存储与验证码迁移）、`scripts/`（迁移/题库/知识/安全/成本/部署脚本）、`data/`（题库 seed/schema 与检索金标）、`docker-compose.yml`、`spikes/`（M0 与真实联调冒烟脚本）。
2. **本地知识库资料**：`knowledge/`（8 篇自建/官方参考知识文档：IELTS Part 1/2/3、IELTS 口语格式、TOEFL Listen and Repeat、TOEFL Interview、TOEFL 2026 格式、Coaching Playbook，均含 front-matter 来源与 license 字段）、`backend/app/rubrics/`（IELTS 与 TOEFL 2026 评分规则快照）、`data/questions_seed.json`（10 套自建题型化题库：IELTS Part 1/2/3 与 TOEFL Listen and Repeat / Take an Interview 各 2 套，含话题、提示点、参考回答、source 与 license）。
3. **工程开发过程文档及相关材料**：`PRD.md`（需求分析、产品与架构设计、验收门槛与变更记录）、`docs/progress.md`（逐任务开发、测试、缺陷与取舍记录）、`docs/architecture.md`（系统架构）、`docs/api-contract.md`（接口契约与错误码）、`docs/full-project-report.md`（全项目交付报告与差距）、`docs/final-release-notes.md`（发布说明与真实调用记录）、`docs/m0-checklist.md`～`docs/m5-checklist.md`、`docs/pilot-checklist.md`、`docs/security-checklist.md`（测试与安全验收记录）、`docs/screenshots/`（真实界面截图）、`docs/deploy.md`（部署）、`docs/handoff.md`（交接）。

## 目录结构

```text
project-AISpeak/
├── README.md                     # 本文件
├── PRD.md                        # 产品与技术唯一总指引（含变更记录）
├── AGENTS.md                     # 长期协作与安全规则
├── docker-compose.yml            # api / worker / redis（静态预检通过，未在本机构建）
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI 入口、错误映射、安全响应头
│   │   ├── api/v1/               # health / auth / me / questions / sessions / uploads（含文字作答）/ reports / realtime
│   │   ├── core/                 # 配置、JWKS 鉴权、Supabase admin、problem 错误、ticket、限流
│   │   ├── integrations/         # DeepSeek、MOSS-Live 适配
│   │   ├── models/               # Pydantic 报告/练习模型
│   │   ├── rubrics/              # 评分规则快照
│   │   ├── services/             # SMTP 验证码、音频质检、ASR、RAG、评分、额度、埋点
│   │   └── workers/analysis.py   # arq 分析、补偿、过期清理
│   ├── tests/                    # 22 个测试文件，132 项 pytest
│   ├── Dockerfile / pyproject.toml / uv.lock
├── frontend/
│   ├── src/
│   │   ├── api/                  # 统一 client（30s 超时/problem/401）与业务 API
│   │   ├── audio/                # realtime、PcmPlayer、startCapture
│   │   ├── components/           # BaseModal、StateNotice、ExaminerAvatar、PracticeHeatmap 等
│   │   ├── lib/                  # localActor、auth helpers、evidence、recordings、exportText、supabase
│   │   ├── router/ stores/ types.ts
│   │   ├── views/                # Landing/Login/Questions/DeviceCheck/Practice/Analysis/Report/History/Profile
│   │   └── tests/                # 17 个 Vitest 文件，100 项
│   ├── e2e/                      # Playwright：auth-ux、batch2、multi-item、guided-rerecord、device-guard、history、final-ui
│   ├── public/audio/pcm-capture.worklet.js
│   ├── dist/index.html           # 构建产物（git 忽略）
├── data/ · knowledge/            # 题库 seed/schema、检索金标、授权知识文档
├── scripts/                      # 迁移/题库/知识/安全/成本/备份/部署前检脚本
├── spikes/                       # M0 与真实联调 smoke（付费脚本默认不运行）
├── supabase/migrations/          # 0001–0009（RLS、Storage、埋点、账号删除审计、邮箱验证码、重置码 purpose）
└── docs/
    ├── screenshots/              # 真实界面截图
    ├── final-release-notes.md    # 最终发布说明、真实调用清单与验收清单
    ├── full-project-report.md    # 模块、数据、门槛、差距的完整报告
    ├── handoff.md                # 一页交接
    ├── progress.md               # 按任务追加的进度与验证记录
    ├── api-contract.md / architecture.md / deploy.md
    └── *-checklist.md / privacy-policy-draft.md / cost/calibration 模板
```

## 安全与隐私

- **密钥边界**：密钥只放 `backend/.env`、`frontend/.env` 或本机设置；前端只读三个 `VITE_*` 公开变量；仓库与文档不含密钥、token、ticket、signed URL 或完整转写/音频。`python scripts/security_scan.py` 只输出扫描结论。
- **数据隔离**：业务表（16 张，含 v2.54 的 `email_verification_codes`）启用 RLS 并撤销 anon/authenticated 直接权限；API 始终按已验证的 `user_id` 查询，跨用户返回 404；私有 `recordings` 桶使用本人目录策略与短期 signed upload。
- **邮箱验证码**：6 位数字验证码只保存绑定 `purpose/user_id` 的 HMAC-SHA256 哈希，10 分钟有效、最多 5 次尝试（原子计数）、60 秒重发冷却（事务 + advisory lock 串行化）与每小时上限；注册码（`purpose=signup`）与重置码（`purpose=reset`）互不通用，重置成功会消费该用户全部重置码与注册码；按客户端 IP 做 Redis 限流（注册 10/10 分钟、重发 15/10 分钟、验证 40/10 分钟、重置请求 10/10 分钟、重置确认 20/10 分钟；生产 Redis 不可用报 503，开发降级告警）；SMTP 使用系统 CA 校验证书（生产拒绝无 TLS）；不写日志、不在错误中回显；验证成功或重置成功后由后端调用 Supabase Admin 确认邮箱，前端再自动登录；前端不使用 Supabase 默认找回密码邮件，重置码仅由后端 SMTP 发出。
- **实时安全**：MOSS API Key 只在服务端握手 Authorization；浏览器使用 30 秒一次性 ticket，Redis `GETDEL` 单次消费；每用户 active 锁与限流；日志脱敏 ticket/token。
- **练习可用性与鉴权降级**：`POST /sessions`、上传授权与实时 ticket 的 Redis 限流均设 1.5 秒探测；开发环境 Redis 不可用告警放行（实时 ticket 返回 503 `REALTIME_UNAVAILABLE` 由前端立即降级），生产环境返回 503 `RATE_LIMIT_UNAVAILABLE`；数据库连接在限流通过后才创建。分析入队上限 3 秒，失败仍返回 202 并保留 `queued` job 由 reconciler 补偿。JWT 校验拉取 Supabase JWKS 为 4 秒 HTTP 超时、5 秒步骤上限与一次重试，失败返回可重试 503 `AUTH_VERIFICATION_UNAVAILABLE`（不返回 500），无效令牌仍 401；已获取的签名密钥在进程内缓存。
- **设备检测记忆**：仅保存 `passedAt`、峰值 dBFS 与录音 MIME 到本机 `aispeak-device-readiness-v1`（按规范化邮箱隔离，不含音频/转写/凭据）；权限 `denied`、离线、安全上下文/录音格式能力变化、存储损坏或练习麦克风失败即失效；不跳过真实浏览器授权，不在页面停留时保留麦克风轨道。
- **账号与数据删除**：录音可提前删除（Storage 对象删除 + DB `deleted` + 访问链接失效，文本报告保留）；账号删除要求输入 `DELETE_MY_ACCOUNT`，先写删除审计再删录音与 Auth 用户，保留 `{"status":"deleted"}` 审计记录，已删除账号旧 token 由 `get_current_user` 返回 401。
- **隐私边界**：本地收藏/反馈/活动/头像/设置按规范化邮箱隔离且不云同步；登录页提供未登录可读的隐私政策与数据处理说明（草案）；离线演示与真实服务状态在 UI 中明确区分，不用演示数据冒充真实结果。
- **不上传未授权内容**：官方考试 PDF 与未授权内容不得整份提交；题库只包含自建/授权内容与 provenance/license 字段，当前 10 套为已发布内容，剩余 40 套需另行确认。

## 当前已知限制（如实说明）

- **真实 MOSS**：已真实运行 5 个会话——2026-12-19 的 3 次（实时字幕、考官音频、断线重连复用 provider session、21 次 `playback.chunk.completed` 回执；第 3 次未收到 `playback.completed`，已在 `c558b63` 修复 `PcmPlayer.markDone` 键错位兜底）与 2026-12-22 的 2 次本地实时会话（25,158 ms / 26,791 ms，含实时字幕、考官语音、播放回执、`turns` 与 MOSS usage 入库，`change_voice` 固定女声无告警）；**未真实复现**用户打断（`response.interrupted` / `audio.stop`）与 `playback.stopped`。连续无停顿的假音频下 MOSS 只输出 backchannel “Mm.”，真实说话需在回答后停顿约 1–2 秒考官才会追问。
- **真实分析样本量**：2026-12-19 的 2 次 DeepSeek 分析（同一 4 子题、重复 TTS 答案的 TOEFL Interview 样本，含一次针对复练；当时 `dimensions=[]`、音素未评估、6 条引用、2 个优先改进）；2026-12-22 修复提示词后新增 2 次文字作答真实报告（IELTS Part 1，DeepSeek 1,572+739 / 1,739+778 tokens）与 1 次提示词直测，报告含三维度练习估计 6.5 / 6.5 / 6.5 + 发音与音素未评估（`pronunciation: null`）。样本量小，不代表全题型评分质量，也不构成 200 份人工校准。
- **题库规模**：当前 10 套（五族各 2 套），目标 50 套中的剩余 40 套尚未生成与审核。
- **未真实验证项**：真实硬件麦克风（本轮以 Edge WAV 采集设备验证）、Android/iOS 实机、真实用户邮箱/QQ 收件验收（已用本机 163 SMTP 向临时外部邮箱真实投递注册码与重置码并完成全链路；未用真实用户邮箱测试投递）、真实备份恢复、Docker 构建、生产部署、50 条实时 30 分钟负载、真实费率/预算/告警、人工校准（每考试 200 份、两名评分者）。公共 SMTP（163→QQ）投递可能延迟数分钟或被归入垃圾邮件，必要时改用 QQ 邮箱 SMTP 授权码；过期验证码/未验证账号定时清理、SMTP 发信期间释放数据库连接与每日成本硬停止已在 v2.61 完成并有单测。2026-12-22 已通过 Tunnelmole 临时公网预览完成真实账号登录/题库/设备检测/文字作答/报告冒烟（临时隧道不支持 WebSocket，实时语音在本地 4174 演示；依赖本机在线，非永久生产托管，详见 `docs/deploy.md`）。真实 SMTP 配置只保存在本机 `backend/.env`（git 忽略），仓库未包含授权码。
- **练习依赖**：完整实时字幕与异步分析需保持 Redis 7 与 `arq` worker 运行；开发环境缺 Redis 时会话创建/上传授权可降级、实时立即降级、分析 job 保持 `queued`，redis/worker 恢复后 reconciler 补偿。首次设备检测后本机记住结果，若浏览器本身被设置为每次询问或未勾选“记住此决定”，实际调用麦克风时仍会由浏览器弹窗确认一次，检测页/练习页已给出对应浏览器修复指引。
- **UI 截图**：均为真实本机界面，但使用无头 Edge 与路演演示测试账号，非额外视觉稿像素级验收。
- **License**：待项目所有者确认（仓库暂未创建 `LICENSE` 文件）。

## 文档导航

- [`PRD.md`](PRD.md)：产品与技术唯一总指引（含 §15 验收门槛与变更记录）
- [`docs/final-release-notes.md`](docs/final-release-notes.md)：最终发布说明、变更清单、前后对比、真实调用清单、验收清单与 push 前检查
- [`docs/full-project-report.md`](docs/full-project-report.md)：全项目实施报告（功能、架构、数据、测试、差距）
- [`docs/handoff.md`](docs/handoff.md)：一页交接与待用户操作
- [`docs/progress.md`](docs/progress.md)：逐任务进度、验证命令与结果
- [`docs/screenshots/`](docs/screenshots/)：真实界面截图
- [`docs/api-contract.md`](docs/api-contract.md)、[`docs/architecture.md`](docs/architecture.md)、[`docs/deploy.md`](docs/deploy.md)：接口、架构与部署说明
- [`docs/privacy-policy-draft.md`](docs/privacy-policy-draft.md)：隐私政策草案

## License

License 待定：仓库当前不包含 `LICENSE` 文件；在项目所有者明确开源/商用许可前，保留所有权利，请勿默认视为可再分发或商用。
