# AISpeak 部署与启动

## 本地开发

```bash
# API 与 worker 分开启动
cd backend && uv sync --frozen
uv run fastapi dev app/main.py --host 127.0.0.1 --port 8000
uv run arq app.workers.analysis.WorkerSettings

# 前端
cd frontend && npm ci && npm run dev

# Redis 可用后验证
curl http://127.0.0.1:8000/api/v1/health/live
curl http://127.0.0.1:8000/api/v1/health/ready
```

启动顺序建议为 Redis 7 → API → arq worker → 前端。开发环境 Redis 未启动时，API 不会再让练习入口直接 500：会话创建与上传授权限流在 1.5 秒后告警降级放行（生产环境改为 503 `RATE_LIMIT_UNAVAILABLE`）；`realtime-ticket` 返回 503 `REALTIME_UNAVAILABLE`，前端立即切换为“录音后上传分析”；`submit`/`retry-analysis` 入队上限 3 秒，失败仍返回 202 并保留 `queued` job。**完整实时字幕与异步分析仍需 Redis 7 与 arq worker 持续运行**，缺失时 job 会停留在 `queued`，待 worker 启动后由每 30 秒的 reconciler 补偿；`/health/ready` 会如实返回 503。后端首次校验 Supabase JWT 需要能访问 `https://<project>.supabase.co/auth/v1/.well-known/jwks.json`（443），拉取超时 4 秒、单步 5 秒并重试一次，失败返回可重试 503 `AUTH_VERIFICATION_UNAVAILABLE`，成功后签名密钥进程内缓存。前端设备检测首次通过后按账号保存在浏览器本机 `aispeak-device-readiness-v1`，后续题目直接进入练习；清除站点数据或更换浏览器后会重新检测并请求一次麦克风授权，这是浏览器权限模型的正常行为。

迁移按顺序执行：`0001_init.sql`、`0002_storage.sql`、`0003_feedback.sql`、`0004_recording_upload_state.sql`、`0005_analytics.sql`、`0006_question_prompts.sql`、`0007_account_deletion_audit.sql`、`0008_email_verification_codes.sql`、`0009_password_reset_codes.sql`。可用 `python scripts/apply_migration.py <path>` 在事务内执行；生产先备份并核对现有表。

注册与找回密码验证码都需要真实 SMTP。以 163 邮箱为例，在 163 邮箱设置开启 POP3/SMTP/IMAP 并生成授权密码（不是登录密码），写入 `backend/.env`：`SMTP_HOST=smtp.163.com`、`SMTP_PORT=465`、`SMTP_USERNAME=发件邮箱`、`SMTP_PASSWORD=授权密码`、`SMTP_FROM_EMAIL=发件邮箱`、`SMTP_FROM_NAME=AISpeak 爱说`、`SMTP_USE_SSL=true`；587 端口 STARTTLS 时设 `SMTP_USE_SSL=false`。QQ 邮箱同理用 `smtp.qq.com` 与授权码。未配置时注册/重置接口返回 503 `EMAIL_NOT_CONFIGURED`，不会创建半成品用户或伪装发送成功。SMTP 发信会校验服务器证书并使用 SSL/STARTTLS（生产未启用 TLS 时启动校验失败）；若 API 部署在可信反向代理后，设置 `TRUST_PROXY_HEADERS=true` 以按真实客户端 IP 限流，直连公网时必须保持 `false`。163 等公共 SMTP 向 QQ 等收件方投递可能存在数秒至数分钟延迟或垃圾邮件误判，上线前建议配置自有域名 SPF/DKIM 或事务邮件服务。认证端点在 SMTP 发送期间释放数据库连接（`AuthDb.release/acquire`）；worker 每小时运行 `cleanup_verification_data` 清理过期验证码，并按 `UNVERIFIED_ACCOUNT_CLEANUP_DAYS`（默认 7 天，0 关闭）删除超期未确认、无练习记录且近 1 天无新发码的未验证账号（每次最多 25 个，失败只记录异常类型）。部署前确认该清理策略符合你的用户政策。

```bash
# 零付费 Docker/本地静态前检；不构建镜像、不输出变量值
python scripts/docker_preflight.py
```

当前机器未安装 Docker，静态 Dockerfile/Compose/.dockerignore 已通过，但不能宣称镜像构建通过。

## Docker Compose

```bash
docker compose up --build api worker redis
```

`api` 与 `worker` 是不同进程，Redis 使用持久卷。`.env` 只从 `backend/.env` 读取，不进入镜像；生产使用独立 Supabase 项目、模型预算和 CORS 域名。

## 生产要求

- API 与 worker 部署在支持长连接和 idle timeout 配置的容器平台，不用短寿命 Serverless 跑 WebSocket。
- 生产必须保持 Redis 7 与 worker 可用：会话/上传限流在 Redis 不可用时按 503 `RATE_LIMIT_UNAVAILABLE` 失败关闭，实时 ticket 返回 503 `REALTIME_UNAVAILABLE` 由前端降级，分析 job 依赖 worker reconciler 补偿；确保 API/worker 可出站访问 Supabase Auth/JWKS、Storage 与已配置的模型/SMTP 端点，并在反向代理上设置合理的上游超时（超过 API 的 30 秒请求体/前端 30 秒超时需另行评估，不建议盲目放大）。
- 设置全部 `SUPABASE_*`、`DATABASE_URL`、`REDIS_URL`、MOSS（含 `MOSS_VOICE_NAME`）、DeepSeek、Embedding、SMTP、`WHISPER_MODEL_PATH`、`ENVIRONMENT=production`、`TRUST_PROXY_HEADERS=true`（可信代理后）与每日硬停止变量。CORS 只列真实前端域名，开发使用的 localhost/127.0.0.1 不得进入生产。
- 生产启用邮件验证、短期签名 URL、私有 bucket、RLS、限流和每日成本硬停止（`DAILY_ANALYSIS_LIMIT` 默认 100 次/日、`DAILY_REALTIME_MS_LIMIT` 默认 3,600,000 ms/日，0 关闭；超限时 API 返回 429、worker 将会话标记 `failed/daily_budget_exceeded`）；`MOSS_VOICE_NAME` 控制考官音色（默认女声，与前端女性考官形象一致）。安全响应头由 FastAPI middleware 输出，生产额外启用 HSTS。SMTP 建议使用带自有域名 SPF/DKIM 的邮件服务，QQ/163 免费授权码只适合本地或小规模验证；上线前把 `SMTP_PASSWORD` 等密钥只放部署平台环境变量，不写仓库。
- 离线前端继续 `base='./'`、hash 路由与 `vite-plugin-singlefile`。`frontend/dist/index.html` 可双击，但不代表 Supabase/FastAPI/MOSS/DeepSeek 已连接。
- 不执行公开部署、公开仓库、git push 或真实数据删除，除非用户另行明确授权。

## 验收

- `pytest`、`npm run test`、`npm run build` 全通过。
- `cd frontend && npm run test:e2e:local` 使用本机 Edge 运行离线深链、无 WebGL、五种宽度、热力图、20 次路由循环、麦克风拒绝和题库故障验收；截图写入被忽略的 `test-results/`。
- `python scripts/backup_restore_preflight.py backup` 只读检查数据库表计数和 pg 工具，不导出数据。
- `python scripts/backup_restore_preflight.py restore --dump <path> --target aispeak_restore_<name>` 只检查转储格式/目录与隔离目标，不创建数据库、不恢复数据；正式恢复必须另行授权。
- `/api/v1/health/live` 与 `/api/v1/health/ready` 均 200，后者只检查 Postgres/Redis，不调用付费模型。
- Edge 双击 `frontend/dist/index.html` 验证静态/本地演示；真实登录、上传和分析必须在已配置服务的开发或 HTTPS 环境验证。


## 临时公网预览（2026-12-22）

> 注意：这是**临时预览隧道**，依赖本机持续开机在线；Tunnelmole 免费隧道可能有约 1 小时超时，重启后域名会变化，需要重新构建前端并更新 `CORS_ORIGINS`。永久上线请使用下方 Docker/Cloud 方案并绑定自有域名。

当前已启动的本机栈（日志与启动器位于项目外 `C:\Users\45441\Desktop\aispeak-live\`，不进入仓库）：

- Redis 7.0.15（WSL 便携版，127.0.0.1:6379，支持 GETDEL）。
- FastAPI：`127.0.0.1:8000`，`ENVIRONMENT=production`、`CORS_ORIGINS=["https://wrtqaf-ip-39-170-26-199.tunnelmole.net"]`、`TRUST_PROXY_HEADERS=false`。
- arq worker：`app.workers.analysis.WorkerSettings`（分析任务、reconciler、过期录音清理、每小时验证码/未验证账号清理）。
- 前端：使用 `VITE_API_URL="https://bh8uit-ip-39-170-26-199.tunnelmole.net"` 构建的 `frontend/dist/index.html`，由 `python -m http.server 4173 --bind 127.0.0.1 --directory frontend/dist` 提供。
- 公网隧道：Tunnelmole 前端 `https://wrtqaf-ip-39-170-26-199.tunnelmole.net`、API `https://bh8uit-ip-39-170-26-199.tunnelmole.net`（Cloudflare quick tunnel 在本机出口被 429 限流，localhost.run 免费带宽约 1.4KB/s 不可用）。
- 验证：公网前端 200、`/api/v1/health/ready` 200、API CORS 允许前端 Origin、Playwright 公网 HTTPS 真实账号登录→题库 10 套→设备检测全部通过且 `isSecureContext=true`、无 pageerror；`security_scan.py` 通过；前端包内无后端密钥；无付费调用与真实数据删除。
- 重启方法：Redis（见本地开发启动命令）→ 启动 API/worker（设置上述环境变量）→ `cd frontend && VITE_API_URL=<API 公网地址> npm run build` → 启动静态服务 → 重新建立两条 HTTPS 隧道并更新 `CORS_ORIGINS` 后重启 API。永久部署时请按下方 Docker Compose 或容器平台配置真实域名与 HTTPS，CORS 仅列该域名。


### 路演/现场演示补充（2026-12-22）

- 公网预览（Tunnelmole）不支持 WebSocket 升级：浏览器到 API 隧道的 `/ws/realtime` 返回 404，前端会按设计自动降级为“录音后上传分析”；登录、题库、设备检测、文字作答、上传分析与报告在公网可用。
- 现场实时语音演示请在本机浏览器打开 `http://127.0.0.1:4174`（由项目外 `Desktop/aispeak-live/start_local_demo.py` 启动：开发模式 API `127.0.0.1:8001` + 独立 `dist-local` 静态 4174），WS 直连本地 API，不经过隧道；需先运行 `start_preview.py` 保证 Redis 与 worker 在线。
- 演示账号、预览/本地地址与重启命令保存在 `Desktop/aispeak-live/`（`demo-account.txt`、`urls.json`、`start_preview.py`、`start_local_demo.py`），不进入仓库。
