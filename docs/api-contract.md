# AISpeak P0 API 契约

统一前缀 `/api/v1`。成功直接返回声明类型；错误使用 `application/problem+json`，字段为 `type/title/status/code/detail/request_id/retryable`。JWT 来自 Supabase Auth，长期 JWT 不得放进 WS URL。

| 方法 | 路径 | 请求体 / 关键输入 | 成功 | JWT | 幂等 / 权限 |
|---|---|---|---|---|---|
| GET | `/health/live` `/health/ready` | 无；ready 只查 DB/Redis | 200；依赖失败 503 | 否 | 不调用付费模型 |
| POST | `/auth/register` | `{email, password, nickname?}` | 202 `{status:"verification_sent", email, expires_in_seconds, resend_cooldown_seconds}` | 否 | 新建未确认 Supabase 用户并真实发送 6 位验证码；已有账号 409 `ACCOUNT_EXISTS` 且 `error.extra.email_verified` 为布尔值；未配置 SMTP 503 `EMAIL_NOT_CONFIGURED`；发送失败回滚新用户 |
| POST | `/auth/resend-verification` | `{email}` | 202 `{status:"sent", resend_cooldown_seconds}` | 否 | 仅未确认账号；60 秒冷却与每小时上限；已确认 409 `ALREADY_VERIFIED` |
| POST | `/auth/verify-email` | `{email, code}` | 200 `{status:"verified", email}` | 否 | 校验 `purpose=signup` 的 6 位码（10 分钟、最多 5 次尝试），成功后 Admin 确认邮箱；已确认账号幂等返回 verified |
| POST | `/auth/password-reset/request` | `{email}` | 202 `{status:"sent", email, email_verified, expires_in_seconds, resend_cooldown_seconds}` | 否 | 仅已存在账号，否则 404 `ACCOUNT_NOT_FOUND`；发送 `purpose=reset` 的 6 位验证码；60 秒冷却与每小时上限；未配置 SMTP 503 `EMAIL_NOT_CONFIGURED` |
| POST | `/auth/password-reset/confirm` | `{email, code, new_password}` | 200 `{status:"reset", email}` | 否 | 校验 `purpose=reset` 的 6 位码（10 分钟、最多 5 次尝试）；密码 6 字符起且 ≤72 UTF-8 字节；成功后 Admin 同时更新密码并确认邮箱，消费该用户全部重置码与注册码；旧密码随即失效 |
| GET / PATCH | `/me` | PATCH：考试、目标、日期、反馈语言 | 200 | 是 | 只读写当前用户 |
| GET | `/questions` | exam/task/topic/difficulty/cursor | 200 | 是 | 只返回 published + current |
| GET | `/questions/{id}` | 路径 ID | 200 | 是 | 未提交不泄漏 reference_answer |
| POST | `/sessions` | question_id、mode；`Idempotency-Key` 必填 | 201 / 200 | 是 | 同用户同 key 返回同会话；规则由服务端生成；按用户 Redis 限流 30 次/60 秒（1.5 秒探测，开发 Redis 不可用告警放行，生产 503 `RATE_LIMIT_UNAVAILABLE`） |
| GET | `/sessions/{id}` | 路径 ID | 200 | 是 | owner；他人资源按 404 |
| POST | `/sessions/{id}/cancel` | `{reason: "exit" \| "refresh"}` | 200；严格模式为 interrupted，其他为 cancelled | 是 | owner；重复取消幂等；终态冲突 409 |
| POST | `/sessions/{id}/realtime-ticket` | 无 | 201，30 秒单次 ticket；Redis 不可用 503 `REALTIME_UNAVAILABLE`（前端立即降级为录音上传分析） | 是 | owner、状态、额度、并发校验；按用户限流 30 次/60 秒；同一会话可重签 ticket（消费时替换 lease，支持断线重连），不同会话仍 429 |
| POST | `/responses/{id}/upload-url` | 白名单 mime_type | 201，path/token/expires_in | 是 | owner；路径由服务端生成；按用户 Redis 限流 30 次/60 秒（同 `/sessions` 探测与降级策略） |
| POST | `/responses/{id}/text` | `{text}`（1–8000 字符，去空白后至少 2 字符） | 202；非最后子题 recording，最后子题 processing；Redis 入队失败仍返回 202 并保留 `queued` job | 是 | owner、状态校验；写入 `transcript`/`transcript_source='text'`/metrics 并删除未提交 recording 占位；重复提交幂等返回当前状态；与语音共用同一分析、证据校验和报告流程 |
| POST | `/responses/{id}/submit` | 已上传对象；`Idempotency-Key` | 202；非最后子题 recording，最后子题 processing；Redis 入队失败仍返回 202 并保留 `queued` job | 是 | 事务校验对象/状态/归属；只有全部 responses submitted 才创建唯一 job，不重复扣费；worker reconciler 每 30 秒补偿未入队 job |
| POST | `/sessions/{id}/retry-analysis` | 失败会话 | 202 | 是 | owner；重新入队不重复扣费；入队失败仍返回 202，由 reconciler 补偿 |
| POST | `/sessions/{id}/retry` | 可选 focus dimension | 201 | 是 | 新 session 与新幂等键；保留旧报告 |
| GET | `/reports` | cursor / 筛选 | 200；包含 mode 与 retry_of_session_id | 是 | 只列当前用户 |
| GET | `/reports/{id}` | 路径 ID | 200 | 是 | owner；证据与引用白名单 |
| DELETE | `/recordings/{id}` | 路径 ID | 204 | 是 | owner；对象与签名 URL 失效 |
| DELETE | `/me` | `{confirmation: "DELETE_MY_ACCOUNT"}` | 202 deleted + audit_id | 是 | 先审计并清理本人录音，再删除 Auth 用户；审计 admin_id 置空保留 |

固定错误 code：`UNAUTHENTICATED`、`FORBIDDEN`、`RECORDING_INVALID`、`NOT_FOUND`、`SESSION_STATE_CONFLICT`、`UNSCORABLE`、`RATE_LIMITED`、`UPSTREAM_UNAVAILABLE`、`ANALYSIS_FAILED`、`VALIDATION_ERROR`、`REALTIME_UNAVAILABLE`、`AUTH_VERIFICATION_UNAVAILABLE`；认证接口另有 `ACCOUNT_EXISTS`、`ACCOUNT_NOT_FOUND`、`ALREADY_VERIFIED`、`INVALID_EMAIL`、`WEAK_PASSWORD`、`EMAIL_NOT_CONFIGURED`、`EMAIL_DELIVERY_FAILED`、`REGISTRATION_UNAVAILABLE`、`VERIFICATION_INVALID`、`VERIFICATION_EXPIRED`、`VERIFICATION_TOO_MANY_ATTEMPTS`、`VERIFICATION_UNAVAILABLE`、`RATE_LIMIT_UNAVAILABLE`。

请求参数或 body 校验失败统一返回 422 `application/problem+json`，`code=VALIDATION_ERROR`、`retryable=false`，不回显原始输入、Authorization 或敏感字段。认证验证码只保存 HMAC-SHA256 哈希（绑定 purpose、user_id 与 Supabase secret 派生的 pepper），不保存明文、不写日志、不在错误响应中回显；`email_verification_codes` 启用 RLS 且不向 anon/authenticated 授权，仅后端服务访问。注册码（`purpose=signup`）与重置码（`purpose=reset`）互不通用，迁移 `0009_password_reset_codes.sql` 扩展 purpose 约束。五个认证接口按客户端 IP（哈希后写入 Redis，默认不信任 `X-Forwarded-For`）限流：注册 10 次/10 分钟、重发 15 次/10 分钟、验证 40 次/10 分钟、重置请求 10 次/10 分钟、重置确认 20 次/10 分钟；生产环境 `TRUST_PROXY_HEADERS=true` 时才读取首个转发 IP，限流探测上限 1.5 秒；Redis 不可用返回 503 `RATE_LIMIT_UNAVAILABLE`，开发环境快速降级放行并记告警。`ACCOUNT_EXISTS`（带 `email_verified`）与重置请求的 `ACCOUNT_NOT_FOUND` 为便于账号恢复的显式产品反馈，均不返回密码或其他用户数据并受上述 IP 限流约束。

练习链路降级语义（v2.58）：`POST /sessions` 与 `/responses/{id}/upload-url` 的按用户限流（30 次/60 秒）使用独立 1.5 秒探测超时；开发环境 Redis 连接失败/超时记录 `type` 告警后继续处理，生产环境返回 503 `RATE_LIMIT_UNAVAILABLE`（`retryable=true`），且数据库连接只在限流通过后创建。`submit` 与 `retry-analysis` 通过 `enqueue_analysis_job` 入队（3 秒上限），Redis 失败只告警并仍返回 202，数据库中 `queued` job 由 worker 每 30 秒 reconciler 补偿。`realtime-ticket` 的 Redis 限流与一次性 ticket 写入失败返回 503 `REALTIME_UNAVAILABLE`（detail 提示“录音会继续，提交后统一转写分析”）；超额仍为 429，不缓存 ticket。并发锁为 `realtime_active:{user_id} = session_id:lease`：同一会话重连 ticket 消费后替换 lease，旧连接的续期/释放按 lease 比较后失效（不会误删新连接锁），未消费的重连 ticket 不改变在线连接锁；不同会话并发返回 429，前端 429 直接降级为录音后上传分析。

鉴权降级语义（v2.58）：后端以 Supabase JWKS 校验 Bearer JWT，HTTP 拉取超时 4 秒、单步 5 秒、失败重试一次；连接失败或超时返回 503 `AUTH_VERIFICATION_UNAVAILABLE`（`retryable=true`，detail“登录校验服务暂时不可用，请稍后重试。”），不返回 500；无效/过期令牌、未知且冷却期内不匹配的 kid 返回 401。成功获取的签名密钥在进程内缓存；日志只记录异常类型，不记录 token、Authorization 或 JWKS 内容。

## 会话取消与中断

`POST /sessions/{id}/cancel` 仅接受 `exit` 或 `refresh`。`draft/ready/preparing/recording/uploading` 可进入取消流程：strict 统一记为 `interrupted`，guided/free_chat 记为 `cancelled`。重复取消返回既有状态且成功；completed/failed/unscorable/submitted/processing 等不可取消状态返回 409 `SESSION_STATE_CONFLICT`，他人或不存在资源返回 404。后续 upload-url、submit 和 realtime-ticket 拒绝终止会话，`session.closed` 不得把 cancelled/interrupted 覆盖回 ready。浏览器主动退出时先调用本接口再关闭 WS；strict 已存在活动会话在刷新恢复时调用 `reason=refresh`，不得重新计时。

## WebSocket

路径：`/ws/realtime/{session_id}?ticket=<single-use-ticket>`。ticket 为随机 256 bit，不是 JWT；Redis 只存 SHA-256 摘要并以 `GETDEL` 原子消费，绑定 user_id + session_id。上行 16kHz 单声道 S16LE，建议 20ms/640 bytes；下行按协商默认 48kHz 单声道 PCM。只转发白名单 action，保存最终转写、provider_session_id 与 usage。

## 当前无待确认产品决策

沿用 PRD 最简单实现：状态轮询采用 2 秒起步、最高 10 秒退避；失败分析由 worker 自动重试，超限后用户手动重新入队；复练创建新会话，不覆盖旧报告。任何新增范围仍需回到 PRD 评审。
