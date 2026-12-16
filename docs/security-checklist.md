# 安全与隐私检查清单

## 身份与对象隔离

- [ ] 两个账号交叉访问 `/sessions/{id}`、报告和录音必须为 404；不得用“资源存在”推断有权访问。
- [ ] 每个 repository 查询带已验证 user_id；admin 身份不得来自 user_metadata。
- [ ] 所有业务表 RLS 开启，anon/authenticated 无直接业务 DML；`set role authenticated` 直读应失败。
- [ ] Storage 为私有 bucket，路径仅 `{user_id}/{session_id}/{response_id}.{ext}`，签名上传 token 不打印。

## 上传与实时

- [ ] 超过 25MiB、伪造 MIME、空文件、短音频、无法解码均拒绝或 unscorable；ffprobe 是实际格式依据。
- [ ] WS ticket 为 30 秒、单次、绑定 user/session，GETDEL 后不能复用；active 锁在断开和错误归属后释放。
- [ ] 只有白名单 action 和 PCM 帧转发，Authorization/ticket/signed URL 不进日志。

## 密钥与日志

- [ ] 运行 `python scripts/security_scan.py`，只输出文件路径，不输出匹配内容；发现项必须复核。
- [ ] `git status` 不含 `.env`、node_modules、dist、PCM/WAV、原始官方 PDF 或真实用户数据。
- [ ] 日志不含 Authorization、长期 JWT、ticket、signed URL、完整音频、完整转写或隐式思维链。

## 应用安全

- [ ] `X-Content-Type-Options=nosniff`、`X-Frame-Options=DENY`、CSP `frame-ancestors 'none'` 存在；生产启用 HSTS。
- [ ] CORS 只含真实前端域名；生产不使用 localhost。
- [ ] 模型文本不使用 v-html；任何 Markdown 先白名单 sanitize。
- [ ] 不添加 public SECURITY DEFINER 绕过 RLS；视图必须 security_invoker=true。
- [ ] 报告 evidence 为最终转写连续子串，citation_ids 来自本次检索集合；无依据不展示引用。

## 数据与隐私

- [ ] 录音默认保留 30 天，可提前删除；删除后对象和签名 URL 失效，文本报告按选择保留。
- [ ] 账号删除走可审计流程；不伪造完成状态或云端删除。
- [ ] 活动埋点不发送原始音频、完整转写、邮箱或自由文本。
