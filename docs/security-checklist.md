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
- `scripts/verify_rls.py`：15 张 RLS 表在 anon/authenticated 下直读/写入均被拒绝；public SECURITY DEFINER=0；recordings 为私有桶且上限 25 MiB。
- 后端 42 项 pytest 覆盖 ticket TTL/刷新、action 白名单、短/静音音频、嵌套敏感埋点、HSTS/CORS、生产 localhost CORS 拒绝和日志脱敏。
- `UserAvatar.vue` 的 `v-html` 仅渲染 `data/avatars.ts` 中自建静态 SVG，不处理模型文本或用户 Markdown；其余模型内容使用 Vue 默认转义。
- 30 天保留与每日过期清理已实现并测试，未对现有录音执行清理；一次性账号删除审计流程已验证，真实账号仍需按正式发布流程另行验收。
