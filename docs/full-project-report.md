# AISpeak 全项目真实实施报告

## 0. 元信息

- 报告日期：2026-12-18。
- 当前分支/HEAD：`main` @ `b4b906e`（`test: 使用专用过期对象验证录音清理`）。后续文档提交只更新报告与 handoff，不改变功能基线。
- 环境：Windows x64；Node.js v26.15.0；uv 0.12.5；Python 3.11.16；FFmpeg 9.0.2；本机 Edge；Redis 7.0.15 便携版；Supabase 云端项目。Docker、pg_dump、pg_restore 当前不可用。
- 保密边界：本报告只记录变量名、路径、符号与脱敏实测结果，不含变量值、Authorization、ticket、signed URL、完整音频、完整转写或隐式思维链。
- 本轮新增实现均保持零 DeepSeek / Embedding / MOSS 调用；历史真实模型结果与本轮离线/真实 Supabase 验收分开描述。

### 最近一次验证命令与结果

| 命令 | 结果 |
|---|---|
| `cd backend && uv run pytest` | **51 passed** |
| `cd frontend && npm run test` | **31 passed** |
| `cd frontend && npm run build` | 通过；单文件 `dist/index.html` 约 1.19 MB |
| `cd frontend && npm run test:e2e:local` | **17 passed**；真实本机 Edge |
| `python scripts/check_env.py` | 前后端约定变量均“已设置”；未输出值 |
| `python scripts/security_scan.py` | 未发现常见密钥、数据库密码或私钥形状 |
| `python scripts/verify_rls.py` | 15 张 RLS 表在 anon/authenticated 下直读/写入均拒绝；public SECURITY DEFINER=0 |
| `python spikes/security_matrix_smoke.py` | 两用户 404/匿名 401、Storage、ticket、guided cancelled、strict interrupted 全通过；一次性对象和账号清理 |
| `python spikes/auth_me_smoke.py` | 真实登录、资料读写及 `/questions` 返回 10 套通过；limit=2 五页去重 |
| `python spikes/multi_response_smoke.py` | Interview 4 问前 3 项 recording、最后 processing，最终 unscorable，无 DeepSeek |
| `python spikes/account_delete_smoke.py` | 一次性账号 202/audit_id、token 401、admin_id=NULL、签名失效 |
| `python spikes/expired_recording_cleanup_smoke.py` | 仅指定过期 recording ID，Storage 删除、DB deleted、签名失效 |
| `python scripts/backup_restore_preflight.py backup` | 只读通过；pg 工具缺失，未导出 |
| `python scripts/backup_restore_preflight.py restore --dump <临时SQL> --target aispeak_restore_check` | 格式/隔离检查通过；未创建数据库、未恢复 |
| `python scripts/docker_preflight.py` | 静态检查通过；本机无 Docker，未构建 |
| `python scripts/calibration_metrics.py` | 空样本明确拒绝评分闸门结论 |
| `python scripts/cost_report.py` | 输出真实 session usage；所有金额保持“单价未确认” |
| `curl /api/v1/health/ready` | 200；只查 Postgres/Redis |

## 1. 结论摘要

### 当前可以直接使用

1. **离线演示**：`frontend/dist/index.html` 可直接用 Edge 打开，支持 hash 深链、本地登录演示、题库、示例报告、个人中心、收藏和静态考官回退。
2. **本机真实服务**：配置 `backend/.env`、`frontend/.env` 后，可运行 FastAPI、arq、Redis 和 Vite，使用真实 Supabase Auth、题库、上传、异步分析和报告。
3. **已有真实闭环证据**：历史上传→FasterWhisper→RAG→DeepSeek→报告→复练已成功；可见 Edge + WAV 采集设备完成两次真实报告，报告各有 1 个亮点、3 个改进、6 条合法引用。
4. **本批新增可验证能力**：两用户/RLS/Storage 安全矩阵、三次重连、取消/中断、strict 输出抑制、播放回执、离线浏览器验收、成本/校准模板、30 天清理、Docker/备份预检、4 套现有 draft 的 16 个自建 TTS 音频，以及多子题逐项状态机、guided 回放重录、重连播放器释放、首次设备守卫、真实 History、422 合同、题库分页、账号删除审计和专用过期对象清理。

### 会降级或存在明确限制

- MOSS 不可用时，前端最多重连三次，然后提示切换录音上传分析；不会伪造实时字幕或恢复成功。
- 普通 Edge 真实麦克风两次历史录音均为 -91 dB，系统判为 unscorable；新设备检测会阻止静音输入进入正式练习。
- 没有声学评估依据时，发音显示“未评估”，不从文本推断发音分；没有完整四维时不输出 IELTS 总分，section band 始终为空。
- 服务未连接时只显示明确标注的本地演示；离线文件不表示 Supabase、FastAPI、MOSS 或 DeepSeek 已连接。
- `PracticeView` 已按 seq 完成多子题 prep/listen/speak/upload；本轮 L&R 7 句与 Interview 4 问均以短音频进入 unscorable，避免付费分析，但不等于真实 DeepSeek 多子题报告已验收。

### 尚未完成或不能宣称通过

- 真实 MOSS 插话、真实断网重连、50 条实时 30 分钟负载未执行；本轮只完成零付费实现和合约测试。
- 真实硬件麦克风、真实移动设备、真实邮件确认、真实备份恢复、真实 Docker 构建未通过。
- 五个任务族目前各 2 套，共 10 套，不是最终 50 套；剩余 40 套只有估算，未生成。
- 每考试 200 份样本、两名评分者、真实单价/预算/联系人未提供；没有评分上线或商业成本结论。
- 剩余 40 套题库未生成，仍需用户确认范围、审题人和 license；不自动批量扩写。
- 未公开部署、未邀请 20–50 人试点、未执行 `git push`。

## 2. 需求与发布门槛矩阵

状态含义：**通过**＝有实现和对应真实证据；**部分**＝只有实现、离线测试或部分场景；**未完成**＝没有足够实现/证据。

### P0 产品需求

| 需求 | 实现位置与关键符号 | 状态 | 证据 |
|---|---|---|---|
| Supabase Auth 与资料 | `backend/app/core/security.py::get_current_user`；`api/v1/me.py::{read_profile,update_profile}`；`frontend/src/stores/auth.ts` | 通过（邮件确认流程除外） | `spikes/auth_me_smoke.py` 真实登录、GET/PATCH 通过 |
| 题库 published/current | `api/v1/questions.py::{list_questions,get_question}`；`scripts/{validate_questions,import_questions}.py` | 部分 | 真实返回 10 套；五族各 2 套，距离 50 套尚缺 40 套 |
| 自建内容与 license/provenance | `data/questions_seed.json`；`data/questions_seed.schema.json`；`scripts/generate_prompt_audio.py` | 部分 | 16 个本地 TTS 音频、2 个抽样公开音频 200；human_review=pending |
| 设备检查与真实音量 | `frontend/src/views/DeviceCheckView.vue::runChecks` | 部分 | AnalyserNode 实测、5 秒试录、权限拒绝 Playwright 通过；真实硬件仍未通过 |
| 会话与规则快照 | `api/v1/sessions.py::{create_session,build_rules_snapshot,session_payload}` | 通过 | 创建幂等、服务端计时、真实会话恢复；`/practice/new` 修复 UUID 冲突 |
| 取消与 strict interrupted | `api/v1/sessions.py::cancel_session`；`PracticeView.vue::{loadSession,exitPractice}` | 通过（零付费范围） | 真实 guided cancelled、strict refresh interrupted、重复取消幂等、后续 upload-url 409 |
| 私有上传与提交 | `api/v1/uploads.py::{create_upload_grant,submit_response}`；`services/storage.py` | 通过 | signed WAV/WebM、SHA-256、25 MiB、空文件/伪造 MIME/路径/过期签名实测 |
| 异步 worker | `workers/analysis.py::{analyze_session,reconcile_queued_jobs}` | 通过（历史真实闭环） | 条件抢占、锁、attempt 执行 ID、cron 补偿、dead-letter；历史真实报告 |
| 本地 ASR | `services/transcription.py::FasterWhisperAsrAdapter` | 通过 | small 模型真实英文 WAV 转写；Mock 仅显式测试 |
| RAG 与证据校验 | `services/rag.py::{EmbeddingClient,RagService}`；`services/scoring.py::validate_candidate` | 通过 | 8 文档/16 块、Recall@5=100%、MRR=0.95；连续子串与引用白名单测试 |
| DeepSeek 报告 | `integrations/deepseek.py::DeepSeekAnalyzer`；`models/report.py::AnalysisCandidate` | 通过（历史调用） | 两份可见浏览器报告各 1 亮点/3 改进/6 引用；usage 1573+658、1565+678 tokens |
| 报告/复练/反馈 | `api/v1/reports.py::{list_reports,get_report,retry_session,submit_feedback}` | 通过 | retry_of_session_id 正确，旧报告保留；报告评分反馈接口存在 |
| 实时 ticket 与 WS | `core/realtime_tickets.py`；`api/v1/realtime.py`；`integrations/moss_live.py` | 部分 | 单次 ticket、active 锁、真实开始/停止和 usage 已有；真实插话/断网重连未执行 |
| 三次重连与降级 | `frontend/src/audio/realtime.ts::RealtimeReconnect`；`PracticeView.vue::{startRealtime,connectRealtime}` | 部分 | 3 项 Vitest、主动停止抑制；真实 MOSS 断网未执行 |
| 播放完成/打断回执 | `frontend/src/audio/PcmPlayer.ts::{stop,completeIfPlayed}` | 部分 | Vitest 覆盖 completed/stopped/去重；真实 MOSS 插话未执行 |
| strict 无 AI 追问 | `api/v1/realtime.py::{is_strict_monologue,examiner_prompt}`；`integrations/moss_live.py::moss_to_browser` | 通过（合约层） | 后端丢弃 strict AI 音频/字幕测试通过；预录音频另有 L&R 一次限制 |
| 额度与限流 | `services/quotas.py`；`core/rate_limit.py`；`api/v1/me.py::read_quota` | 通过 | 每月 3 分析、2×5 分钟实时、60 秒 user 限流；侧栏真实 1/3 |
| 埋点 | `services/analytics.py::{anonymous_key,record_event}`；`0005_analytics.sql` | 通过 | 白名单、嵌套/敏感字段拒绝测试；RLS 直读拒绝 |
| 录音删除与过期 | `api/v1/reports.py::delete_recording`；`workers/analysis.py::cleanup_expired_recordings` | 通过（专用对象范围） | 提前删除/签名失效通过；新上传 30 天、每日清理有单测；only_recording_id 专用对象集成清理通过，未对现有录音执行 |
| 账号删除 | `api/v1/me.py::delete_account`；`core/security.py::get_current_user`；`0007_account_deletion_audit.sql` | 通过（一次性账号） | 202/audit_id、token 401、admin_id=NULL、审计 deleted、签名失效；未触碰真实数据 |
| 收藏/头像/热力图/活动 | `frontend/src/stores/{favorites,auth,activity}.ts`；`components/PracticeHeatmap.vue` | 通过（本地演示边界） | 29 项 Vitest、375/390 横滚、20 次路由循环、迁移边界测试 |
| 离线单文件 | `frontend/vite.config.ts::viteSingleFile`；hash router | 通过 | Playwright file:// 深链、示例报告、profile、无 WebGL 通过 |

### PRD §15.3 发布门槛

| 门槛 | 状态 | 当前证据与缺口 |
|---|---|---|
| IELTS 与 TOEFL 各 10 套、版权审核 | 部分 | 当前 IELTS 6 套、TOEFL 4 套，合计 10 套；五族各 2 套。最终应为五族各 10 套；审核人仍需确认 |
| 两条主链路及失败路径真实浏览器 | 部分 | guided WAV 上传闭环、L&R 7/Interview 4 逐项 unscorable 与多项失败路径通过；真实 DeepSeek 多子题报告和真实硬件未齐 |
| MOSS 打断、回执、重连和 usage 对账 | 部分 | usage 已入库，回执/重连为离线测试；真实插话和断网未执行 |
| 报告证据、合法引用、无单题 section band、无文本音素分 | 通过 | `validate_candidate`、真实报告与“发音未评估”证据一致 |
| 异步幂等、跨用户、删除/过期与日志脱敏 | 通过（专用范围） | 幂等/跨用户/删除/脱敏通过；only_recording_id 专用过期对象 Storage/DB 集成清理通过 |
| 50 并发性能或明确降低容量 | 部分 | 50 并发健康检查 2645 次成功、P95=0.625s；50 条实时 30 分钟未执行，试点容量尚不能定 |
| §6.7 评分校准 | 未完成 | 只有模板、空样本拒绝和人数/样本数测试，无人工校准集 |
| 真实成本、免费预算与告警 | 未完成 | 真实 usage 已汇总，单价/预算/告警/联系人未配置 |
| 隐私、同意、license、备份恢复、事故联系人 | 部分 | 草案/模板/只读预检有；正式同意、真实恢复和联系人未齐 |
| UI 截图/录屏转视觉清单并核对桌面移动 | 部分 | 五种宽度自动断言与人工抽查通过；未提供额外视觉稿，真实移动设备未测 |
| 官网多尺寸、导航、无 JS、reduced-motion | 部分 | Playwright 与 reduced-motion 截图通过；无 JS 全站人工复核仍需补 |
| Three.js 回退、后台暂停、资源释放、strict 无追问 | 通过（本机范围） | 无 WebGL、20 次路由循环、cleanup、strict 合约测试通过 |
| 热力图与活动计时 | 通过（本机范围） | 单测覆盖边界/隐藏/失焦/跨日/损坏 storage；移动横滚通过 |
| dist file:// 与桌面/移动真实主链路 | 部分 | file:// 完整验收通过；桌面 WAV 主链路通过，真实移动主链路未测 |

## 3. 功能清单

| 功能 | 实现与真实状态 | 主要限制 |
|---|---|---|
| 公开官网 | `LandingView.vue` 九段暖色内容、登录态导航、公开示例报告；桌面/移动与 reduced-motion 验收通过 | 未提供额外视觉稿；无 JS 全站复核仍需补 |
| 登录注册 | `LoginView.vue` + `stores/auth.ts` 支持 Supabase 登录/注册、自动续期和本地演示 | 真实邮件确认未验收；无角色路由 |
| 题库 | `QuestionsView.vue` + `api/questions.ts` 支持筛选、搜索、收藏、模式选择和 10 套真实题目 | `next_cursor` 已逐页消费并去重；目标 50 套未完成 |
| 设备检测 | `DeviceCheckView.vue::runChecks` 检查安全上下文、真实输入峰值、语音合成、在线状态、MediaRecorder，支持 5 秒试录回放 | 网络检查不等于后端 ready；语音合成接口不等于实际可听音量；首次 `/practice/new` 已有 deviceReady 守卫 |
| 上传分析练习 | `PracticeView.vue` + `api/practice.ts` 创建/恢复会话、规则计时、逐项 MediaRecorder、signed upload、submit | L&R 7/Interview 4 逐项 unscorable 已验收；真实 DeepSeek 多子题报告未执行 |
| 实时练习 | `RealtimeReconnect`、`startCapture`、`replacePcmPlayer`、MOSS 服务端代理 | 真实插话/断网未验收；旧 PcmPlayer 替换前已统一 close |
| 分析页 | `AnalysisView.vue` 2–10 秒退避，只显示真实 processing/completed/failed/unscorable | 只提供粗粒度状态，不是逐步真实进度 |
| 报告 | `ReportView.vue` 显示指标、维度、证据、引用、转写、复练、收藏、评分和免责声明 | 真实报告加载失败会明确回退演示，需注意标识；没有声学发音分 |
| 复练 | `retry_session` 创建新会话，保留旧报告和 retry_of/焦点 | 多子题复练使用相同逐项状态机，真实多子题评分未执行 |
| 历史 | `HistoryView.vue` 接入真实 `GET /reports`，真实指标与本地演示分区 | 演示 compare 不用于真实账号；加载失败不替换演示数据 |
| 收藏 | `stores/favorites.ts` 本地去重持久化，支持 question/report/expression | 不云端同步，也不按用户分区 |
| 热力图与活动 | `stores/activity.ts` 仅计聚焦可见的设备/练习/报告活动；迁移、跨日、提交 ID 去重 | 演示历史与真实当天并存；sub-minute 余量仅内存，刷新舍去 |
| 个人中心 | `ProfileView.vue` 提供头像、活动、收藏、设置、导出/删除入口和反馈 | 设置部分只存组件状态；导出示例文本、录音/账号删除具演示性质，不能当真实删除 |
| 反馈 | `stores/feedback.ts` 本地记录并标“已记录·演示”；报告评分另有真实 API | 通用反馈不发送，不能当客服工单 |
| 离线单文件 | `vite-plugin-singlefile` + hash history；file:// 深链、示例报告和 profile 通过 | 离线练习没有本地执行分支，只能浏览、设备检查和查看演示报告 |

## 4. 前端解析

### 路由、布局与守卫

- `router/index.ts` 使用 `createWebHashHistory`：`/`、`/login` 为 bare；`/practice/:sessionId`、`/analysis/:sessionId` 为 focused；其余学习页使用 AppShell。
- `beforeEach` 等待 `auth.initialize()`，保护页未登录时保存完整 redirect；登录用户再访问 `/login` 时跳回目标。`redirectTarget` 只接受 `/` 开头字符串。
- `App.vue` 根据 `meta.bare/meta.focused` 选择布局，并等待 `route.matched` 再渲染，避免初始空壳。
- `/practice/new` 已完成 `practice.deviceReady` 守卫，未完成设备检测会重定向 `/device-check`；已有 UUID 保留恢复与 strict interrupted 语义。

### Pinia 与本地持久化

- `useAuthStore`：Supabase/本地演示模式、checking/connected/unavailable 状态、8 秒初始化超时、登录注册、头像和 `isRealSession`。
- `usePracticeStore`：选题、模式、复练焦点、deviceReady；初始默认题为本地 mock。
- `useFavoritesStore`、`useFeedbackStore`：本地收藏和演示反馈。
- `useActivityStore`：只计白名单活动，处理隐藏/失焦/idle、自然日、v1→v2 迁移和提交去重。

| localStorage key | 内容 |
|---|---|
| `aispeak-auth-v1` | 本地演示身份，退出删除 |
| `aispeak-avatar-v1` | 按 email 分区的头像映射 |
| `aispeak-favorites-v1` | 本地收藏 |
| `aispeak-feedback-v1` | 本地反馈 |
| `aispeak-practice-activity-v2` | 活动天数和完成 ID |
| `aispeak-practice-activity-v1` | 旧活动，迁移后删除 |

Supabase 另用 `persistSession:true` 管理真实会话；收藏、反馈、活动不云同步，也不按真实用户隔离。

### API 封装与真实/演示切换

- `api/client.ts::api<T>` 每次读取 Supabase session，添加 Bearer，统一 `/api/v1`、204 和 problem 错误。
- `api/questions.ts::fetchAllQuestions` 逐页消费 `next_cursor` 并按 ID 去重，全部成功后才使用 server 题库。
- `api/practice.ts` 覆盖 quota、会话创建/读取/取消、上传、报告、重试、删除和反馈；`deleteRecording` 当前没有前端调用者。
- `isRealSession` 要求 Supabase configured + connected + user，控制真实额度、realtime 和状态文案。
- `QuestionsView` 请求失败才使用明确标注的 mock 题库；`/report/demo-report` 始终为演示，真实报告失败也回退演示。
- **练习/上传/分析没有本地执行分支**：`PracticeView` 总是创建/读取服务端会话并提交 API。因此本地演示可浏览、设备检查和看示例报告，但不能完成离线练习。

### 音频与 Three.js

- `startCapture.ts` 采集单声道处理音频，AudioWorklet 重采样为 16kHz、20ms/640-byte PCM，socket OPEN 才发送；cleanup 停止轨道/节点/AudioContext。
- `PcmPlayer` 以 48kHz PCM16→Float32 排队播放，发送 chunk/final completed 和幂等 stopped 回执。
- `RealtimeReconnect` 默认 500/1000/1500ms 三次退避，成功后重置连续失败次数；耗尽继续 MediaRecorder。
- `replacePcmPlayer` 在每次重连替换前 await close 旧实例，连续替换不会累积 AudioContext。
- `AvatarScene` 使用程序化 Three.js 人物与电脑，不下载模型；动画只表示语义状态，不是音频振幅或真实传输证明。
- `AvatarScene.cleanup()` 幂等释放 RAF、observer、监听器、geometry/material/renderer；WebGL 失败显示静态考官。

## 5. 后端解析

### 模块结构

- `app/main.py`：FastAPI 实例、CORS、安全响应头、`application/problem+json`、Uvicorn ticket/token 日志脱敏。
- `app/core/`：配置、JWKS/当前用户、Supabase admin、JSONB 归一化、Redis ticket、限流。
- `app/api/v1/`：健康、资料/额度、题库、会话、上传、报告、实时接口。
- `app/services/`：Storage、音频质检、ASR、RAG、评分、额度、埋点。
- `app/integrations/`：DeepSeek 与 MOSS 协议适配。
- `app/workers/analysis.py`：arq 条件抢占、实际分析、重试补偿和过期清理。

### REST/WS 一览

统一前缀 `/api/v1`；除健康检查外，业务接口都要求 Supabase JWT。资源查询绑定验证后的 `current_user.id`，跨用户按 404 处理。

| 方法/路径 | 关键符号 | 幂等与错误边界 |
|---|---|---|
| GET `/health/live` `/health/ready` | `health.py::{live,ready}` | ready 只查 DB/Redis，失败 503 `UPSTREAM_UNAVAILABLE` |
| GET/PATCH `/me` | `me.py::{read_profile,update_profile}` | 本人资料；PATCH `extra=forbid`，role 不可写 |
| GET `/me/quota` | `me.py::read_quota` | 从当月 usage_events 计算分析/实时剩余量 |
| GET `/questions` `/questions/{id}` | `questions.py::{list_questions,get_question}` | 仅 published/current；不返回 reference_answer |
| POST `/sessions` | `sessions.py::create_session` | `Idempotency-Key` 必填；同用户同 key 返回原会话；published/mode/quota 校验 |
| GET `/sessions/{id}` | `sessions.py::{get_session,session_payload}` | owner 404；返回规则、题目显示元数据、response/recording/report |
| POST `/sessions/{id}/cancel` | `sessions.py::cancel_session` | exit/refresh；strict→interrupted，其他→cancelled；重复成功，非法终态 409 |
| POST `/sessions/{id}/realtime-ticket` | `realtime.py::create_realtime_ticket` | owner/状态/额度/限流/active 校验；30 秒单次 ticket，并发 429 |
| WS `/ws/realtime/{session_id}` | `realtime.py::realtime` | ticket GETDEL；4401 无效、4404 会话不存在；active 释放和队列 drain |
| POST `/responses/{id}/upload-url` | `uploads.py::create_upload_grant` | owner/会话/响应状态/MIME；路径 `{user}/{session}/{response}.{ext}` |
| POST `/responses/{id}/submit` | `uploads.py::submit_response` | 事务内对象下载、非空/≤25 MiB/SHA-256；唯一 DB job；attempt arq ID |
| GET `/reports` | `reports.py::list_reports` | 本人 cursor 分页、筛选 |
| GET `/reports/{id}` | `reports.py::get_report` | owner 404；记录 report_viewed，不泄漏他人内容 |
| POST `/sessions/{id}/retry-analysis` | `reports.py::retry_analysis` | 仅 failed；数据库 job 复用、arq attempt+1，避免旧 result 吞重试 |
| POST `/sessions/{id}/retry` | `reports.py::retry_session` | 仅 completed；新 Idempotency-Key、新 session、retry_of 和焦点维度 |
| DELETE `/recordings/{id}` | `reports.py::delete_recording` | owner 404；Storage 删除后标 deleted，文本报告保留 |
| POST `/reports/{id}/feedback` | `reports.py::submit_feedback` | owner；rating 1–5、comment ≤2000；埋点不发送评论 |

通用错误映射位于 `app/main.py::ERROR_CODES`：400 `RECORDING_INVALID`、401 `UNAUTHENTICATED`、403 `FORBIDDEN`、404 `NOT_FOUND`、409 `SESSION_STATE_CONFLICT`、429 `RATE_LIMITED`、503 `UPSTREAM_UNAVAILABLE`。`RequestValidationError` 另由 `validation_problem` 统一返回 422 `VALIDATION_ERROR`、request_id 和 retryable=false，不回显原始输入。

账号删除由 `api/v1/me.py::delete_account` 实现：要求 `DELETE_MY_ACCOUNT`，先写审计并清理本人录音，再删除 Auth 用户；`0007_account_deletion_audit.sql` 使 admin_id 可空且 ON DELETE SET NULL。`core/security.py::get_current_user` 每次 JWT 验证后检查删除审计，旧 token 返回 401。

### arq worker 与状态一致性

- `analyze_session` 只抢占全部 responses 已 submitted 且未超 max_attempts 的 job。
- 分布式锁 `analysis:{session_id}` 防并发；已有报告直接成功，避免重复计费。
- arq 执行 ID 为 `{database_job_id}:attempt:{attempt_count+1}`；同次投递幂等，新尝试不被旧 `arq:result` 吞掉。
- 暂时性上游错误指数退避+jitter；最终失败 dead-letter；cron 每 30 秒补偿 queued。
- `session.closed` 不覆盖 cancelled/interrupted/completed/failed/unscorable。
- `cleanup_expired_recordings` 每日 03:17 扫描最多 100 个到期对象，先删 Storage 再标数据库 deleted；失败保留下次重试。本轮未对现有录音执行。

### 第三方集成

| 集成 | 位置 | 真实行为 |
|---|---|---|
| MOSS-Live 1.1 | `integrations/moss_live.py::{open_moss_session,browser_to_moss,moss_to_browser}` | Authorization 仅服务端；16kHz 上行/默认 48kHz 下行；只转发 PCM 和白名单回执；strict 禁止 AI 输出 |
| FasterWhisper | `services/transcription.py::FasterWhisperAsrAdapter` | 本地 small 模型在线程转写；MockTranscriptAdapter 只用于显式测试 |
| DeepSeek `deepseek-flash` | `integrations/deepseek.py::DeepSeekAnalyzer` | JSON Output、thinking disabled、temperature=0、45 秒 timeout；429/5xx/连接错误可重试 |
| BGE-M3 Embedding | `services/rag.py::EmbeddingClient` | 1024 维强校验；`match_knowledge_chunks` 混合检索，默认 6 块 |
| Supabase | `core/security.py`、`core/supabase.py` | JWKS ES256/RS256 验证；Storage admin 只在后端，私有录音 bucket |

### 评分与证据规则

- `validate_candidate` 要求 strength/improvement evidence 经空白归一后仍是最终转写连续子串；citation_ids 必须属于本次检索集合。
- `AnalysisCandidate` 禁止额外字段，恰好 1 个 strength、1–3 个 improvements。
- IELTS 只有四个有效维度才按 `ROUND_HALF_UP` 计算 0.5 步长练习估计；TOEFL 只有 11 个有效项目分才求 raw total。
- section band 始终 null；没有声学服务时发音维度未评估，不从文本推断。
- `objective_metrics` 只计算时长、英文词数和 WPM；音频实际解码/音量由 `services/audio.py::inspect_audio` 负责，流式 WebM 缺 duration 时使用解码时间戳。

## 6. 数据层

### Migration 顺序与回滚注意

1. `0001_init.sql`：extensions schema、vector/pg_trgm、13 张业务表、索引、`match_knowledge_chunks`、RLS 与 revokes。
2. `0002_storage.sql`：私有 recordings 桶和本人目录策略。
3. `0003_feedback.sql`：report_feedback 与本人 SELECT/INSERT。
4. `0004_recording_upload_state.sql`：upload_status，提交前 byte_size/duration/sha256 可空及约束。
5. `0005_analytics.sql`：匿名事件与 RLS/revokes。
6. `0006_question_prompts.sql`：公开自建题目音频桶。
7. `0007_account_deletion_audit.sql`：账号删除审计 admin_id 可空且 ON DELETE SET NULL，删除用户后仍保留审计。

必须按数字顺序执行。不要在未备份的生产库直接重放：早期 migration 包含建表/函数/策略替换；0004 放松部分元数据非空约束，不能简单降级；0006 是公开内容桶，改成私有可能破坏前端音频 URL。`import_questions.py` 已改为 `question_id+seq` upsert，只清理无历史响应引用的子题，避免 FK 破坏。

### 表、用途与 RLS

所有 15 张应用表均启用 RLS，anon/authenticated 被撤销直接表权限；下列 SELECT/INSERT policy 不等于向这些角色重新 GRANT，后端使用受控数据库角色。`scripts/verify_rls.py` 已验证直读/写入拒绝。

| 表 | 用途与关键字段 | 命名策略/访问边界 |
|---|---|---|
| `profiles` | 本人目标、反馈语言、role；`id→auth.users.id` | `profiles_select_own`，后端 PATCH 禁止 role |
| `questions` | slug 唯一、exam/version/task、rubric/content、source/license/status | 后端只读 published/current |
| `question_items` | `(question_id,seq)` 唯一，提示/音频/expected/prep/speak | 后端按父题读取；upsert 保历史 |
| `practice_sessions` | user/question/retry、mode/status/rules/rubric/prompt/failure；`(user_id,idempotency_key)` 唯一 | `sessions_select_own`；API owner 404 |
| `responses` | session/item/seq、transcript/metrics/status | `responses_select_own` 经所属 session |
| `recordings` | response/storage_path 唯一、MIME/大小/SHA/时长/expires/deleted/upload_status | 私有 Storage + 后端 owner 查询 |
| `turns` | realtime turn、role/text/final/revision；`(session_id,seq,revision)` 唯一 | 后端事件写入，不直接开放 |
| `reports` | session 唯一、scope/scores/metrics/evidence/citations/model versions | `reports_select_own` 经所属 session |
| `analysis_jobs` | `(session_id,job_type)` 唯一、attempt/run_after/lock/error | worker 条件更新 |
| `usage_events` | user/session/provider/event/quantity/unit/cost/provider_usage | 后端 usage 查询，无公开 DML |
| `admin_audit_logs` | admin/action/target/detail | 仅管理审计，无客户端直读 |
| `knowledge_documents` | `(checksum,rubric_version)` 唯一、source/license/status/effective date | 授权内容，后端读取 |
| `knowledge_chunks` | document/chunk/content_hash 唯一、1024 维 embedding | 混合检索函数与后端读取 |
| `report_feedback` | report/user/rating/comment | `report_feedback_select_own`、`report_feedback_insert_own` |
| `analytics_events` | user 可空、anonymous key/event/properties | 白名单事件，无客户端直读 |

`match_knowledge_chunks` 为 SECURITY INVOKER，同样撤销 public/anon/authenticated 执行权限；无 public SECURITY DEFINER。

### Storage

- `recordings`：私有、25 MiB，允许 webm/ogg/wav/mpeg。路径 `{user_id}/{session_id}/{response_id}.{ext}`；`recordings_insert_own_folder`、`recordings_select_own_folder` 要求首段等于 `auth.uid()`。signed upload 1 小时、录音 30 天，支持提前删除和每日过期清理。
- `question-prompts`：公开、10 MiB，允许 wav/mpeg/ogg。路径 `{question.slug}/{item.seq}.wav`，只存自建发布内容；无公开写策略，上传仅后端 secret。前端读取 `/storage/v1/object/public/question-prompts/...`。

### Redis 与 ARQ key

| key/名称 | 规则 |
|---|---|
| `rate:{scope}:{user_id}` | 60 秒窗口，scope=sessions/realtime-ticket/upload，默认 30 次 |
| `realtime_active:{user_id}` | NX 创建、60 秒 TTL，30 秒刷新，断开/错误释放 |
| `ws_ticket:{sha256(ticket)}` | 30 秒 TTL、NX，GETDEL 单次消费，不存明文 ticket |
| `analysis:{session_id}` | worker 分布式锁，90 秒 timeout |
| ARQ `analyze_session` | 执行 ID `{analysis_job_uuid}:attempt:{attempt_count}`；ARQ 内部 TTL 未显式配置，job_timeout=90 不是 key TTL |

Compose 启用 appendonly 和 `redis-data` 卷；Redis 不是 session/report 的唯一事实源，Postgres 才是。

## 7. 配置变量（只列名称）

当前 `check_env.py` 显示以下约定变量均已设置且非空；这里不记录任何值。

| 端/类型 | 变量名与作用 |
|---|---|
| 后端必需、无代码默认 | `SUPABASE_URL`（项目地址）、`SUPABASE_PUBLISHABLE_KEY`（公开 key）、`SUPABASE_SECRET_KEY`（后端 secret）、`DATABASE_URL`（Postgres）、`MOSS_API_KEY`、`DEEPSEEK_API_KEY`、`EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL` |
| 后端可选/有默认 | `ENVIRONMENT`、`REDIS_URL`、`MOSS_WS_URL`、`MOSS_MODEL`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL`、`EMBEDDING_MODEL`、`EMBEDDING_DIM`、`WHISPER_MODEL_PATH`、`CORS_ORIGINS` |
| 前端 | `VITE_SUPABASE_URL`、`VITE_SUPABASE_PUBLISHABLE_KEY`（在线必需，空则本地演示）、`VITE_API_URL`（有开发默认） |
| 测试专用 | `M0_RUN_SIGNED_UPLOAD`（只控制 spike 签名上传授权，当前未设置） |
| 镜像/Compose | `PYTHONDONTWRITEBYTECODE`、`PYTHONUNBUFFERED`、`UV_LINK_MODE`；Compose 覆盖 API/worker 的 `REDIS_URL` |

后端 secret 绝不下发前端；前端只允许三个 `VITE_*` 变量。生产还需单独确认邮件、真实费率/预算/事故联系人等配置，不得把当前开发 CORS 当作生产配置。

## 8. 部署与运维

### 本机启动

```bash
# 后端依赖
uv sync --project backend --frozen

# API（在 backend 目录）
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# arq worker（另一个终端，在 backend 目录）
uv run arq app.workers.analysis.WorkerSettings

# 前端（在 frontend 目录）
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Redis 当前使用项目外 `C:\Users\45441\Desktop\redis-portable` 的 WSL 便携安装，监听 `127.0.0.1:6379`。已有库和可执行文件时，可用以下命令启动，无需管理员权限：

```bash
MSYS2_ARG_CONV_EXCL='*' wsl -e bash -lc 'LD_LIBRARY_PATH=/mnt/c/Users/45441/Desktop/redis-portable/root/usr/lib/x86_64-linux-gnu /mnt/c/Users/45441/Desktop/redis-portable/root/usr/bin/redis-server --bind 127.0.0.1 --port 6379 --daemonize yes --pidfile /mnt/c/Users/45441/Desktop/redis-portable/redis.pid --logfile /mnt/c/Users/45441/Desktop/redis-portable/redis.log --dir /mnt/c/Users/45441/Desktop/redis-portable/data --save "" --appendonly no'
```

启动后先检查 `/api/v1/health/ready`，再打开 `http://127.0.0.1:5173/`。worker 现在包含每日过期清理，运行前应确认该保留策略适用于目标环境；不得把它用于未授权真实数据清理。

### Docker 与生产要求

- `backend/Dockerfile` 使用 Python 3.11 slim、FFmpeg、uv frozen/no-dev；`docker-compose.yml` 分 api/worker/redis，Redis 使用持久卷。
- `scripts/docker_preflight.py` 已验证 Dockerfile、Compose、`.dockerignore`、变量名和 lockfile；当前没有 Docker，**未实际构建或启动容器**。
- 生产必须使用支持长连接的 API/worker 环境，不能用短寿命 Serverless 承载 WebSocket；配置真实 HTTPS/WSS 域名和超时。
- `Settings` 在 production 拒绝 localhost/127.0.0.1 CORS；CORS 只允许真实前端域名。
- 生产启用 HSTS、私有 recordings、短期签名、RLS、邮件验证、限流和成本硬停止；secret 只从后端环境读取。

### 健康、日志与备份

- `/health/live` 只表示进程存活；`/health/ready` 只探测 Postgres/Redis，不调用付费模型。
- Uvicorn access/error 日志使用 `SensitiveLogFilter` 对 ticket/token/access_token 查询参数脱敏；不得另加打印 Authorization、完整转写或音频的日志。
- `backup_restore_preflight.py backup` 使用只读事务；当前 pg_dump/pg_restore 缺失。
- `backup_restore_preflight.py restore --dump <path> --target aispeak_restore_<name>` 只验证转储格式/目录与目标隔离；未创建数据库、未恢复数据。正式备份加密和真实恢复演练必须另行授权。

## 9. 测试体系与真实证据

### 自动化单元/合约测试

| 文件 | 主要覆盖 |
|---|---|
| `backend/tests/test_health.py` | live/ready 与依赖失败 |
| `test_security.py` | JWKS 算法、issuer/audience/exp/sub |
| `test_me.py` | 资料字段与 role/extra 禁止 |
| `test_questions.py` | published/current 与 JSONB 映射 |
| `test_deepseek.py` | JSON、thinking disabled、temperature=0、重试类型 |
| `test_scoring.py` | 连续证据、引用白名单、IELTS half-up、TOEFL raw、WPM |
| `test_reports.py` | 报告 payload 与重试焦点 |
| `test_rate_limit.py`、`test_quotas.py` | user 限流和月度额度 |
| `test_realtime_tickets.py` | 单次 ticket、绑定、TTL、active 刷新/释放 |
| `test_realtime_contract.py` | PCM/action 白名单、strict AI 输出抑制、guided 允许追问 |
| `test_audio.py` | 真实 WAV、无效/短/静音、WebM 无元数据时长 |
| `test_analytics.py` | 稳定匿名 key、敏感/嵌套字段白名单 |
| `test_security_headers.py` | nosniff/DENY/CSP/HSTS、CORS、生产 localhost 拒绝、日志脱敏 |
| `test_practice.py` | 规则快照、MIME、arq attempt ID、过期删除顺序 |
| `test_backup_preflight.py` | 转储格式、空文件、隔离目标 |
| `test_calibration.py` | 199/200 样本和 1/2 评分者边界 |
| `test_cost_report.py` | 完整确认单价才计费，缺项不估 |
| `test_docker_preflight.py` | 当前 Docker 资产静态检查 |
| `frontend/src/tests/activity.test.ts` | 活动色阶/隐藏/失焦/跨日/迁移/损坏 storage/去重，含秒级边界 |
| `frontend/src/tests/avatar.test.ts` | 头像预设、邮箱映射、上传与持久化 |
| `frontend/src/tests/localStores.test.ts` | 本地收藏/认证等 store |
| `frontend/src/tests/realtime.test.ts` | 重连恢复、三次上限、主动停止 |
| `frontend/src/tests/pcmPlayer.test.ts` | chunk/final completed、stop 去重和 played_audio_ms |

### 真实联调与浏览器证据

- `spikes/security_matrix_smoke.py`：真实 Supabase 两用户、API、Storage、Redis 全通过，零付费。
- `scripts/verify_rls.py`：15 张 RLS 表 anon/authenticated 全部拒绝，SECURITY DEFINER=0。
- `spikes/auth_me_smoke.py`：真实创建/登录一次性账号、资料读写、10 套题库、自动清理。
- `frontend/e2e/batch2.spec.ts`：12 项本机 Edge，含真实 file://、无 WebGL、五宽度、热力图、20 次路由、权限和故障降级。
- `frontend/e2e/multi-item.spec.ts`：L&R 7 句与 Interview 4 问逐项上传并进入 unscorable，realtime ticket 被阻止，未调用 DeepSeek/MOSS。
- `frontend/e2e/guided-rerecord.spec.ts`：两次录制仅一次 submit、同一 session、下一项正常。
- `frontend/e2e/device-guard.spec.ts`：首次 `/practice/new` 重定向设备页，已有 UUID 不被误拦截。
- `frontend/e2e/history.spec.ts`：真实 2 条报告与演示历史分区。
- `spikes/account_delete_smoke.py`：一次性账号删除审计与旧 token 失效通过。
- `spikes/expired_recording_cleanup_smoke.py`：only_recording_id 专用过期对象 Storage/DB/签名清理通过。
- 历史 M0–M2 真实证据：DeepSeek JSON、MOSS 双工、Supabase signed upload、BGE 1024 维、FasterWhisper、RAG/DeepSeek 报告与复练。
- 历史负载证据：`scripts/load_health.py` 50 并发 10 秒共 2645 次成功，P95=0.625s；不等于 50 条实时 30 分钟。

### 未覆盖或不能由单测替代

- 真实 MOSS 插话、自然断网重连和 30 分钟容量/内存/句柄/队列趋势。
- 普通 Edge 真实麦克风、Android/iOS、真实邮件、弱网和真实备份恢复。
- 两名评分者与 200 份/考试校准、真实账单/预算和公开试点。
- 真实多子题 DeepSeek 报告、生产环境 CORS/HTTPS 实际部署。

## 10. 差距与风险

本轮代码/测试项已完成：多子题、guided 重录、重连播放器释放、设备守卫、真实 History、422、分页、账号删除审计和专用过期清理。剩余事项如下，均不靠伪造验收关闭。

| 缺口 | 影响 | 阻塞类型 | 建议最小下一步 |
|---|---|---|---|
| 普通 Edge 麦克风 -91 dB | 真实用户无法获得有效分析 | 硬件/系统输入 | 不改系统配置，先枚举 Edge 输入设备并做 5 秒真实试录；用户确认可听回放 |
| 真实 MOSS 插话/断网未测 | 不能宣称自然对话与恢复通过 | 付费授权/真实链路 | 先授权 1 个最小实时会话，再测插话；随后 1 个断网会话，记录实际 usage |
| 50 条实时 30 分钟未跑 | 容量、内存、句柄和排队未知 | 付费授权/时间 | 先免费预检 2 条 1 分钟，再获授权跑正式脚本；必要时降低试点容量 |
| 真实多子题 DeepSeek 报告未执行 | 当前只验证逐项上传和 unscorable，未验证多段评分合并 | 付费授权 | 授权 1 次 RAG Embedding + 1 次 DeepSeek 分析及必要时 1 次修复，核对多段 evidence |
| 50 套题库只有 10 套 | 内容覆盖不足 | 内容/审题 | 按 `content-expansion-estimate.md` 确认 40 套、审题人和 license 后分批生成 |
| 校准样本与人工基线缺失 | 不能宣称评分上线或官方估分 | 人工/授权样本 | 每考试 200 份、两名评分者，先测人工间一致性再算模型指标 |
| 单价/预算/告警/联系人缺失 | 成本不可控，不能商业试点 | 用户账单/运营 | 用户确认真实费率与免费预算，填 cost_rates、硬停止和联系人后演练 |
| 真实移动、弱网、邮件未测 | 移动端和注册交付未验收 | 硬件/邮箱/控制台 | 实机跑主链路，模拟弱网，使用用户邮箱完成确认 |
| 真实备份恢复未做 | 数据灾难恢复未知 | 工具/授权 | 安装 pg 工具，加密备份，在隔离 `aispeak_restore_*` 数据库演练 |
| Docker 未构建 | 部署配置只有静态证据 | 环境 | 用户提供 Docker 后运行 config/build/ready/worker 检查 |
| 公开部署与试点未授权 | 只能本机/离线使用 | 用户明确授权 | 先完成上述发布门槛，再单独确认域名、部署和 20–50 人试点 |

## 11. 下游优化待办（供 Claude Code / Kimi K3 Pro）

### P0：当前试点前必须修复/验证

| 类型 | 目标与位置 | 修改建议 | 验收与风险 |
|---|---|---|---|
| 补测试 | 真实 MOSS 插话脚本 | 1 个 `moss-live-1.1` 最小会话，发送 stop 并核对 stopped/played_audio_ms/usage | 调用约 1 次、音频约 35 秒；费用未知，必须用户先确认 |
| 补测试 | 真实 MOSS 断网脚本 | 同 provider session 断开后最多 3 次新 ticket 重连，最后降级上传 | 约 1 个实时会话及最多 3 次重连；费用未知，先确认 |
| 补测试 | `scripts/` 50 条实时负载 | 记录 30 分钟错误率、P95、RSS/句柄、Redis queue、DB 连接和背压 | 50×30 分钟上游时长，费用未知；先免费 2 条 1 分钟预检，再单独授权 |
| 补测试 | 多子题真实评分 | 授权 1 次 RAG Embedding + 1 次 DeepSeek 分析及必要时 1 次修复 | 核对多段 evidence、引用白名单和汇总 usage；不得用 unscorable 替代评分验收 |
| 补测试 | 真实硬件/移动/邮件 | 保留现有 Playwright，增加人工实机清单和邮件脚本 | 可听回放、实机报告、邮箱确认链接成功；不得自动操作系统权限 |
| 内容 | 五族各新增 8 套 | 按 `content-expansion-estimate.md` 分批原创、TTS、审题、导入 | 40 套/112 单元、24–32 小时；用户确认后执行，默认零现金 API 成本 |
| 补测试 | 校准与成本 | 用授权匿名样本和真实费率运行现有两个脚本 | 每考试 200 份、两名评分者；单价/预算/联系人确认后验证硬停止 |
| 补测试 | 备份、恢复与 Docker | 安装 pg 工具和 Docker，在隔离数据库与容器中验证 | 表计数/RLS 一致、ready 200、worker 消费测试任务；不覆盖原库 |


### P1：P0 稳定后再做（不表示批准新范围）

| 类型 | 目标与位置 | 建议与验收 |
|---|---|---|
| 改架构 | API 状态机集中化 | 将分散 SQL 状态转换收敛为受控 service，保留 DB 约束；先补全状态测试再迁移，避免大范围重写 |
| 改架构 | worker 可观测性 | 增加 request/session/job/upstream 的结构化耗时、重试和 queue 指标，禁止原文/密钥；用 50 条负载验证 |
| 补测试 | 无 JS 与可访问性 | 增加 noscript、键盘、焦点、触摸目标和屏幕阅读器检查，保持现有视觉 |
| 改架构 | 本地演示数据用户隔离 | 若继续多人本机演示，按 email 分区收藏/活动/反馈并明确不云同步；先评估迁移，不冒充后端账号 |

### P2：长期技术方向（当前不实施）

| 类型 | 目标与位置 | 建议与验收 |
|---|---|---|
| 改架构 | 可恢复任务与离线弱网 | PRD 新增明确决策后，才研究分片/断点续传；当前 P1 的“弱网分片恢复”不得提前实现 |
| 改架构 | 多实例实时协调 | 在真实负载证明需要后，再引入 WS 指标/共享重连状态和多实例排水，保留 Postgres 事实源 |
| 补测试 | 持续性能与版本回归 | 将检索金标、浏览器、负载和校准接入本地/CI 分层运行，付费套件永远显式授权 |

### 待授权调用的统一报告格式

任何 DeepSeek / Embedding / MOSS 真实执行前，先写：模型/接口、会话数、重连/修复次数、音频秒数或 token 上限、单价来源与预计费用。当前可引用的真实价格信息不足，**本报告不填猜算金额，也不自动执行这些调用**。

## 12. 附录

### 目录树（关键路径）

```text
project-AISpeak/
├── AGENTS.md
├── PRD.md
├── docker-compose.yml
├── backend/
│   ├── Dockerfile / .dockerignore / pyproject.toml / uv.lock
│   ├── app/
│   │   ├── main.py
│   │   ├── api/v1/          # health/me/questions/sessions/uploads/reports/realtime
│   │   ├── core/            # config/security/supabase/ticket/rate_limit
│   │   ├── integrations/    # deepseek/moss_live
│   │   ├── models/          # practice/report schemas
│   │   ├── rubrics/         # 自评分规则快照
│   │   ├── services/        # audio/transcription/rag/scoring/quota/analytics
│   │   └── workers/analysis.py
│   └── tests/               # 17 个测试文件，51 项测试
├── frontend/
│   ├── e2e/batch2.spec.ts
│   ├── playwright.config.ts
│   ├── public/audio/pcm-capture.worklet.js
│   └── src/
│       ├── api/ audio/ components/ data/ lib/ router/ stores/ tests/ views/
│       ├── App.vue / main.ts / style.css / types.ts
├── data/                    # 题库 seed/schema、检索金标
├── docs/                    # 清单、部署、校准/成本模板、本报告与 handoff
├── knowledge/               # 8 篇授权文档、16 个检索块来源
├── scripts/                 # 迁移/题库/知识/安全/成本/部署脚本
├── spikes/                  # M0 与真实联调 smoke
└── supabase/migrations/     # 0001–0007
```

### API 与表速查

- REST/WS 完整方法、鉴权、幂等和错误边界见 §5。`DELETE /me` 已实现一次性账号删除审计；生产使用仍需按正式流程验收。
- 表共 15 张：`profiles`、`questions`、`question_items`、`practice_sessions`、`responses`、`recordings`、`turns`、`reports`、`analysis_jobs`、`usage_events`、`admin_audit_logs`、`knowledge_documents`、`knowledge_chunks`、`report_feedback`、`analytics_events`。
- Storage：`recordings` 私有用户录音；`question-prompts` 公开自建题目音频。

### 脚本清单

| 脚本/命令 | 用途与费用边界 |
|---|---|
| `python scripts/check_env.py` | 只检查变量名和设置状态，不输出值 |
| `python scripts/security_scan.py` | 扫描常见秘密形状，不输出匹配内容 |
| `python scripts/verify_rls.py` | RLS 直读/写入、SECURITY DEFINER、私有桶验证 |
| `python spikes/security_matrix_smoke.py` | 两用户/Storage/ticket/取消矩阵；一次性夹具，零付费 |
| `python spikes/auth_me_smoke.py` | 真实登录、资料、10 套题库与五页分页；一次性账号，零付费 |
| `python spikes/multi_response_smoke.py` | Interview 4 问逐项提交与最后入队；短音频 unscorable，零付费 |
| `python spikes/account_delete_smoke.py` | 一次性账号删除审计、旧 token 和录音失效；不碰真实数据 |
| `python spikes/expired_recording_cleanup_smoke.py` | only_recording_id 专用过期对象 Storage/DB 集成清理，不碰现有录音 |
| `python scripts/apply_migration.py <path>` | 事务执行指定 migration；生产先备份 |
| `python scripts/validate_questions.py` | 校验题目结构、strict 音频和 provenance |
| `python scripts/import_questions.py` | 事务 upsert 题库并保留历史引用 |
| `python scripts/generate_prompt_audio.py` | 仅现有 4 套 draft、16 个本地 TTS 文件；禁止扩到 40 套 |
| `python scripts/ingest_knowledge.py` | 知识入库；Embedding 属付费调用，需授权 |
| `python scripts/query_knowledge.py` | 混合检索；Embedding 属付费调用，需授权 |
| `python scripts/eval_retrieval.py` | 检索金标 Recall/MRR；Embedding 需授权 |
| `python scripts/cost_report.py` | 真实 session usage；单价齐全才计费 |
| `python scripts/calibration_metrics.py` | 校准指标与人数/样本门槛，空样本拒绝 |
| `python scripts/backup_restore_preflight.py backup` | 只读备份预检，不导出 |
| `python scripts/backup_restore_preflight.py restore --dump <path> --target aispeak_restore_<name>` | 转储/目标预检，不恢复 |
| `python scripts/docker_preflight.py` | Docker/本地静态前检，不构建 |
| `python scripts/load_health.py` | 50 并发短时健康检查，无付费 |
| `cd frontend && npm run test:e2e:local` | 本机 Edge 离线/响应式/失败路径验收，无付费 |
| `spikes/deepseek_json_test.py`、`moss_smoke.py`、`embedding_test.py`、`analysis_e2e_smoke.py`、`realtime_smoke.py` | 付费真实联调脚本；默认不运行，必须先确认模型/次数/费用 |

### 术语表

- **RLS**：Postgres Row Level Security；与撤销 anon/authenticated 直接权限共同构成数据隔离。
- **RAG**：检索增强生成；当前为向量+trigram 混合检索，RRF 融合。
- **RRF**：Reciprocal Rank Fusion，多路检索排名融合方法。
- **strict**：严格计时模式；Part 2/L&R 禁止 AI 追问，刷新/中途异常为 interrupted。
- **guided**：允许完成后有限追问/提示的模式；取消为 cancelled。
- **evidence**：模型反馈必须引用的最终转写连续子串。
- **unscorable**：音频空、短、静音、无法解码或无有效转写时不评分，不硬给 0 分。
- **WAV 采集设备**：Chromium 测试用虚拟输入，用于验证浏览器和真实后端，不能替代真实硬件验收。
- **usage_events**：真实 provider 用量账本，是额度与成本计算依据，不等于金额。
- **attempt 执行 ID**：arq 每次尝试的唯一 ID，防止旧 result 吞掉新重试，同时保持同次投递幂等。
