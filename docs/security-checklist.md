# 安全与隐私检查清单

## 身份与对象隔离

- [x] 两个账号交叉访问 `/sessions/{id}`、报告和录音必须为 404；不得用“资源存在”推断有权访问。
- [x] 每个 repository 查询带已验证 user_id；admin 身份不得来自 user_metadata。
- [x] 所有业务表 RLS 开启，anon/authenticated 无直接业务 DML；`set role authenticated` 直读应失败。
- [x] Storage 为私有 bucket，路径仅 `{user_id}/{session_id}/{response_id}.{ext}`，签名上传 token 不打印。

## 上传与实时

- [x] 超过 25MiB、伪造 MIME、空文件、短音频、无法解码均拒绝或 unscorable；ffprobe 是实际格式依据。
- [x] WS ticket 为 30 秒、单次、绑定 user/session，GETDEL 后不能复用；active 锁在断开和错误归属后释放。
- [x] 只有白名单 action 和 PCM 帧转发，Authorization/ticket/signed URL 不进日志。

## 密钥与日志

- [x] 运行 `python scripts/security_scan.py`，只输出文件路径，不输出匹配内容；发现项必须复核。
- [x] `git status` 不含 `.env`、node_modules、dist、PCM/WAV、原始官方 PDF 或真实用户数据。
- [x] 日志不含 Authorization、长期 JWT、ticket、signed URL、完整音频、完整转写或隐式思维链。
- [x] 注册/找回密码邮箱验证码仅保存 HMAC-SHA256 哈希（绑定 purpose/user_id），10 分钟有效、5 次尝试、60 秒重发冷却与每小时上限；注册码与重置码按 purpose 隔离，重置成功消费全部重置码与注册码；明文验证码、SMTP 密码、密码、邮箱地址不写日志、不在错误响应中回显。
- [x] `SMTP_PASSWORD` 等 SMTP 密钥只写入 `backend/.env` 或部署平台环境变量；生产环境拒绝未启用 SSL/STARTTLS 的 SMTP 配置。

## 应用安全

- [x] `X-Content-Type-Options=nosniff`、`X-Frame-Options=DENY`、CSP `frame-ancestors 'none'` 存在；生产启用 HSTS。
- [x] CORS 只含真实前端域名；生产不使用 localhost。
- [x] 模型文本不使用 v-html；任何 Markdown 先白名单 sanitize。
- [x] 不添加 public SECURITY DEFINER 绕过 RLS；视图必须 security_invoker=true。
- [x] 报告 evidence 为最终转写连续子串，citation_ids 来自本次检索集合；无依据不展示引用。

## 数据与隐私

- [x] 录音默认保留 30 天，可提前删除；删除后对象和签名 URL 失效，文本报告按选择保留（新上传 30 天、每日清理与假存储测试通过；专用过期对象集成清理通过，未对现有录音执行清理）。
- [x] 账号删除走可审计流程；不伪造完成状态或云端删除（一次性账号实测 202/audit_id、token 401、admin_id=NULL、录音签名失效，未触碰真实数据）。
- [x] 活动埋点不发送原始音频、完整转写、邮箱或自由文本。

## 2026-12-17 零付费实测证据

- `spikes/security_matrix_smoke.py`：两用户 session/report/upload-url/realtime-ticket/recording 全部 404，匿名 401；Storage 路径隔离、伪造 MIME、空文件、25 MiB+1、过期签名与删除失效通过；真实 Redis 单次 GETDEL 和并发 429 通过。一次性对象和账号均清理。
- `scripts/verify_rls.py`：15 张 RLS 表在 anon/authenticated 下直读/写入均被拒绝；public SECURITY DEFINER=0；recordings 为私有桶且上限 25 MiB。（v2.54 新增 `email_verification_codes` 后复查为 **16 张表**，新表无 anon/authenticated 授权与策略。）
- 后端 42 项 pytest 覆盖 ticket TTL/刷新、action 白名单、短/静音音频、嵌套敏感埋点、HSTS/CORS、生产 localhost CORS 拒绝和日志脱敏。
- `UserAvatar.vue` 的 `v-html` 仅渲染 `data/avatars.ts` 中自建静态 SVG，不处理模型文本或用户 Markdown；其余模型内容使用 Vue 默认转义。
- 30 天保留与每日过期清理已实现并测试，未对现有录音执行清理；一次性账号删除审计流程已验证，真实账号仍需按正式发布流程另行验收。

## 2026-12-21 邮箱验证码补充证据

- `scripts/verify_rls.py`：16 张 RLS 表（含 `email_verification_codes`）在 anon/authenticated 下直读/写入均被拒绝；public SECURITY DEFINER=0。
- 后端 `test_email_verification.py`：验证码哈希绑定 purpose/user_id、错误/过期/5 次原子尝试上限/重发事务锁与冷却/每小时上限/旧码与多活动码/发送失败回滚/确认失败可重试/未配置 SMTP 报错/生产 SMTP TLS 校验/SMTP 证书校验与 STARTTLS/IP 限流，共 39 项；错误响应与日志不含邮箱、密码或验证码。
- 真实 Supabase + 本机 FastAPI + 本机 SMTP 捕获：新注册与已有未验证账号两条链路均完成“发码→验证→Admin 确认邮箱→自动登录”。用户填写本机 163 SMTP 授权码后，已向临时外部邮箱真实投递并完成“注册→收码→自动登录”；测试账号与验证码行已删除，未向真实用户邮箱投递，授权码只存在本机 `backend/.env`。

## 2026-12-21 找回密码补充证据（v2.57）

- `scripts/verify_rls.py`：16 张 RLS 表在 anon/authenticated 下直读/写入均被拒绝；public SECURITY DEFINER=0；迁移 `0009_password_reset_codes.sql` 已应用。
- 后端 `test_email_verification.py` 共 47 项（总套件 101 项）：重置邮件内容与 `purpose=reset` 绑定、注册 409 `email_verified`、重置请求发送/未知账号/未配置 SMTP、重置成功更新密码并确认邮箱、注册码与重置码互不通用、密码字节与尝试上限校验、重置路由与账号元数据；错误响应与日志不泄露密码、验证码或邮箱。
- 重置请求/确认按客户端 IP 限流（10 次/10 分钟、20 次/10 分钟），与注册/重发/验证共用 1.5 秒 Redis 探测超时（生产 503、开发降级告警）；显式 `ACCOUNT_NOT_FOUND`/`email_verified` 仅用于账号恢复反馈，不返回密码或其他用户数据。
- 真实 Supabase + 本机 FastAPI + 本机 163 SMTP：向临时外部邮箱投递重置码（14.4 秒到达，主题“【AISpeak 爱说】重置密码验证码”）→ `POST /auth/password-reset/confirm` 返回 200 → 旧密码登录返回 400 拒绝、新密码登录返回 200；测试账号与验证码行已删除，数据库恢复 5 个真实用户/0 验证码；未修改真实用户既有 QQ 账号，未向真实用户邮箱测试投递。

## 2026-12-21 练习链路与设备授权补充证据（v2.58）

- 限流降级：`enforce_rate_limit_or_degrade` 对 `POST /sessions` 与 `/responses/{id}/upload-url` 设 1.5 秒超时；开发环境 Redis 连接失败/超时只记录异常类型并放行，生产环境返回 503 `RATE_LIMIT_UNAVAILABLE`（不返回 500）；数据库连接移到限流通过之后，429/503 不泄漏数据库连接；超额仍为 429。单元测试覆盖连接失败、Redis 缺失、慢响应超时、生产失败关闭、429 保留与读取环境配置。
- 队列补偿：`enqueue_analysis_job` 入队超时 3 秒，异常只告警返回 `False`；`submit` 与 `retry-analysis` 在 Redis 不可用时仍返回 202 并保留 `queued` 行，由 worker 每 30 秒 reconciler 按 `job_id:attempt:N` 补偿；worker 幂等、不重复扣费；`realtime-ticket` Redis 不可用返回 503 `REALTIME_UNAVAILABLE`，不泄露 ticket/连接细节，429 保留。
- 鉴权上游降级：JWKS HTTP 超时 4 秒、单步 5 秒、最多两次尝试；连接失败/超时/畸形 JWKS 负载返回 503 `AUTH_VERIFICATION_UNAVAILABLE`，无效令牌/未知 kid 返回 401；日志只含异常类型，不含 token、Authorization 或 JWKS 内容；签名密钥进程内缓存；测试覆盖重试恢复、两次失败 503、畸形 JWKS 负载 503、挂起请求快速超时。
- 设备授权记忆：`aispeak-device-readiness-v1` 只保存 `passedAt`、`peakDb`、`mimeType`，按规范化邮箱隔离，不保存音频、转写、凭据或会话；存储损坏/非法记录被忽略；权限 `denied`、离线、安全上下文/`getUserMedia`/`MediaRecorder` 能力变化、录音 MIME 变化或练习麦克风失败时记忆失效。首次授权仍由用户点击“开始检测”触发浏览器弹窗；不会自动请求权限，不在页面停留时保留麦克风轨道；`startCapture` 复用练习录音流时不停止调用方轨道，自带流时负责停止；日志与 UI 不展示原始浏览器错误中的潜在敏感信息。
- 验证：后端 pytest **123 passed**；前端 Vitest **99 passed**；`npm run build` 通过（1,316.63 kB / gzip 359.31 kB）；Playwright `auth-ux` 9、`batch2` 12、`device-guard` 2、`final-ui` 5、`history` 1 共 **29 passed**；真实 Redis 不可用端口的客户端实测 1.5 秒降级放行/生产 503 且关闭连接不阻塞；真实 Supabase + Redis 7 + arq worker 冒烟创建会话 201（4 子题 guided）、上传凭证 201、取消 200，临时账号与业务行清理后 `auth.users=5`、`sessions=79` 与测试前一致；`scripts/security_scan.py` 通过；`scripts/verify_rls.py` 16 表通过。


## 2026-12-22 部署前硬化补充证据（v2.61）

- 认证 SMTP 连接释放：`AuthDb` 惰性连接并在 `register`、`_issue_code` 调用 SMTP 前 `release()`，发送失败清理或发送成功后更新验证码前 `acquire()`；`test_smtp_delivery_releases_database_connection` 断言发信时数据库连接处于已释放状态且随后恢复，错误路径不跳过恢复。
- 验证码/未验证账号清理：worker 新增每小时 cron `cleanup_verification_data`，删除过期或已消费超过 1 天的 `email_verification_codes`；`UNVERIFIED_ACCOUNT_CLEANUP_DAYS`（默认 7，0 关闭）仅处理 `email_confirmed_at IS NULL`、无 `practice_sessions`、近 1 天无新发码且超期的账号，单次最多 25 个，经 Supabase Admin 删除，失败只输出异常类型；`test_verification_cleanup_expires_codes_and_unverified_accounts` 覆盖查询参数与删除调用。本轮未在真实库执行清理。
- 每日成本硬停止：`DAILY_ANALYSIS_LIMIT`（默认 100/日）在创建会话和 worker 调用 DeepSeek 前检查，超限 API 返回 429、worker 标记 `failed/daily_budget_exceeded` 且不调用模型；`DAILY_REALTIME_MS_LIMIT`（默认 3,600,000 ms/日）在 realtime ticket 前检查并返回 429；`test_daily_hard_stop_blocks_new_analysis_and_realtime` 覆盖边界，0 表示关闭；真实货币单价、账单与告警联系人仍待运营提供。
- 实时重连：`realtime_active` 锁改为 `session_id:lease`，同会话重连可换 lease，旧连接不能释放新锁；上游 ping/close 超时放宽；`MOSS_VOICE_NAME` 固定女声考官音色（失败仅告警不中断）。相关单测见 `test_realtime_tickets.py` 与 `test_realtime_contract.py`。


## 2026-12-22 临时公网预览部署检查（v2.62）

- `scripts/security_scan.py`：未发现常见密钥、数据库密码或私钥形状。
- 前端构建包（`frontend/dist/index.html`）逐项比对后端 `.env`：`SUPABASE_SECRET_KEY`、`DATABASE_URL`、`MOSS_API_KEY`、`DEEPSEEK_API_KEY`、`EMBEDDING_API_KEY`、`SMTP_PASSWORD` 均不存在；仅包含允许公开的 `VITE_SUPABASE_URL`、`VITE_SUPABASE_PUBLISHABLE_KEY` 与公网 `VITE_API_URL`。
- `git ls-files` 不含 `.env`、`node_modules`、`dist/`、`test-results`、`*.wav`、`*.pcm`；`.env` 与构建产物均被 `.gitignore` 忽略；启动日志与隧道日志位于项目外临时目录。
- API 以 `ENVIRONMENT=production` 运行，CORS 仅允许临时前端 Origin；健康检查 `/api/v1/health/ready` 通过公网返回 200；`TRUST_PROXY_HEADERS=false` 避免客户端伪造 X-Forwarded-For 绕过限流（因此所有隧道用户共享本地代理 IP 的限流桶，仅适合小规模体验）。
- 公网 HTTPS 页面 `window.isSecureContext=true`，麦克风检测可用；公网真实账号登录→题库→设备检测通过，零付费调用、零真实数据删除。
