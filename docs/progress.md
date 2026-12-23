# AISpeak 项目进度

## 当前基线（2026-12-16）

- 当前阶段：板块 0 准备与基线存档；M0 尚未通过。
- 已有前端：`frontend/` 为 Vue 3 + TypeScript + Vite + Pinia + hash 路由，包含暖色视觉、登录态与路由守卫、IELTS/TOEFL 题库展示、多类型收藏、分钟制热力图、个人中心、帮助与反馈、卡通头像等。
- 前端数据边界：登录、头像、收藏、活动和反馈均为 localStorage 本地演示，不代表真实鉴权、上传、评分或云端同步。保留 `frontend/dist/index.html` 离线单文件演示路径。
- 当前没有 `backend/`、`supabase/`、`knowledge/`、`spikes/`；本轮不重写现有前端业务代码。
- 已有前端验证基线：此前 3 个测试文件、23 项测试通过，生产构建通过；本任务收尾再次执行并记录实际结果。

## 环境自检（只记录状态，不记录密钥）

- Python：已安装；uv：已安装；Node.js/npm：已安装。
- git/gh：已安装；gh 登录状态：已设置。
- Docker：未安装；Redis CLI/服务：未安装/缺失；本地 Redis 不可用。
- ffmpeg/ffprobe：已安装。
- `backend/.env`：缺失；`frontend/.env`：缺失；M0 所需外部服务变量均缺失。
- 结论：DeepSeek、MOSS、Supabase、Embedding 的真实验证受密钥/账号授权阻塞；Redis 还受本地环境阻塞。不得用 mock 结果勾选 M0 通过。

## 路线图与退出条件

| 阶段 | 退出条件 | 依赖输入 | 预计产出 |
|---|---|---|---|
| 板块 0 准备 | git 基线、协作规则、环境清单和首个 commit 完成 | 当前已完成；真实服务变量仍需用户配置 | `.gitignore`、`AGENTS.md`、本文件、PRD Changelog |
| M0 技术验证 | DeepSeek 合法 JSON、MOSS 双工、Supabase JWKS/signed upload、BGE-M3 1024 维均有真实证据；`docs/m0-checklist.md` 四项通过 | Supabase、MOSS、DeepSeek、Embedding 密钥与账号；Redis；必要的控制台授权 | `spikes/` 四个最小脚本、M0 证据与降级决策（如有） |
| M1 基础与内容 | migration/RLS/Auth 可用，题库导入，rubric 无待核对项，官网与前端骨架保持可验收 | M0 通过；Supabase SQL 执行；授权题目与 rubric 核对 | FastAPI 骨架、Supabase migrations、题库/规则快照、真实 Auth 接口 |
| 知识库与 RAG | P0 文档授权核对、入库幂等、检索返回合法来源，Recall 指标可测 | 官方资料核对、Embedding 服务、文档授权 | `knowledge/`、ingest/query 脚本、检索契约 |
| M2 离线闭环 | 录音上传→异步分析→证据报告→复练真实跑通；pytest 与审查通过 | M1、知识库、Redis、ASR/DeepSeek、Storage | API、worker、上传/分析/报告/复练主链路 |
| M3 实时语音 | PCM、字幕修订、播放回执、打断、重连与降级真实通过 | MOSS 可用配额、长连接环境、浏览器麦克风 | ticket、MOSS 代理、PCM 采集播放与实时练习 |
| M4 质量与成本 | 检索金标、校准记录、额度、埋点和成本报告完成；未达评分闸门时隐藏营销估分 | 授权校准样本、人工评分、真实 usage/价格 | 评估脚本、成本/额度/埋点与质量记录 |
| M5 硬化与试点 | 安全/负载/浏览器/隐私验收完成，Edge 离线包可用；发布决策另行授权 | 部署与试点授权、测试账号、真实设备、必要的 200 份校准样本 | 部署配置、检查清单、可验收演示包；不自动公开部署 |

## 本任务完成内容

- 初始化 `main` 分支，新增根目录 `.gitignore` 与 `AGENTS.md`。
- 在 PRD 末尾增加统一 Changelog，并补记前端本地演示基线。
- 创建本进度文件，记录环境、路线图和当前阻塞。
- 本任务不修改前端业务代码，不推送 GitHub。

## 遗留问题与下一步

1. 用户需自行准备 Supabase、MOSS、DeepSeek、Embedding 的配置，并只写入本地 `.env`；不得把密钥贴到对话或提交仓库。
2. 用户需提供可用的 Redis（安装/启动 Docker，或提供合规的 Upstash 连接），以及 Supabase 控制台扩展、JWKS、私有 `recordings` bucket 配置。
3. 配置完成后先运行 M0 四个最小真实验证，记录 model、token/usage、JWKS/数据库/存储和向量维度证据；未通过不得冻结 M1 接口与迁移。
4. 当前没有可宣称的 M0 通过项，也没有真实后端、数据库或实时语音结果。

## M0 离线准备（2026-12-16）

- 新增 `backend/.env.example`、`frontend/.env.example` 和 `backend/pyproject.toml`，只含占位符与 PRD 指定依赖，不含真实密钥。
- 新增 `spikes/deepseek_json_test.py`、`moss_smoke.py`、`supabase_connect_test.py`、`embedding_test.py`；脚本只在显式运行时调用真实服务，分别校验 JSON 证据、MOSS 会话/PCM/usage、Supabase JWKS/扩展/私有桶/signed-upload grant 和 1024 维向量。
- 新增 `scripts/check_env.py` 与 `docs/m0-checklist.md`，只输出变量“已设置/缺失”及真实证据栏，当前四项均未通过。
- 已核对 Supabase changelog、JWKS、Storage signed upload、DeepSeek JSON Output 和 MOSS-Live 官方协议；signed-upload token 不打印，MOSS 密钥只在握手头，未收到 usage 不得记为 0。
- 验证：4 个脚本 `py_compile` 通过；`pyproject.toml` 解析通过；环境检查报告缺失 20 项；前端 `npm run test` 23 项通过、`npm run build` 通过。未调用任何外部服务。
- 新增阻塞：系统 Python 不是 3.11，`openai`/`asyncpg`/`httpx`/`websockets`/`supabase` 依赖未安装；`uv.lock` 暂未生成。需要用户准备 Python 3.11 后再执行 `uv sync --project backend`。
- 下一步：用户完成一次性环境/账号准备后，先运行 `python scripts/check_env.py`，再按 `docs/m0-checklist.md` 做四个最小真实验证并填证据；M0 未通过前不开始 M1 migration 或接口冻结。

## 自主边界修正与环境准备（2026-12-16）

- 已更新 `AGENTS.md`：用户级 Python/依赖安装、`.env` 模板实例、测试音频、无需管理员权限的 Redis、可由 SQL/CLI 完成的 Supabase 配置、测试/文档/commit 均由助手直接执行；只有账号授权、真实密钥填写、UAC/系统配置、不可逆外部副作用、未定义产品决策、连续三次失败或上下文耗尽才暂停。
- 已执行 `uv python install 3.11`，随后 `uv sync --project backend`；Python 3.11 与 `openai`、`asyncpg`、`httpx`、`websockets`、`supabase`、FastAPI 等导入检查通过，生成 `backend/uv.lock`。因当前 PyJWT 没有 `cryptography` extra，依赖声明改为 `PyJWT + cryptography` 并重新锁定。
- 已从模板创建 `backend/.env` 和 `frontend/.env`，没有覆盖已有用户文件；真实密钥仍留空。两个文件均被 git 忽略。
- 已用 Windows PowerShell `System.Speech` 合成英文，再经 ffmpeg 生成 `spikes/input_16k.wav`；13.46 秒、16 kHz、单声道、S16LE，音频文件被 git 忽略。
- Redis 自装路径：WSL 已有发行版但无 redis-server，且当前用户不是 root；未使用 sudo。通过 `apt-get download` 与 `dpkg-deb` 将 Redis 7.0.15 及所需库解压到项目外 `C:\Users\45441\Desktop\redis-portable`，仅监听 127.0.0.1 启动。WSL redis-cli `PONG`、Windows 后端 Python ping、SET/GETDEL 均通过；未选择 Upstash，也不需要用户安装 Docker。
- `scripts/check_env.py` 已增加模板 URL 占位符识别，当前只剩 9 项真实配置缺失：后端 7 项、前端 2 项。四个 M0 脚本在缺密钥时均安全退出，未产生网络模型调用。
- 验证：后端依赖导入通过；4 个脚本语法检查通过；前端 23 项测试与生产构建通过；Redis ping/读写/GETDEL 通过；音频格式检查通过。
- 当前阻塞仅为：用户创建/使用 Supabase 项目并填写约定的本地变量、创建/填写 DeepSeek/MOSS/Embedding API Key，以及确认允许一次最小样本验证。解除后先执行 `python scripts/check_env.py`，再按 M0 清单顺序实测并记录证据。

## M0 真实验证通过（2026-12-16）

- `scripts/check_env.py` 初始确认全部变量已设置。按 DeepSeek → MOSS → Supabase → Embedding 顺序各执行一次最小真实样本，未批量调用。
- DeepSeek：返回 `deepseek-flash`，输入 225 / 输出 183 tokens；JSON 含 1 条 improvement，evidence 为输入转写连续子串，thinking disabled、temperature=0。
- MOSS：首次因脚本把同步文件放入 `async with` 而在联网前失败，修正资源管理后完成真实会话。收到 attach/update、多个 input.transcript.updated/done、184320 字节下行 PCM（约 1.92 秒）和 `session.closed`；usage 为 `audio_duration_ms=21592`、`video_duration_ms=0`、`web_search_count=0`。已生成可播放 output.wav。
- Supabase：配置 URL 原带 `/rest/v1`，已在脚本和本机 `.env` 归一化，不重改密钥。JWKS 返回 1 个非对称公钥；asyncpg 连接成功。通过 SQL 启用 vector/pg_trgm，通过 Storage API 创建私有 recordings bucket（25 MiB、4 种音频 MIME），signed-upload grant 成功且 token 未打印、未上传文件。Email provider 已开启；邮件自动确认关闭，试点前必须恢复真实验证。
- Embedding：`BAAI/bge-m3` 的中英文输入分别返回 1024 维向量，结果为 `[1024, 1024]`，未打印向量。
- 结果：`docs/m0-checklist.md` 四项全部勾选，M0 通过，允许进入 M1。下一步按手册 §3 编写 architecture/API contract、migration 与 FastAPI 骨架；不调用额外付费模型。

## M1 架构、migration 与 FastAPI 骨架（2026-12-16）

- 新增 `docs/architecture.md`、`docs/api-contract.md` 和 `docs/m1-checklist.md`，明确 P0 模块、接口、错误码、权限和当前边界。
- 新增并依次执行 `supabase/migrations/0001_init.sql`、`0002_storage.sql`、`0003_feedback.sql`。public 共 14 张表，RLS 全部启用；public/storage 共 8 条策略，`match_knowledge_chunks` 已创建。小数据阶段暂不创建 HNSW，待首批入库与召回验证后再评估。
- 权限验证：`set role authenticated` 后直读 `practice_sessions` 被 `InsufficientPrivilegeError` 拒绝，未降低 PRD 默认业务表权限。
- 新增 FastAPI 配置、JWKS 验证、problem+json 错误处理和健康检查；`/api/v1/health/live`、`/api/v1/health/ready`、`/docs` 实测均 200，DB/Redis ready。
- 测试：后端 6 项 pytest 通过；修复 uv package=false 的 pytest 导入路径，并补齐 FastAPI CLI 所需 `__init__.py`。前端 23 项测试与构建通过。
- 下一步：自建题库与 rubric、真实 Supabase Auth、知识文档与 ingest/query。知识库批量 Embedding 未获额外调用授权前不执行，不伪称 M1 全部完成。

## M1 题库与 rubric（2026-12-16）

- 新增 `data/questions_seed.schema.json`、`data/questions_seed.json`、校验器和事务导入脚本；实际导入 10 套自建内容。手册“IELTS 各 2 + TOEFL 各 2”合计应为 10 而非验收文字中的 8，按实际数量记录差异。
- 内容状态：6 套 guided published；IELTS Part 2 与 TOEFL L&R 共 4 套因缺少预录音频保持 draft，未放宽 strict 上架规则。TOEFL L&R 各 7 句、Interview 各 4 问且每问 45 秒。
- 校验通过：重复 slug 被拒绝，无音频 strict 发布被拒绝；导入使用单事务 upsert，子题数量已在数据库复核。
- 新增 IELTS/TOEFL rubric 快照，使用自建实施指导与官方参考链接，无 `TODO_VERIFY`；TOEFL raw→band 保持 null，无旧 Task 1–4。
- 验证：前端 23 项测试与构建通过；本文件组不调用模型。
- 下一步：真实 Auth、知识文档与 ingest/query；Embedding 批量调用需单独估算与确认。

## M1 真实 Auth 与知识库准备（2026-12-16）

- 新增 `/me` GET/PATCH，资料查询和更新绑定已验证用户 ID；PATCH 禁止 role 等额外字段，后端测试增至 9 项并全部通过。
- Auth 实测：随机 `example.com` 地址被 Supabase 拒绝后改用项目域名；signup 曾成功创建用户，未确认邮箱登录被明确拒绝。第三次 signup 遇到邮件频率限制后未继续刷接口，改用 admin 创建已确认的一次性用户，密码登录和 GET/PATCH `/me` 均通过，身份与目标回显一致，测试账号已清理。生产未验证邮箱限制保持有效。
- 新增 8 篇自建/官方参考知识文档和 `scripts/ingest_knowledge.py`、`query_knowledge.py`。dry-run 通过：8 篇、16 块，front-matter、分块、checksum/content_hash、1024 维检查与幂等跳过逻辑已准备，未调用 API。
- 完整入库需要 8 次 Embedding 调用（每篇 2 块），随后查询需要 1 次，共 9 次。当前用户只授权过 M0 最小样本，故暂停在费用授权点，不宣称知识已入库或 M1 完成。
- 验证：后端 9 项 pytest、知识 dry-run、前端 23 项测试与构建通过。下一步获得本次 9 次调用授权后执行 ingest、重复运行验证幂等，再用一次查询验证来源与召回。

## M1 完成：知识入库、题库 API 与真实前端会话（2026-12-16）

- 知识入库：首次每篇调用后因 SQL 少传 checksum 参数而在写事务前失败；修正后改为一次批量请求处理全部 16 块，8 篇文档逐篇事务写入成功。最后执行一次真实查询，共 3 次 Embedding 调用，未超过用户授权的 9 次。
- 幂等：重复执行 `--batch` 显示写入 0、跳过 8，未再次调用 Embedding；数据库确认 8 篇、16 块、统一 `BAAI/bge-m3`。
- 检索：`Part 2 如何展开到两分钟` 返回 6 条，包含 Part 2 策略、官方格式与共享复练方法，均有来源和 RRF 分数。
- 题库：新增 `/questions`，只返回 published/current 和必要字段；真实用户联调返回 6 套 guided 内容，子题完整且 reference_answer 不返回。后端测试增至 11 项并全部通过。
- 前端：安装 `@supabase/supabase-js`，新增真实 session 初始化、自动续期、路由异步守卫、登录/注册与本地演示入口、服务状态和题库 API 映射。Node 测试环境强制走本地演示，保留原 23 项断言。
- 浏览器验证：无会话时登录页显示“Supabase 已连接”和本地演示按钮。修复无会话分支未结束 checking 的问题，并为会话检查增加 8 秒超时降级。
- 最终验证：后端 11 项 pytest、前端 23 项测试与构建通过；`docs/m1-checklist.md` 全部完成。下一阶段进入 M2：会话创建、signed upload、submit/arq、转写、分析、报告和复练，不扩大 P1 范围。

## M2 真实会话与上传切片（2026-12-16）

- 新增 `0004_recording_upload_state.sql`，允许上传前元数据占位；已执行并验证 byte_size/duration/sha256 可空、upload_status 必填。
- 新增 `POST /sessions`：只接受 published/current 题目，校验 allowed_modes，服务端生成规则快照和 responses；同用户同 Idempotency-Key 返回同一会话，跨用户 GET 为 404。JSONB instructions/rules/metrics 均做类型归一化。
- 新增 upload-url：按 `{user_id}/{session_id}/{response_id}.{ext}` 生成路径，MIME 主类型白名单，signed token 仅返回给当前用户；不写日志。
- 实际联调：创建会话及重复请求通过；官方 SDK 实际上传 `input_16k.wav` 成功。手工 signed URL 出现 InvalidSignature 后改官方 SDK，错误输出统一脱敏。
- submit：官方 admin SDK 下载对象，校验非空、≤25MiB 和 SHA-256，更新 response/session、创建唯一 analysis job 并 enqueue arq。重复 submit 返回同一 job；第二用户访问为 404。当前 processing，未宣称分析完成。
- 验证：后端 13 项 pytest、两用户真实上传/提交联调、前端 23 项测试与构建通过。下一步实现 worker/ffprobe/ASR/scoring/report/retry 和前端离线闭环。

## M2 worker、评分与报告实现（2026-12-16）

- 新增 worker 条件抢占：只有全部 responses 为 submitted 才执行；分布式锁、已有报告幂等、暂时性错误指数退避+jitter、dead-letter 和每 30 秒补偿投递。删除录音后不再下载分析。
- 新增 ffprobe/ffplay 辅助质检：真实 WAV 通过格式、时长和音量检查，无效字节返回 unscorable；时长写入 recording，空/短/低音量不硬给 0 分。
- 新增独立 ASR Protocol 与 FasterWhisper 实现，真实模型调用在线程执行，MockTranscriptAdapter 仅用于显式测试。
- 新增 RAG、DeepSeek JSON 候选和修复重试一次；strength/improvement evidence 都必须是连续子串，citation_ids 必须是本次检索白名单。IELTS 仅四维齐全计算 half-up，TOEFL 11 项才求 raw total，section band 始终 null。
- 新增报告列表/详情、失败重试、completed 复练（新 session + retry_of + 第一优先维度）、录音删除和报告 1–5 分反馈。复练不覆盖旧报告。
- 验证：后端 23 项 pytest 通过，worker/cron 导入通过，前端 23 项测试与构建通过。尚未执行真实 ASR、Embedding 检索或 DeepSeek 分析，因此没有真实报告。
- 下一步：安装 faster-whisper 并实测本地转写；随后单独授权一次 RAG Embedding 与一次 DeepSeek 分析（如需修复最多再 1 次）后才能执行真实 worker 联调。

## M2 本地 ASR 实测（2026-12-16）

- 已通过 `uv add --project backend faster-whisper` 安装并锁定依赖。
- Hugging Face 默认下载连接重置，镜像 API 又遇短期 429；改用直接文件 URL 下载 config/tokenizer/vocabulary/model.bin 到项目外 `C:\Users\45441\Desktop\whisper-small`，无系统代理或全局配置修改。
- 本地 faster-whisper small 已真实转写 `input_16k.wav`，输出与合成英文一致：`Welcome to this English speaking practice...different cultures every day.` 未使用 Mock 或云端 ASR。
- 新增 `WHISPER_MODEL_PATH` 配置，worker 与 `spikes/asr_smoke.py` 均从后端环境读取；示例默认 `small`，本机使用项目外模型目录。
- 验证：后端 23 项 pytest、前端 23 项测试与构建通过。下一步需单独授权 1 次 RAG Embedding 和 1 次 DeepSeek 分析（仅校验失败时允许再修复 1 次），然后执行真实 worker 联调。

## M2 真实分析与复练通过（2026-12-16）

- 用户授权 1 次 RAG Embedding、1 次 DeepSeek 分析及必要时修复后，真实 worker 已完成上传→ffprobe→FasterWhisper→RAG→DeepSeek→报告→复练。
- 报告：1 个亮点、3 个改进、6 条引用；实际 `deepseek-flash` 输入 1514、输出 701 tokens。strength/improvement evidence 均为最终转写连续子串，citation_ids 均来自本次检索白名单，section_band_estimate=null。
- 复练创建新 session，retry_of_session_id 与第一优先维度正确，旧报告保留。删除录音返回 204，文本报告继续可读；关联测试用户和音频均清理。
- 联调中修复：Redis localhost IPv6/IPv4 解析、RAG chunk UUID JSON 序列化、JSON 顶层 type 元数据、修复路径 usage/白名单初始化、发音 null 维度，以及模型返回 3 个亮点。最终 schema/提示词强制恰好 1 个亮点，未通过截断掩盖错误。
- 验证：后端 23 项 pytest、真实分析与复练、删除录音、前端 23 项测试与构建通过。下一步接入设备检测、录音上传、轮询、报告和复练前端主链路。

## M2 前端真实流程接入（2026-12-16）

- `DeviceCheckView` 改为真实安全上下文、麦克风、扬声器、网络与 MediaRecorder 检查，支持 5 秒真实试录回放和语音试听。
- `PracticeView` 创建或恢复真实会话，使用服务端 prep/speak 秒数、MediaRecorder 采集、signed upload 和 submit；上传成功才完成活动并进入分析，不再使用假字幕/假上传。
- `AnalysisView` 只轮询数据库状态，支持 failed 重新入队、unscorable/cancelled 提示和 2 秒至 10 秒退避。
- `ReportView` 读取真实报告、维度、指标、证据、引用、转写与版本，支持 retry、评分反馈、收藏和本地示例回退。后端报告增加 question_id/transcript，session 增加 recording_id/status。
- 验证：后端 23 项 pytest、前端 23 项测试与构建通过。真实浏览器测试账号已创建，但内置 Browser 后台 click/Enter 未触发登录提交，未宣称真实浏览器点击验收通过；后续需在可见浏览器补做。
- 下一步：M3 ticket + MOSS 代理 + PCM/字幕/打断/重连与 M4/M5 硬化，保留该人工验收缺口。

## M3 实时语音后端与前端接入（2026-12-16）

- 新增 30 秒单次 ticket、SHA-256 Redis 摘要、GETDEL 消费、active 并发锁/续期/释放；REST 使用 `/api/v1`，WS 独立使用 `/ws/realtime`。
- MOSS 代理只转发白名单 action 与 PCM，Authorization 仅服务端握手；事件队列持久化 provider_session_id、turns、session.closed usage，并在关闭前 drain + task_done。
- 实测：ticket 与并发拒绝通过；15 个转写事件；turns=4、usage_events=1、provider_session_id 正常；usage 为 audio_duration_ms=20203、video=0、search=0。测试用户和关联数据已清理。
- 前端新增 PCM capture worklet、48k PcmPlayer、播放回执、stop 清队列、字幕和最多 5 秒关闭等待。实时失败明确切换录音后上传分析，不伪造实时字幕或说话状态。
- 联调修复：REST/WS 前缀、Redis bytes、reloader 端口残留、CORS 本地 origins、队列提前取消和 task_done 缺失。
- 验证：后端 25 项 pytest、真实 MOSS 双工与持久化、前端 23 项测试与构建通过。可见浏览器打断/重连仍需人工验收，不宣称 M3 全部完成。
- 下一步：M4 质量/成本/额度/埋点与 M5 安全、部署、隐私、负载和最终验收。

## M4 额度、检索与成本质量硬化（2026-12-16）

- 新增 `analytics_events` migration 与 RLS，埋点只保留 exam/task/mode/version/latency/failure 等白名单字段；匿名 key 稳定但不保存原 UUID、音频、完整转写或邮箱。
- 每月 3 次分析、2 次 5 分钟实时额度已接入；超限 429。会话/上传/realtime ticket 增加 60 秒用户限流。
- practice_started/practice_submitted/report_completed/report_viewed/retry_started/recording_deleted/feedback_rated 已接入。
- 检索金标 10 条真实执行：Recall@5=100%（10/10），MRR=0.9500。
- `cost_report.py` 只汇总真实 usage；测试用户级联删除后当前无 retained usage，明确不估算金额或毛利。
- `calibration_metrics.py` 只计算已有人工仲裁与模型分的 MAE、容差一致率、Spearman 与 bias；空样本明确拒绝宣称 §6.7 通过。
- 验证：后端 31 项 pytest、前端 23 项测试与构建通过。下一步 M5 部署、隐私、安全、负载与最终验收。

## M5 部署、安全与短时负载（2026-12-16）

- 新增 backend Dockerfile、.dockerignore、docker-compose（api/worker/redis 分进程）、deploy/security/privacy/pilot/e2e 文档。当前无 Docker，未执行镜像构建；Compose 只做配置交付，不宣称已启动。
- FastAPI 增加 nosniff、X-Frame-Options=DENY、CSP frame-ancestors='none'，生产启用 HSTS；新增响应头测试。
- 新增 `scripts/security_scan.py`，只输出路径不输出匹配内容；本次未发现常见密钥、数据库密码或私钥形状。
- 新增 `scripts/load_health.py`，50 并发 10 秒健康检查：2645 次请求全部成功，P95=0.625s，总耗时 10.3s。此结果不代替 50 条实时会话连续 30 分钟负载。
- 新增 deploy/privacy/security/pilot/e2e/m5 清单，明确真实浏览器点击、200 份校准、真实成本、30 分钟负载和公开试点仍需完成或另行授权。
- 验证：后端 32 项 pytest、前端 23 项测试与构建通过；M0→M4 的真实链路、报告、复练、检索和额度均有证据。当前还不能宣称 P0 发布门槛全部通过。
- 下一步：可见浏览器端到端点击、实时打断/重连、完整 30 分钟负载、校准/成本与公开试点授权。

## 可见 Edge 闭环验收与稳定性修复（2026-12-17）

- 真实登录与题库：可见 Edge 使用一次性测试账号登录，成功读取 6 套 published/current 题目，服务降级提示消失。
- 浏览器主链路：在独立 Edge 测试配置中使用 Chromium `--use-file-for-fake-audio-capture` 指向自建 `input_16k.wav`，完成实际音量检测→35 秒 MediaRecorder WebM→signed upload→arq→FasterWhisper/RAG/DeepSeek→报告→复练报告。该方式验证浏览器与真实后端，不冒充真实硬件。
- 报告证据：原会话 `ad778b6a-f8e6-43b3-ac49-8aaca7495abb` 与复练 `f0cedd07-c03d-41a5-8e86-e3bdf86fe44e` 均 completed/guided，复练 `retry_of_session_id` 指向原会话；两份报告各 1 个亮点、3 个改进、6 条引用，发音均保持未评估。DeepSeek 实际 usage 分别为 1573 输入+658 输出、1565 输入+678 tokens；MOSS realtime 记录 33617ms。
- 修复创建会话：新增 `/practice/new`，创建后替换真实 session URL，解决真实题目 UUID 被当成 session UUID 导致的 404；真实/演示上传文案按会话类型区分。
- 修复 WebM 质检：流式 WebM 没有 `format.duration` 时，使用实际 ffmpeg 解码时间戳；不再抛 `KeyError`。新增无元数据时长回归测试。
- 修复重试队列：arq 执行 ID 改为数据库 job ID + 尝试序号，同一尝试幂等，新尝试不被旧 `arq:result` 去重；此前卡住的重试由 cron 自动恢复并完成。
- 修复复练显示：会话 API 增加题目显示元数据，复练页考试/题型/模式/提示使用服务端数据，不再默认显示演示 Part 2 strict；真实复练已核对恢复 Part 1 guided 和两条提示。
- 修复真实音量与额度：设备页使用 AudioContext + AnalyserNode 采样，不再显示固定音量数组；侧栏接入 `GET /me/quota`，两次 DeepSeek 后显示真实剩余 1/3，真实账号不再显示演示通知。
- 修复日志安全：Uvicorn access/error 日志对 ticket/token/access_token 查询参数脱敏，新增测试；已出现的测试 ticket 为单次已消费值，未写入仓库或文档。
- 真实硬件结果：普通 Edge 两次 35 秒 WebM 均成功上传，但实测 -91 dB，按 unscorable 处理；系统语音/ffplay 外放不能证明麦克风可用。新增实际音量检测后，静音设备会阻止正式练习，仍需真实硬件复测。
- 验证：后端 35 项 pytest、前端 23 项测试与生产构建通过。可见 realtime 开始/停止和 usage 持久化通过；插话/播放回执与断网重连仍未验收。
- 下一步：真实硬件麦克风、实时插话/重连、50 条实时 30 分钟、移动/弱网/备份演练、200 份校准与真实成本预算；公开部署和试点仍需单独明确授权。

## 批次 1A：零付费权限与安全矩阵（2026-12-17）

- 新增 `spikes/security_matrix_smoke.py`：两个一次性账号实测 session/report/upload-url/realtime-ticket/recording 跨用户全部 404、匿名 401；报告仅为权限夹具，不用于评分证据。Storage 验证私有路径、伪造 MIME、空文件、25 MiB+1、1 秒签名过期及删除失效；真实 Redis ticket 绑定、GETDEL 单次消费与并发 429 通过。测试对象与账号自动清理。
- 新增 `scripts/verify_rls.py`：15 张 RLS 表在 anon/authenticated 下直读/写入均拒绝；public SECURITY DEFINER=0；recordings 私有桶与 25 MiB 上限通过。
- 后端新增 7 项回归：ticket TTL/active 刷新、错误归属释放、PCM/receipt action 白名单、短/静音音频、嵌套敏感埋点、生产 HSTS/CORS、生产 localhost CORS 拒绝。`Settings` 新增生产本地 CORS 校验。
- 实测首轮修正：报告夹具不能用受限 PostgREST service_role 插入，改与后端一致的数据库连接；他用户路径测试目录写错后修正并清理误传对象，不保留孤儿音频。
- 验证：后端 42 项 pytest 通过；RLS 和两用户脚本通过；基线前端 23 项测试与生产构建通过；零 DeepSeek/Embedding/MOSS 调用。30 天过期清理、账号删除仍未完成。
- 下一步：批次 1B 实现 realtime 重连≤3、strict interrupted、播放回执与 strict 无追问。

## 批次 1B：实时重连、取消/中断与播放回执（2026-12-17）

- 前端新增 `RealtimeReconnect`：最多三次重连、退避、成功后重置、主动停止/正常 session.closed 不重连；三次失败后保留 MediaRecorder 上传降级。Vitest 覆盖恢复、上限和主动停止。
- 新增 `POST /sessions/{id}/cancel` 及 `reason=exit/refresh`：strict 进入 interrupted，guided 进入 cancelled；重复取消幂等，其他终态 409，他人 404。`docs/api-contract.md` 已同步，400 统一 `RECORDING_INVALID`。
- 恢复已有 strict 活动会话时先取消再显示终止状态，不重新计时；主动退出先调用取消 API。upload-url/submit 增加会话状态约束，`session.closed` 不覆盖 cancelled/interrupted。
- strict Part 2 与 TOEFL L&R 新增 `is_strict_monologue`/`examiner_prompt`，MOSS 转发层丢弃 AI 音频、output 字幕和 response.audio 事件；前端同步防御，不依赖提示词或文案。
- `PcmPlayer` 支持 chunk/final completed、stop played_audio_ms、重复 stop 不重复回执；`response.interrupted` 清理播放和字幕。前端新增 5 项 realtime/播放测试。
- 真实一次性账号脚本新增：guided cancelled 与重复取消幂等、strict refresh interrupted、取消后 upload-url 409。全过程零付费调用。
- 验证：后端 44 项 pytest、前端 28 项测试与生产构建、真实取消/权限脚本全部通过。真实 MOSS 插话和真实断网重连仍待授权，不宣称完成。
- 下一步：批次 2 离线包、响应式、Three.js 生命周期、失败路径与备份预检。

## 批次 2：离线浏览器验收与运维预检（2026-12-17）

- 新增开发用 `@playwright/test`、`playwright.config.ts` 和 `test:e2e:local`，使用已安装 Edge，不增加生产依赖。Vitest 排除 e2e 目录，测试截图写入被忽略的 `test-results/`。
- 真实 Edge 12 项通过：dist file:// 离线深链/本地登录/示例报告/profile、WebGL 禁用静态回退、1440/1600/1920/375/390 无整页横向溢出、375/390 热力图内部横滚、20 次路由循环 canvas 不累积、麦克风拒绝禁止练习、题库服务失败明确本地演示。
- 响应式用例同时覆盖 reduced-motion，并人工抽查 1920/375 官网与 390 个人中心截图；首版 reveal 未触发的截图未作为通过证据，修正后版式与内容均可见。
- `AvatarScene.cleanup()` 统一初始化失败与卸载的 RAF、observer、监听器、geometry/material/renderer 释放且幂等；活动迁移增加 0/59/60/119/120/179/180 秒边界测试。
- 新增 `scripts/backup_restore_preflight.py`：backup 使用只读事务，实测 10 题、7 会话、2 报告、8 文档/16 块等计数；pg_dump/pg_restore 当前缺失。restore 使用临时 plain SQL 和 `aispeak_restore_check` 目标，只验证格式与隔离，不创建数据库或恢复数据；临时文件已清理。
- 验证：后端 45 项 pytest、前端 29 项测试与生产构建、Edge 12 项全部通过，零付费调用。真实移动设备、真实备份恢复和 pg 工具安装仍待后续条件。
- 下一步：批次 3 成本/校准、过期清理、Docker 前检和 4 套 draft 自建音频发布。

## 批次 3A：成本、校准、保留期与部署前检（2026-12-17）

- `cost_report.py` 按 session 输出真实 usage，DeepSeek 分输入/输出 token、MOSS 分毫秒；新增 `docs/cost_rates_template.csv`，只有单价/币种/来源/确认人齐全才计算组成成本，未确认不输出总成本或毛利。实测 retained usage 输出保持“单价未确认”。
- `calibration_metrics.py` 要求 rater1/rater2/仲裁/模型分与评分者 ID 齐全；每考试 ≥200 份且 ≥2 名评分者才 eligible，空样本明确拒绝。`docs/calibration_template.csv` 增加评分者、模型/rubric、授权和匿名字段。
- 新录音 `expires_at=now()+30 days`，与 1 小时 signed upload 凭证分离；worker 每日 03:17 清理到期对象，存储删除失败保留下次重试。仅用假存储验证删除顺序，未清理现有录音。
- 新增 `docker_preflight.py`：静态 Dockerfile/Compose/.dockerignore、变量名、lockfile 和前端入口通过；本机无 Docker，明确未构建镜像。`docs/deploy.md` 已补命令。
- 验证：后端 49 项 pytest、前端 29 项测试与生产构建通过，零付费调用。真实单价、200 份校准、实际清理和 Docker 构建不冒充完成。
- 下一步：批次 3B 仅为现有 4 套 draft 生成 16 个自建 TTS 提示音频并发布到 10 套。

## 批次 3B：现有 draft 自建音频与发布（2026-12-17）

- 新增 `0006_question_prompts.sql` 并执行，创建公开 `question-prompts` 内容桶，只放自建已发布题目音频，与用户私有 `recordings` 分离。
- `generate_prompt_audio.py` 严格限制现有 4 套 draft/16 个子题，使用 Windows `System.Speech` 本地生成并转 16kHz 单声道 WAV；记录 generator/source/reviewed_by=“Qoder AI 辅助审题（非真人）”、human_review=pending，不冒充真人录音。
- 两套 IELTS Part 2 与两套 TOEFL L&R 已发布，当前五个任务族各 2 套、总计 10 套。`validate_questions.py` 强制 strict 音频与 provenance；真实 `/questions` 返回 10 套且不泄漏 reference_answer，两个抽样公开音频均 200 audio/wav。
- `import_questions.py` 从先删后插改为 `question_id+seq` upsert，只清理无历史响应引用的旧子题；首次导入因 FK 回滚后未产生半套数据，修复后事务成功。
- `PracticeView` 增加预录题目音频播放、失败提示和 L&R 每会话一次限制；开始作答/卸载停止音频，strict 无 AI 追问的后端防护不变。
- 新增 `docs/content-expansion-estimate.md`：补齐到 50 套还需 40 套/112 个提示单元，估算 24–32 小时；默认本地 TTS 现金 API 成本 0 元，未获确认前不生成。
- 验证：后端 49 项 pytest、前端 29 项测试与生产构建通过；真实发布与音频访问通过；零付费调用。多子题端到端作答仍是既有前端限制，报告列为后续 P0 修复，不扩当前任务。
- 下一步：汇总全项目报告、handoff 与待用户操作清单，真实付费/硬件/部署事项不执行。

## 全项目交付报告与 handoff（2026-12-17）

- 新增 `docs/full-project-report.md`，按约定 0–12 节记录：元信息、真实结论、P0/§15.3 矩阵、功能、前后端、15 表/2 桶/Redis、变量名、部署、测试、风险、下游 P0–P2 待办和附录。
- 报告明确新增边界：多子题首 item 限制、guided 重录、真实 History API、deviceReady 绕过、重连旧 PcmPlayer 资源、账号删除契约未实现、422 契约差异和本地离线练习无执行分支，避免后续误判功能完成度。
- 新增 `docs/handoff.md`：功能基线 HEAD、5 个批次、49/29/12 测试汇总、未验收原因、逐项用户操作与验收方式，以及给下游 Claude Code 的第一句指令。
- 本轮报告与 handoff 编写未调用 DeepSeek/Embedding/MOSS；付费脚本、50 条 30 分钟、真实硬件/邮件/移动/备份/Docker、校准/成本和公开试点全部保留待授权或待用户操作。
- 验证：后端 49 项 pytest、前端 29 项测试与生产构建、Edge 12 项通过；报告路径引用检查与 secret scan 通过。下一指令由用户决定，不自动 push 或部署。

## P0-1 多子题逐项状态机（2026-12-17）

- `PracticeView` 新增 `currentItemIndex/currentRule/sessionResponses`，按 seq 对齐服务端 rules 与 responses，逐项 prep/listen/speak/upload；`itemPosition` 显示当前项，全部完成后才进入分析页。
- `sessionReady` 在 rules/responses 恢复前禁止录音，修复空 response 上传；创建后的 URL 改为 `window.history.replaceState`，避免组件重挂载把新 strict 会话误判为刷新中断。
- `submit_response` 在事务内统计未提交 responses：非最后子题保持 recording 且 `job_id=null`，最后子题才 processing 并创建唯一 analysis job；重复提交返回当前 session 状态。
- 新增 `spikes/multi_response_smoke.py`：真实 Interview 4 问前 3 项 recording、最后 processing，短音频最终 unscorable，无 DeepSeek。
- 新增 `frontend/e2e/multi-item.spec.ts`：真实 Edge + 短音频采集，阻止 realtime ticket 后 L&R 7 句与 Interview 4 问全部逐项上传并进入 unscorable。`global-setup.ts` 生成短测试 WAV，文件仅位于被忽略的 test-results。
- 调试修正：sessionReady 防止早点击、MediaRecorder 等待数据块、7 次本地 ASR 的最终等待按真实时长调整；两项最终均为 empty_transcript，不触发付费分析。
- 验证：后端 49 项 pytest、前端 29 项测试与生产构建通过；Edge 多子题 2 项通过，零付费调用。下一项 guided 提交前重录。

## P0-2 guided 提交前重录（2026-12-17）

- `PracticeView` 新增 `review` 阶段、`recordedBlob/recordingUrl/recordingAttempt`：guided 停止录音后显示真实 audio 回放，可重录或确认上传，不提前创建分析任务。
- 重录只清理本地 Blob/URL 并递增 attempt，不调用 upload/submit；最终仍使用同一 responseId 和原幂等键，下一项时释放 URL 并重置 attempt。上传失败可复用原录音重试，不重复进入 review。
- 新增 `guided-rerecord.spec.ts`：真实 Edge 两次录制，第一次 submit=0，第二次确认后 submit=1，session URL 不变并进入 Interview 下一项；realtime ticket 被阻止，第一子题不创建分析 job，零付费调用。
- 验证：后端 49 项 pytest、前端 29 项测试与生产构建、guided Edge 1 项通过。下一项重连播放器资源释放。

## P0-3 重连 PcmPlayer 资源释放（2026-12-17）

- 新增 `replacePcmPlayer` 结构化泛型，只要求 `close()`；`connectRealtime` 每次创建新播放器前 await close 旧实例，避免多次重连遗留 AudioContext。
- Vitest 连续替换 first→second→third，确认关闭顺序为 first、second；构建通过，未改变重连业务策略或暖色视觉。
- 验证：后端 49 项 pytest、前端 30 项测试与生产构建通过，零付费调用。下一项 deviceReady 路由守卫。

## P0-4 首次练习 deviceReady 路由守卫（2026-12-17）

- `router.beforeEach` 新增 `/practice/new` 检查，未完成设备检测时重定向 `/device-check`；已有 session UUID 不受此限制，恢复、复练和 strict 中断逻辑保持。
- 新增 `device-guard.spec.ts`：新练习被导向设备页，已有 UUID 不再重定向并进入实际会话恢复错误处理，证明不是简单拦截所有 practice URL。
- 验证：后端 49 项 pytest、前端 30 项测试与生产构建、device guard Edge 1 项通过，零付费调用。下一项真实 History API。

## P0-5 HistoryView 真实报告与演示分区（2026-12-17）

- `GET /reports` 增加 mode/retry_of_session_id；`fetchReports` 映射真实标题、时长、WPM、焦点维度、raw_score（无则未评分）、复练来源和当月开口时长，不使用固定演示统计。
- `HistoryView` 真实账号显示“真实记录 · Supabase”，不显示演示复练对比；本地演示保留固定示例并标“演示记录 · 本地数据”。真实加载失败显示错误，不偷换演示历史。
- 新增 `history.spec.ts`：真实账号 2 条 Hometown 报告、无固定 Part 2 演示标题、无演示 compare；清空认证并刷新后，演示历史仍可读且标识明确。
- 验证：后端 49 项 pytest、前端 30 项测试与生产构建、history Edge 1 项通过，零付费调用。下一项 422 problem+json。

## P0-6 422 problem+json 合同（2026-12-17）

- `app/main.py` 新增 `RequestValidationError` handler，统一 422 `application/problem+json`：`VALIDATION_ERROR`、status、request_id、retryable=false，detail 不含原始输入。
- `docs/api-contract.md` 增加该错误码与脱敏规则；认证场景测试使用依赖覆盖，验证 bad-uuid 不出现在响应体。
- 验证：后端 50 项 pytest、前端 30 项测试与生产构建通过，零付费调用。下一项题库 next_cursor 分页去重。

## P0-7 题库 next_cursor 分页去重（2026-12-17）

- `fetchQuestions` 支持 cursor 参数；新增 `fetchAllQuestions` 逐页读取并以 Map 按题目 ID 去重，QuestionsView 只在全部页面成功后使用 server 数据，任一页失败明确回退本地演示。
- `questions.test.ts` 覆盖三页游标和跨页重复 ID；`auth_me_smoke.py` 增加真实 limit=2 五页读取，得到 10 个唯一 ID 且无 reference_answer。
- 验证：后端 50 项 pytest、前端 31 项测试与生产构建、真实分页 smoke 通过，零付费调用。下一项一次性账号删除审计流程。

## P0-8 一次性账号删除审计流程（2026-12-17）

- 新增 `DELETE /me` 与 `AccountDeleteConfirm`，必须提交 `DELETE_MY_ACCOUNT`；先写 `account_deletion_requested` 审计，清理本人录音，再删除 Auth 用户并更新 detail=deleted，失败返回 503 且审计 failed。
- 新增 `0007_account_deletion_audit.sql` 并执行：admin_id 可空、ON DELETE SET NULL，保留删除后审计。`docs/api-contract.md`、`deploy.md`、security 清单已同步。
- `get_current_user` 每次 JWT 验证后检查删除审计，已删除用户即使持未过期 access token 也返回 401；新增 deleted-account 单测。
- 新增 `spikes/account_delete_smoke.py`：一次性账号实测 202/audit_id、旧 token 401、admin_id=NULL、审计 deleted、录音签名失效。未触碰真实账号或现有录音，零付费调用。
- 调试修正：UUID 显式转字符串、JSONB 解析、httpx DELETE 使用 request、避免把 Supabase 短期 token 行为误当账号未删除。
- 验证：后端 51 项 pytest、前端 30 项测试与生产构建通过。下一项专用过期录音集成测试。

## P0-9 专用过期录音集成清理（2026-12-17）

- `cleanup_expired_recordings` 增加可选 `only_recording_id`，用于限定集成测试范围，日常 cron 不传时仍按原到期队列处理。
- 新增 `spikes/expired_recording_cleanup_smoke.py`：一次性账号创建专用对象并设为 2020 年过期，仅该 recording ID 执行清理；Storage 对象删除、DB upload_status=deleted/deleted_at、签名 URL 失效均通过。
- 未对现有录音执行清理，未调用任何付费模型；脚本导入路径修正后真实集成通过。
- 验证：后端 51 项 pytest、前端 30 项测试与生产构建通过。第 10 项剩余 40 套内容继续只保留估算，不生成。

## P0-10 最终文档同步与 40 套授权边界（2026-12-18）

- 本轮 9 个代码/测试任务均独立提交：c59516c、138da5b、0696a49、6b9e334、2a1d8de、fee74a1、360b3a8、64e69cb、b4b906e。
- 第 10 项没有生成剩余 40 套，继续沿用 `docs/content-expansion-estimate.md` 的 24–32 小时估算，等待用户确认范围、审题人和 license。
- `docs/full-project-report.md` 与 `docs/handoff.md` 更新当前 HEAD、51 项后端/31 项前端/17 项 Edge 证据、P0 完成表和剩余硬件/付费/人工/授权事项。
- 验证：后端 51 项 pytest、前端 31 项测试与生产构建、Edge 17 项通过；报告路径和 secret scan 通过，未 push、未公开部署。

## 最终版收口 1：脚手架残留清理与忽略规则（2026-12-19）

- 删除全局检索确认无引用的脚手架残留：`frontend/src/components/HelloWorld.vue`、`frontend/src/assets/hero.png`、`vite.svg`、`vue.svg`、`frontend/public/icons.svg` 与空目录 `public/media/`；保留 `favicon.svg`、`pcm-capture.worklet.js` 与暖色视觉资产。
- `.gitignore` 增加 `node_modules_old/`、`*.wav`、`*.pcm`；`frontend/README.md` 改为指向仓库根 README；未删除用户本机 `frontend/node_modules_old/`。
- 验证：全局 `grep` 确认无残留引用；`git ls-files` 确认未跟踪 `.env`、`node_modules`、`dist/`、`test-results`、`*.wav`、`*.pcm`；前端 31 项 Vitest 与生产构建通过。下一步：本地演示数据按邮箱隔离与旧键迁移。

## 最终版收口 2：本地演示数据按邮箱隔离（2026-12-19）

- 新增 `frontend/src/lib/localActor.ts` 统一规范化邮箱；收藏 `aispeak-favorites-v1`、反馈 `aispeak-feedback-v1`、活动 `aispeak-practice-activity-v2` 改为 `{version:2, users:{email:...}}` 结构，头像键大小写规范化。
- 旧键平滑迁移：旧版收藏/反馈全局数组、旧版活动全局 v2 与 v1（按 `floor(seconds/60)` 转整数分钟）在首个登录邮箱加载时迁移一次并重写，不再泄漏给其他邮箱；旧活动 v1 迁移后删除原键。未登录不展示、不写入、不迁移；退出隐藏，同邮箱重新登录恢复；收藏/反馈写入失败不伪装成功。
- 文案同步“按当前登录邮箱隔离保存、不云同步”；修复收藏与活动损坏 storage 的提示；补 Vitest 覆盖跨邮箱隔离、旧键迁移、退出重登、写入失败与损坏数据。
- 冲突记录：PRD §5.7 FAV-1 原规定单一全局收藏键；按用户 2026-12-19 执行文档 B1.3 与报告 §11 P1 要求改为同键内按邮箱分区并保留旧数据迁移，已在 PRD §5.5/§5.7/§5.8 正文同步。
- 验证：前端 Vitest 38 项通过（基线 31 + 新增 7），`npm run build` 通过。下一步：设计系统收敛与报告/历史录音删除。

## 最终版收口 3：设计令牌与共享可访问组件（2026-12-19）

- `frontend/src/style.css` 扩展设计令牌：表面/文字/品牌/暖色强调/成功警告危险/星标/边框/遮罩/阴影/圆角/间距/字号/动效/层级/热力图 0+5 色阶；统一 `.button`（主/次/危险/禁用/加载）、`.icon-button`、`.notice--*`、`.spin` 与 `:focus-visible`；默认按钮 44px、触摸设备下小按钮与图标按钮 44px；保留既有暖色视觉与全部类名。
- 新增 `BaseModal.vue`：`role="dialog"`、`aria-modal`、`aria-labelledby/describedby`、初始聚焦、Tab 焦点陷阱、Esc/遮罩关闭、焦点返回与滚动锁定。
- 新增 `StateNotice.vue`：统一空/加载/成功/警告/错误/离线状态的图标、配色、角色（`role="status"`/`alert`）与操作插槽。
- 验证：前端 Vitest 38 项与 `npm run build` 通过。下一步：逐页应用令牌与共享组件，并接入报告/历史录音删除。

## 最终版收口 4：报告与历史的真实数据、证据高亮与录音删除（2026-12-19）

- 报告页（`ReportView.vue`）：真实报告不再用演示数据兜底——修复此前 `dimensions` 为空时显示演示 6.0/6.0/5.5 维度、亮点/改进/转写/引用回退演示内容的问题；缺字段显示明确空态。转写展开后按原文高亮亮点与改进证据（`lib/evidence.ts`，跨子题换行按空白归一映射回原片段，普通文本分段，不使用 `v-html`）；引用按 `#短ID + 标题 + 来源/版本` 展示并回填到每条改进；发音/音素按 `unassessed_dimensions` 动态显示“未评估”说明；TOEFL 维度按 0–5 比例展示。
- 报告页真实录音删除：确认弹窗（BaseModal 焦点陷阱/Esc/焦点返回）→ 读取 session 中多子题录音 → 逐段 `DELETE /recordings/{id}` → 更新 UI（删除中/部分失败重试/成功提示/已删除状态）；已删除录音视为目标达成；本地演示禁用入口并说明原因。真实报告读取失败显示错误 + 重试 + 演示报告入口，不再把失败伪装成演示报告成功。
- 报告评分反馈：新增可选文本（≤2000 字）、提交中状态与错误提示；本地演示评分明确提示“只记录在页面、未发送服务器”，不再伪装已提交成功。复练按钮增加加载中状态并防止重复创建；演示报告不跳入不可用的练习会话，改为明确说明。
- 历史页（`HistoryView.vue`）：真实记录按 `next_cursor` 加载更多（追加去重、失败保留已加载并重试）；空态区分“没有真实记录”与“筛选无结果”；真实读取失败显示错误与重试；真实行接入删除录音（读取→确认→删除中→失败重试→成功/空状态），演示行禁用并在脚注说明；演示历史统一指向 `demo-report`，避免点击不存在报告 ID 触发错误。
- 新增纯函数与测试：`lib/evidence.ts`、`lib/recordings.ts`、`tests/evidence.test.ts`、`tests/recordings.test.ts`、`tests/reports.test.ts`；`api/practice.ts::fetchReports(cursor?)` 支持分页游标。
- 验证：前端 Vitest 49 项通过（基线 31，新增 18），`npm run build` 通过；后端契约未改，待真实 UI/付费实测验证删除与多子题报告。下一步：分析页状态修复与练习页实时状态打磨。

## 最终版收口 5：练习页实时状态机、计时与上传重试（2026-12-19）

- 实时连接：新增 `waitForAttach` 只在收到 MOSS `session_attached` 后判定连接成功，避免“建 socket 后立即关闭”绕过三次重连上限；`connectRealtime` 增加代际校验，`stopRealtime`/卸载使迟到连接自动取消并关闭 socket、PcmPlayer 与采集；`startCapture` 失败时停止轨道与关闭 AudioContext，PcmPlayer 尝试恢复 suspended context。
- 状态展示：新增 `realtimeState`（off/connecting/connected/reconnecting/degraded/closed）统一驱动字幕标题、空态、说明与虚拟考官状态；连接失败/重连/降级不再显示“正在倾听”或“来自 MOSS 实际事件”；`response.audio.done` 后回到“正在倾听”；实时字幕明确“仅识别，不代表评分”；strict 独白明确无追问。
- 字幕与子题：输入与考官字幕分槽 replacement，避免 `output.transcript.updated` 重复拼接；切换子题/重录/重连/新会话清空字幕与状态；`v-for` 使用序号 key；多子题新增“第 i / N 题”与分段进度条。
- 计时与流程：倒计时改为绝对截止时间 + 250ms 同步 + `visibilitychange` 校正，避免后台节流延长考试时间；准备/作答/剩余 10 秒/错误均有 `aria-live` 播报；题目音频失败显示内联错误并允许重试，不再提前锁定 `promptPlayed`；`finishing`/`startingRecording` 防重复点击；卸载后异步 `loadSession`/`beginRecording` 不再启动计时或请求麦克风。
- 上传：`uploadAndSubmit` 增加真实阶段回调（授权→私有存储→提交任务），上传页分步展示；`onStage('submitting')` 记录已上传响应，重试时调用 `submitResponse` 只重提交（幂等），避免 `upsert:false` 重复上传；错误页按 session/mic/upload/exit 显示对应重试或返回操作。退出确认改用 `BaseModal`（焦点陷阱/Esc/焦点返回）。
- 修复：`PcmPlayer.stop` 的 `played_audio_ms` 计入此前已完成分片，打断回执更准确；`AvatarScene` aria-label 与可见状态一致。
- 验证：前端 Vitest 54 项通过（新增 `waitForAttach` 3 项、打断回执 1 项、`submitResponse` 1 项），`npm run build` 通过。E2E 待统一回归（真实 MOSS 插话/重连/降级将在付费实测中验证）。下一步：分析页状态、设备检测、题目页与登录页打磨。

## 最终版收口 6：分析页读取/任务失败分离与终态说明（2026-12-19）

- 轮询失败不再合并成“任务失败”或调用 `retry-analysis`：网络/读取错误保留已有会话状态，显示“状态读取暂时失败，正在自动重试”并提供“立即重试”；未获取到会话时按 5–10 秒退避自动重试，`UNAUTHENTICATED` 不盲目重试。
- 仅 `status === 'failed'` 显示“重新分析”并调用 `POST /retry-analysis`，成功后恢复轮询；`unscorable` 显示具体失败原因（音量过低/有效语音过短/空转写等）与“不算 0 分”说明；`cancelled`、`interrupted` 独立说明；`completed` 无报告时提示重试读取。
- 步骤收敛为可验证的三步（录音提交→worker 分析→报告保存），不显示虚假百分比；补 `aria-live`、`aria-current`、`role="status"` 与卸载停轮询/取消跳转守卫；保留多子题 unscorable 文案供现有 Playwright 断言。
- 验证：前端 Vitest 54 项与 `npm run build` 通过。下一步：设备检测、题库/题目弹窗与登录隐私入口打磨。

## 最终版收口 7：设备检测页真实音量与错误恢复（2026-12-19）

- 检测流程加 `try/finally` 与 `MediaRecorder` 特性检测，任何异常都会复位 `running` 并停止媒体轨道/关闭 AudioContext；麦克风权限拒绝、无设备、设备占用分别给出可行动提示，同时保留现有 Playwright 断言的提示前缀。
- 实时采样展示峰值 dBFS（0.01 ≈ -40 dBFS 阈值）与静音/过低提示；提供“重新检测”按钮；试录按钮增加防重复启动，停止立即生效，无数据/回放/语音合成失败均复位状态与活动计时，卸载时取消语音与释放 Blob URL。
- 扬声器与网络文案改为能力探测口径（提供语音合成/浏览器在线，不代表实际可听或后端就绪）；补 `aria-live`、`role="timer"`、`aria-expanded`、44px 触摸目标；样式迁移设计令牌并提升最小字号。
- 验证：`npm run build` 与 Vitest 54 项通过。下一步：题库深链/快捷键/弹窗与收藏定位打磨。

## 最终版收口 8：题库深链、弹窗可访问性与收藏定位（2026-12-19）

- 题目详情弹窗改用 `BaseModal`（焦点陷阱/Esc/遮罩/焦点返回/滚动锁定），移除自写弹窗与嵌套 `@keydown.esc`；模式单选补 `:has(input:focus-visible)`，下拉与搜索补容器聚焦环；实现 `Ctrl/⌘+K` 聚焦搜索并移除误导性假快捷键。
- 修复从个人中心收藏或深链 `/questions?question=<id>` 进入时，因异步题库加载完成不重跑 watcher 导致详情不打开的问题；关闭/切换考试同步清理 query 并重置题型/话题/难度；失败回退明确标注“本地演示题库”、去掉“50+ 高质量任务”虚报并提供“重试读取真实题库”。
- 卡片收藏与选择按钮扩大到 44px 并迁移设计令牌/最小字号；空态/加载改用 `StateNotice`；收藏存储损坏提示展示。
- `FeedbackItem` 接收真实 `exam`（修复 TOEFL 改写收藏记成 IELTS），改写与亮点收藏 route 携带 `?focus=expression-N` / `?focus=strength`；`ReportView` 自动展开对应改进、展开转写并滚动定位；补 `aria-controls`。
- 验证：Vitest 54 项与 `npm run build` 通过；保留 `.question-card`、`button[aria-label^="选择题目"]`、`检查设备并开始` 等 E2E 契约。下一步：登录隐私入口、个人中心设置持久化与热力图真实边界。

## 最终版收口 9：登录状态、密码重置与公开隐私说明（2026-12-19）

- 认证状态：新增 `checkSupabaseHealth()`（`/auth/v1/health`，4 秒超时、不打印密钥），`initialize` 在无会话时探测服务可用性：健康→`ready`（“Supabase 可用 · 请登录真实账号”），失败/超时→`unavailable` 并回退本机演示登录；真实会话才标记 `connected`；修复无会话也显示“Supabase 已连接”的问题；`logout` 在配置 Supabase 时始终调用 `signOut`。
- 登录页：真实配置模式不再预填演示邮箱/密码，移除未绑定的“记住我”；忘记密码在真实可用时调用 `resetPasswordForEmail` 并给出不泄露账号是否存在的提示，本地演示明确说明不发送邮件；错误映射网络失败/格式/限流/未验证等；按钮加载态与 `aria-pressed`/状态点；密码可见按钮 44px。
- 隐私入口：新增未登录可读的“隐私政策与数据处理说明（草案）”`BaseModal`（数据处理、第三方、保留与删除、本地演示边界），同意条款与页脚均打开该弹窗，不再跳转需登录的 `/profile`。
- 验证：Vitest 59 项通过（新增 `authStatus.test.ts` 5 项：ready/离线回退/session 连接/demo 后登出清理/重置邮件参数），`npm run build` 通过。下一步：个人中心设置持久化、热力图真实账号边界、AppShell 额度与通知气泡。

## 最终版收口 10：个人中心、热力图、外壳与官网打磨（2026-12-19）

- 新增 `stores/profile.ts`（`aispeak-profile-v1`，按邮箱分区、白名单校验、损坏回退、写入失败回滚）；个人中心设置改为持久化并显示“已保存到本机”，失败不伪装成功；昵称编辑继续同步 auth store。
- 个人中心真实数据闭环：真实账号导出通过 `fetchReports` 全量游标 + `getReport` 逐份组装文本（`lib/exportText.ts`），无报告/失败明确提示；删除账号接入 `api/me.ts::deleteAccount`，真实账号必须输入 `DELETE_MY_ACCOUNT`，删除中禁用/失败可重试，成功后退出并携带 `notice=deleted` 回登录页；演示账号仍明确标注不提交服务器；真实账号的删录音入口引导至报告/复盘，演示录音删除明确标注本地演示。导出/删除/昵称/录音弹窗全部迁移 `BaseModal`。
- 热力图：真实账号不再用 `demoMinutes` 填充历史（演示填充仅本地演示模式，年度统计不再混入虚构数据）；标题说明“按当前邮箱保存在本机，不云同步”；增加前一天/后一天 44px 按钮并让方向键/按钮选中后滚动定位；色阶改用 `--heat-*` 令牌。
- AppShell：额度区分真实（分析剩余/总数 + 实时分钟，失败可重试）与本地演示（不扣减，不显示假 2/3）；面包屑按路由显示当前栏目；演示通知明确标注“演示通知 · 非真实数据”并支持 Esc/外部点击关闭与焦点返回；头像菜单/移动端导航 44px；侧栏目标读取本机设置。
- AvatarDialog 标签页补 `role="tab"`/`aria-controls`/方向键切换与 44px；FavoriteCollection 令牌化与 44px。
- 官网：清除遗留冷灰色并全部迁移暖色令牌；提升小字号与对比度（accent 标题改深暖色、次级文字改可读色）、导航/菜单/FAQ/CTA 触摸目标；FAQ 隐私口径区分本地演示与真实服务；FAQ 按钮补 `aria-controls`。
- 历史页：筛选无匹配但仍有下一页时仍显示“加载更多”并提示；移动端不再隐藏“基于已加载的真实报告”说明（统计改为明确已加载口径）。
- 验证：Vitest 67 项通过（新增 `profile.test.ts` 5、`exportText.test.ts` 2、`me.test.ts` 1），`npm run build` 通过；Edge 官网五宽度 Playwright 回归 5 项通过且无横向溢出。真实导出/删除账号/热力图真实展示待真实 UI 验收。下一步：全局错误兜底与 E2E 回归，然后进入真实付费验收。

## 最终版收口 11：全局错误兜底与 API 超时（2026-12-19）

- `api/client.ts`：增加 30 秒 `AbortController` 超时并合并外部 signal；网络失败映射为“无法连接服务，请检查网络或稍后重试”、超时映射为“请求超时”；非 2xx 保留 `detail` 与 problem 字段（`status`/`code`/`retryable`），非 JSON 错误体给出可读 HTTP 状态；未登录仍快速抛 `UNAUTHENTICATED`。
- `App.vue`：`onErrorCaptured` 与 `router.onError` 展示可重试兜底页（不白屏），监听 `online/offline` 显示/隐藏顶部离线提示；不打印异常中的敏感内容。
- 新增 `tests/client.test.ts` 6 项：JSON/204、网络失败、problem 字段保留、非 JSON 503、未登录不发请求、30 秒超时中止。
- 验证：Vitest 73 项通过，`npm run build` 通过。下一步：补齐 E2E（离线/移动端/焦点/历史分页/错误重试），再执行真实 UI 与受控付费调用。

## 最终版收口 12：修复零准备自动开录、上传瞬时重试与新增 E2E（2026-12-19）

- E2E 回归发现并修复：真实题库 Interview/L&R 题目 `prep_seconds=0`，新的绝对截止时间计时在 250ms 内自动开录导致开始按钮消失；改为准备时长为 0 时不计时、等待用户显式点击开始（符合麦克风需用户手势的浏览器策略，并恢复既有 E2E 契约）。
- 设备检测页失败提示与检查行文案重复导致 Playwright strict 模式失败：细分提示改为不重复的描述性文案，保留原始检查行可读信息。
- 上传稳定性：`finishPractice` 对“无法连接服务/请求超时”类瞬时错误自动等待 800ms 重试一次；已上传成功的提交失败仍只重提交（复用 `uploadedResponseId`），二次失败才进入错误页可手动重试。登录/注册/密码重置增加 20 秒超时，避免网络挂起时按钮永久停在“正在验证…”。
- Playwright：`expect.timeout` 10s→15s（真实 Supabase 登录约 2s 且偶发抖动）；新增 `e2e/final-ui.spec.ts` 5 项：① 题库详情节点的焦点陷阱/焦点返回/`Ctrl+K`/深链自动打开；② 历史游标“加载更多”与读取失败重试；③ 真实报告读取失败显示重试且不回退演示、重试后维度空态/发音未评估/证据高亮/引用展示；④ 分析读取失败只重试读取、仅 failed 调用 `retry-analysis`；⑤ 375/390 五路由 + 弹窗无整页横向溢出。全部使用本地演示或路由 mock，不产生付费调用。
- 验证：`final-ui.spec.ts` 5 项通过；此前 3 项失败中麦克风拒绝、guided 重录、Interview 多子题复测通过；L&R 首次运行遇一次瞬时 API 连接错误，加自动重试后单独复测通过（完整 22 项回归将在真实付费验收前统一运行）。Vitest 73 项与构建通过。

## 最终版收口 13：后端分析重试与实时关闭状态修复（2026-12-19）

- 修复 `POST /sessions/{id}/retry-analysis` 卡在 processing：事务内恢复 `responses.status='transcribed'` 为 `submitted`，将 `analysis_jobs.max_attempts` 提升为 `max(原值, attempt_count+1)` 以生成新的 arq attempt 执行 ID；job 不存在返回 409 而非 500。
- 修复 `session.closed` 状态回退：数据库只允许 `ready/preparing/recording` 回到 `ready`，不会覆盖 `submitted/processing/completed/failed/unscorable/cancelled/interrupted`。
- 新增 `test_retry_analysis_requeues_transcribed_responses_and_extends_attempt_budget` 与 `test_session_closed_records_usage_without_regressing_submitted_status`。
- 验证：后端 `uv run pytest` **53 passed**。本地 uvicorn/arq 需重启加载新代码后再做真实 MOSS/分析验收。下一步：重启服务、执行真实 UI 验收（受控付费额度内），然后 README/截图/发布说明。

## 最终版收口 14：实时事件持久化与播放完成兜底（2026-12-19）

- 真实 MOSS 会话（第 2 次 27,548 ms、第 3 次约 35 s）浏览器收到 `session.closed` usage，但数据库 `usage_events` 无对应行；根因是每个事件新建数据库连接、中间态 `*.transcript.updated` / 瞬态音频事件挤满队列，5 秒 `drain` 超时后后台任务被取消，`session.closed` 未入库。同步观察到第 3 次真实会话 21 次 `playback.chunk.completed` 但 `playback.completed` 为 0，疑似上游 done 的 `turn_id` 与音频 context 键不一致。
- 后端 `RealtimeEventStore`：跳过中间态转写更新与瞬态事件，仅持久化 `session_attached` / `*.done` / `*.revised` / `session.closed`；整个会话复用一个数据库连接，异常时关闭重建，`finally` 释放；`drain()` 超时 5s→10s。新增 `test_event_store_skips_intermediate_events_and_reuses_connection` 并断言 store 连接已关闭。
- 前端 `PcmPlayer.markDone`：done 键不在当前播放/已完成队列且仍有活动队列时，将全部活动键加入 `done` 统一收尾（不重复 `playback.completed`）；新增错位 turn 键用例。
- 验证：后端 `uv run pytest -q` **54 passed**；前端 `npm run test` **74 passed**；`npm run build` 通过（单文件 1,290.53 kB / gzip 352.49 kB）。MOSS 真实会话额度 3/3 已用完，修复后的真实重连/usage 复核未再执行，留待后续额度。

## 最终版收口 15：受控真实调用与真实 UI 验收（2026-12-19）

- 真实环境：本机 Edge 无头（WAV 采集设备播放自建 TTS 16 kHz WAV）、真实 FastAPI/arq worker/Redis 7.0.15（WSL 便携）/Supabase 云端；一次性测试账号（`final-…@aispeak.cn`，验收后经真实 UI 删除；未打印/提交邮箱密码）。早期两次实时尝试因系统 Redis 5 无 `GETDEL` 在后端 ticket 消费阶段失败，改用 WSL 便携 Redis 7 并重启 API/worker 后恢复。
- 真实调用清单（授权额度：DeepSeek ≤4 分析、Embedding ≤10、MOSS ≤3 会话且每个 ≤60 s、总音频 ≤180 s）：
  - DeepSeek `deepseek-flash`：2 次分析 / 0 次修复。首份会话 `3b9310a4…` → 报告 `2a164c6f…`，`input_tokens=1586`、`output_tokens=647`，total 2,233 tokens，worker 单 attempt 36.95 s，前端约 49.9 s；复练会话 `ec521258…`（`retry_of` 保留）→ 报告 `48306bad…`，`input_tokens=1586`、`output_tokens=530`，total 2,116 tokens，worker 21.96 s，前端约 27.2 s。两份报告均 `scope=task_set`、`dimensions=[]`、`raw_score_estimate=null`、仅 `phoneme_accuracy` 未评估、1 亮点 + 2 改进、6 条合法引用、`model_id=deepseek-flash`、`rubric=toefl_speaking_2026_v1`、`prompt=practice_v1`。
  - Embedding `BAAI/bge-m3`：2 次调用（每次分析 job 的 `RagService.retrieve` → `embed_query` 1 次）；`usage_events` 无 embedding 行，token 用量未落库无法统计；两次各召回 6 条合法引用。
  - MOSS `moss-live-1.1`：3 个上游会话（3/3）。会话 1 `831648a1…`：usage `audio_duration_ms=27792` 已写入 `usage_events`，7 轮输入转写，无考官音频；会话 2 `8cd39768…`：6 帧考官 PCM（9,600 字节/100 ms）、6 audio context、输出 `Mm.`，浏览器收到 `session.closed` usage 27,548 ms，当时未落库；会话 3 `3f5bbf3c…`：6.3 s 强制断开后 11.7 s 重连，2 次 `session_attached` 且 `sameProviderSession=true`，24 帧 PCM、2 次 response、21 次 `playback.chunk.completed`、`playback.completed`/`playback.stopped` 均为 0，`session.closed` 于 35.1 s 到达（脚本记录 37 s，精确 usage 未捕获/未落库）。累计已计音频约 90.4 s ≤180 s，单会话 ≤60 s。未跑额度外调用。
- 真实 UI 验收：真实登录（无预填凭据、Supabase 状态正常）→ 题库 10 套 → 设备检测峰值 -3 dBFS、四项正常、全部通过 → 4 子题 Interview guided 上传/分析/报告 → 针对复练 → 历史 2 行（含“针对复练”）→ 报告删除首次 4 段录音、历史删除复练 4 段录音（DB `upload_status=deleted` 8 条、`deleted_at` 非空、Storage `recordings` 归属对象 0）→ 真实导出（`AISpeak爱说-练习文本导出.txt`，6,835 字节，2 份报告，含题目/原始转写/免责声明，不含邮箱）→ 热力图真实本机记录 2 分钟/2 次，新上下文如实无记录 → 真实账号删除 UI（`DELETE_MY_ACCOUNT` 错误禁用/正确启用；`DELETE /api/v1/me` 202 `{status:'deleted', audit_id:6}`；跳转登录页并显示删除提示；审计 `account_deletion_requested`、`detail={"status":"deleted"}`、`admin_id=NULL`；`auth.users`/profiles/sessions/responses/recordings/reports/usage_events 对该 uid 均 0 行；Storage 0；其他 5 个账号未动）。全部页面 `pageerror=0`。
- 失败/局限记录：① 账号删除脚本旧 token 二次请求误拼为 `GET /me`（缺 `/api/v1`）返回 404，未直接复测 401；`get_current_user` 删除审计检查与 pytest 合约测试覆盖，V2.35 真实脚本曾验证旧 token 401。② 真实报告亮点与两个改进证据为同一句：`strengthMarks=4`、`improvementMarks=0`（同区间亮点优先），卡片内原话/改写正常。③ 报告/历史重新打开后首屏不预读录音状态，点击删除时才读取并提示已删除。④ MOSS 打断/`playback.stopped`/`playback.completed` 真实回执未复现；`c558b63` 修复后的 usage/重连未再真实复测（额度用尽）。⑤ 设备检测使用 Edge WAV 采集设备，非真实物理麦克风。

## 最终版收口 16：真实截图、README、发布说明与文档同步（2026-12-19）

- 截图：`docs/screenshots/` 共 13 张真实界面截图（`landing-desktop.png`、`landing-mobile.png`、`login-real.png`、`questions-real.png`、`question-detail-real.png`、`device-check-real.png`、`practice-review.png`、`practice-realtime.png`、`report-real.png`、`history-real.png`、`profile-real.png`、`profile-data-real.png`、`account-delete-confirm.png`，其中 `practice-realtime.png` 与 `practice-review.png` 来自真实 MOSS/练习会话，其余为真实服务或真实公开官网页面；旧加载态/整页 sticky 侧栏错位截图已覆盖；展开完整转写的报告截图按“截图不含完整转写”约束不收入仓库，证据高亮通过真实 DOM 验收记录）。截图无 token/邮箱明文/完整转写；个人中心仅出现一次性测试账号掩码邮箱。
- 文档：新增根 `README.md`（定位、6 张主截图、功能、mermaid 架构、技术栈、真实/演示对照表、快速开始与变量名、实际测试数字、目录结构、安全隐私、已知限制、License 待定）与 `docs/final-release-notes.md`（Before→After、文件清单、测试、真实调用清单、截图清单、已知限制、验收清单、push 前检查与仓库建议、License）；同步 `PRD.md`（§15.4 实测记录、§16 状态、v2.52/v2.53）、`docs/full-project-report.md`（§0–§12）、`docs/handoff.md`。
- 最终验证：后端 `uv run pytest -q` **54 passed**；前端 `npm run test` **74 passed**（14 文件）；`npm run build` 通过（1,290.53 kB / gzip 352.49 kB）；`npm run test:e2e:local` **22 passed**（22 tests，约 5.4 分钟）；`python scripts/security_scan.py` 通过；`git status` 仅文档/截图变更并已提交。未 push、无 remote、未部署、未创建 LICENSE；`frontend/node_modules_old/` 未删除/未提交。

## v2.54：注册登录真实体验、邮箱验证码与前端缺陷修复（2026-12-21）

- 来源：用户反馈登录页仍显示本地演示栏、密码眼睛图标语义相反、已有账号注册时未在密码栏下方内联提示、“已经有账号？返回登录”过早出现、注册后仅一行不明显的提示、QQ 邮箱收不到 Supabase 默认验证邮件、验证后还要重新登录。用户补充了 06 邮箱 SMTP 配置文档，并明确可自行决定验证码或点击验证方式。
- 前端登录/注册（`frontend/src/views/LoginView.vue`、`store/auth.ts`、`lib/auth.ts`、`api/{auth,client}.ts`）：
  - 删除登录页“本地演示”状态卡片、“使用本地演示账号”按钮、演示邮箱/密码预填与演示登录提交；真实配置下未连接时只提示错误。离线单文件与演示 E2E 改为预置 `aispeak-auth-v1` 并通过离线回退恢复，本机隔离演示态逻辑保留在 store 中但不作为登录入口。
  - 密码可见图标按用户要求改为“状态语义”：隐藏时带斜杠眼睛（`EyeOff`），显示时睁眼（`Eye`）；`aria-label`/`title` 仍描述点击动作。
  - 注册提交后改为 `BaseModal` 弹窗“请检查邮箱并完成验证”：展示邮箱、6 位验证码输入、10 分钟有效说明、60 秒重发冷却、错误/成功状态、返回修改邮箱与关闭后重新打开入口；输入自动过滤非数字并截断 6 位。验证/重发互斥锁定，验证进行中禁止关闭弹窗、返回与重复提交，结果使用开始时快照，避免关闭/改邮箱后发出空凭据。
  - 已有账号注册（后端 409 `ACCOUNT_EXISTS`）时在密码栏下方显示红色小字“账号已经存在，请直接登录。”，仅此时在表单下方出现“已经有账号？返回登录”；点击返回登录保留邮箱并聚焦密码。编辑邮箱或密码会同步清除错误与登录入口，保持“仅此时显示”。邮箱/密码改为独立 `label for`，错误用 `aria-describedby`/`aria-invalid` 关联，不再污染输入框可访问名称。
  - 未验证邮箱登录（Supabase `Email not confirmed`）在密码栏下方提示，并提供“验证邮箱并登录”：打开验证弹窗、自动向后端请求新验证码；验证成功后前端用注册/登录时快照的邮箱密码调用 `signInWithPassword`，自动进入 redirect 目标或 `/questions`。重复打开同一未验证邮箱在冷却期内不重置冷却或重复发码；429 时按后端“请 N 秒后再试”设置冷却。
  - 注册/登录请求期间禁用邮箱、密码、同意框、视图切换与提交，并在发起前快照邮箱/密码；慢注册超时后再次提交同邮箱命中 `ACCOUNT_EXISTS` 时提示“上次注册可能已创建账号并发送验证码”，不误报为全新冲突。注册/重发/验证等待上限提高到 35 秒以覆盖客户端 30 秒超时与后端 15 秒 SMTP 超时。
  - 修复离线回退竞态：Supabase 在本地降级后发出 `INITIAL_SESSION(null)` 会把已预置的离线演示用户清空；store 在 `mode==='demo'` 且事件为 `INITIAL_SESSION` 且无 session 时忽略；`getSession` 失败时也注册监听器，收到真实 session 后可升级为真实登录态。
  - 修复 `requestPasswordReset` 丢弃 Supabase 返回 `{error}` 导致限流/断网仍显示重置邮件已发送的问题；移除本地演示密码重置分支。新增 `publicApi`（不带 Authorization）供认证接口使用；错误映射区分账号存在、未验证、限流（按 login/forgot 与验证上下文区分）、验证码错误/过期/上限、SMTP 未配置/发送失败、弱密码/字节超限、无效邮箱、`VALIDATION_ERROR` 与网络错误；邮箱/密码加 `maxlength=254/72`。隐私政策同步说明验证码与 SMTP 数据边界。
- 后端与数据库：
  - 新增 `backend/app/services/email_verification.py`、`backend/app/api/v1/auth.py`、`backend/app/core/problems.py`：`POST /api/v1/auth/register`、`/resend-verification`、`/verify-email`；使用 `SMTP_*`（stdlib `smtplib`，465 SSL 或 587 STARTTLS）真实发信，未配置 SMTP 返回 503 `EMAIL_NOT_CONFIGURED`，不创建半成品用户。
  - 用户仍由 Supabase Auth 管理：注册调用 Admin `create_user(email_confirm=false)`，发送/落库失败回滚删除新用户；验证码为 6 位随机数字，仅保存绑定 `purpose/user_id` 的 HMAC-SHA256 哈希（pepper 由 Supabase secret 派生），10 分钟有效、最多 5 次尝试（单条原子条件 UPDATE，防并发绕过）、60 秒重发冷却与每小时 5 次上限；重发以事务 + `pg_advisory_xact_lock` 串行化；验证可匹配仍在有效期内的旧码/多活动码，成功调用 Admin `update_user_by_id(email_confirm=true)` 并消费全部活动码；已确认账号重复验证幂等返回。错误响应与日志不输出邮箱、密码、验证码或 SMTP 密码。
  - SMTP 安全：使用 `ssl.create_default_context()` 校验证书与主机名（修正 Python 3.11 `SMTP_SSL`/`starttls` 默认不验证的问题）；生产环境拒绝同时关闭 SSL 与 STARTTLS 的配置。
  - 认证接口限流：按客户端 IP 哈希写入 Redis（注册 10 次/10 分钟、重发 15 次/10 分钟、验证 40 次/10 分钟）；默认不信任 `X-Forwarded-For`，生产可信代理下用 `TRUST_PROXY_HEADERS=true` 启用；生产 Redis 不可用返回 503 `RATE_LIMIT_UNAVAILABLE`，开发环境降级放行并记录告警。密码按 UTF-8 字节数校验 ≤72，避免中文长密码到 Supabase 才报误导性弱密码错误。
  - 新增 migration `supabase/migrations/0008_email_verification_codes.sql` 并应用到真实 Supabase：`public.email_verification_codes` 启用 RLS、无策略、撤销 anon/authenticated 权限；`verify_rls.py` 复查 16 表拒绝直读/写入、public SECURITY DEFINER=0。
  - `main.py` 问题响应支持异常携带的稳定 `code`（如 `ACCOUNT_EXISTS`、`VERIFICATION_INVALID`）；前端 422 校验仍返回 `VALIDATION_ERROR`。`backend/.env.example` 与本地 `backend/.env` 增加空白 `SMTP_*` 占位（未写入任何真实凭据）；`docs/api-contract.md`、`docs/deploy.md`、`docs/security-checklist.md`、`README.md` 同步接口、迁移、限流、TLS 与变量。
- 冲突/取舍记录：
  - PRD AUTH-1 原写“Supabase 邮箱验证”；实测 Supabase 内置 SMTP 项目级约 2 封/小时、默认发件域 `mail.app.supabase.io` 被 QQ 拦截，且默认确认重定向指向 `localhost:3000`。按用户授权“验证码或点击验证由你决定”，改为“Supabase Auth 管理账号 + 后端真实 SMTP 6 位验证码 + Admin 确认 + 自动登录”，PRD §4.1、§5.1、§13.5 与 v2.54 已更新。这样 163/QQ 授权码只需填在项目 `backend/.env`，无需改 Supabase 控制台 SMTP/模板；代价是 `/login` 的“忘记密码”仍走 Supabase 默认邮件，已列为后续项。
  - 登录页不再提供本地演示入口，但保留 store 内离线回退与离线单文件演示态（不显示为登录入口），并继续以“本地演示”标签区分；不改其他真实/演示分区。
  - Node.js v26.15.0 + Vitest 5.1.2 默认 threads/forks 在当前环境出现 `Cannot read properties of undefined (reading 'config')`（最小空用例也复现），在 `vite.config.ts` 设 `test.pool='vmThreads'` 后 87 项全部通过；不升级/降级依赖。
- 验证：
  - 后端 `uv run pytest -q` **93 passed**（新增 `backend/tests/test_email_verification.py` 39 项，覆盖原子尝试上限、重发事务/多码、SMTP SSL 与 STARTTLS 证书校验、IP 限流/代理头/超时降级、字节超限、回滚与错误映射、路由 problem code）；前端 `npm run test` **87 passed**（15 文件，新增 13 项）；`npm run build` 通过（单文件 1,302.08 kB / gzip 355.87 kB）。
  - Playwright `auth-ux.spec.ts` **7 passed**：无本地演示入口/密码图标/已有账号内联报错与返回登录/编辑清除/可访问名称；新注册弹窗、错误码、自动登录、真实会话刷新保持；未验证登录自动重发、验证、redirect 回跳；SMTP 未配置/发送失败不弹假验证框；延迟确认/错误密码分支；冷却为 0 时重发；慢注册锁定输入、快照密码、验证中禁关闭。
  - 离线与演示回归 `batch2.spec.ts` + `device-guard.spec.ts` **13 passed**；此前真实登录相关的 `final-ui`/`history`/`multi-item` 等未重跑（临时凭据账号可能已清理），本次改动不触及这些页面链路。
  - 真实端到端第一阶段（本机捕获）：真实 Supabase + 本机 FastAPI（`SMTP_*` 指向本机 2525 捕获服务，`REDIS_URL` 指向不可用端口验证开发降级）+ Playwright 两条链路通过——① 新注册→捕获邮件→验证码→自动登录；② 既有未确认账号→内联“账号已经存在”→登录未验证提示→重发→验证→自动登录；测试账号删除，数据库恢复 5 用户/0 验证码。
  - 真实外部投递验收（第二阶段）：用户在本机 `backend/.env` 填入 163 SMTP 授权码后重启后端（真实 `smtp.163.com:465` SSL；本地 Redis 未启动，开发限流 1.5 秒超时降级），用临时 mail.tm 外部邮箱完成真实 UI 全链路：注册→163 SMTP 真实发信→外部收件箱收到主题“【AISpeak 爱说】邮箱验证码”、发件域 `163.com`、6 位验证码→输入→Supabase 确认→自动登录→题库真实加载。测试账号与验证码行已删除（`user_left=0`、`codes_left=0`，数据库恢复 5 用户/0 验证码）；未向真实用户邮箱投递，授权码只在本机 `.env`。
  - 独立审查工作流（后端/前端/测试 3 个视角）发现的并发尝试上限、SMTP 证书验证、无 IP 限流、重发/关闭竞态、密码快照、`requestPasswordReset` 吞错、可访问名称与测试缺口均已修复并补测。
  - 后续小修复（提交 `b3efdcb`、`f206d89`）：认证限流探测加 1.5 秒 `asyncio.wait_for` 超时（本地 Redis 未启动不再长时间阻塞；开发快速降级、生产 503），并补超时测试；单测显式清空 SMTP 字段，避免本机 `.env` 真实配置影响“未配置 SMTP”用例。
  - `python scripts/verify_rls.py` 16 表通过；`python scripts/security_scan.py` 通过。
- 遗留/下一步：
  - 本机 163 SMTP 已真实投递到临时外部邮箱并完成全链路；用户截图中的 QQ 邮箱/其他真实收件箱仍需用户本人用 UI 实测（163→QQ 可能被过滤，建议同时检查垃圾邮件；正式上线建议自有域名 SPF/DKIM）。
  - 用户已有的未确认账号（截图中的 QQ 邮箱）未做任何手动确认或数据修改；填写 SMTP 后可按“登录→验证邮箱并登录→输入新验证码”完成验证，或注册页会先提示“账号已经存在”。
  - “忘记密码”仍调用 Supabase `resetPasswordForEmail`，外部投递同样可能被 QQ 拦截；下一步可复用现有验证码基础设施迁移为 6 位重置码。
  - 公开部署前补充：过期验证码/未验证账号定时清理；SMTP 发信期间释放数据库连接（当前请求级连接持续到发信结束，已由 IP 限流降风险）；如部署在可信反向代理后设置 `TRUST_PROXY_HEADERS=true` 并复核限流键。

## v2.56：离线单文件登录页 CORS 引导修复（2026-12-21）

- 现场：用户填完 SMTP 后从页面点注册报“网络连接失败”。后端日志 `OPTIONS /api/v1/auth/register 400`，浏览器实测 `http://localhost:5173` 注册预检 200 可提交；`file:///.../frontend/dist/index.html` 发起请求为 `TypeError: Failed to fetch`（CORS 拒绝 null origin）。判断用户打开的是离线单文件页而非本地开发地址。
- 修复：`api/client.ts` 的 `publicApi` 在 `window.location.protocol === 'file:'` 时直接给出明确错误“当前是离线单文件页面……请改用 http://localhost:5173”；`lib/auth.ts` 透传该文案；`LoginView.vue` 在 `file://` 打开时顶部常驻提示并引导使用本地开发地址；离线 E2E 断言提示与点击注册后的明确错误且不弹假验证框。
- 验证：前端 `npm run test` **87 passed**；`npm run build` 通过（1,302.99 kB / gzip 356.15 kB）；`batch2.spec.ts --grep "offline dist"` 通过；真实浏览器对 `http://localhost:5173` 的注册预检返回 200/422（非 CORS 失败），对 `file://` 返回明确引导错误。
- 说明：后端与前端开发服务器保持运行；真实注册验收请使用 `http://localhost:5173/#/login?mode=register`，不要双击 `frontend/dist/index.html`。

## v2.57：邮箱验证码找回密码与账号恢复闭环（2026-12-21）

- 现场与根因：用户截图显示注册提示“账号已经存在，请直接登录”，随后用同一邮箱登录又提示“邮箱或密码不正确”。只读查询确认该 QQ 邮箱是 Supabase 中已确认的既有账号（2026-12-19 创建并确认，密码为 bcrypt 哈希），本机 bcrypt 校验输入密码与该哈希不匹配；账号本身正常，问题在于旧版登录页没有可用的找回密码闭环，且 `requestPasswordReset` 静默忽略 Supabase 返回错误、旧“忘记密码”仍走可能被拦截的 Supabase 默认邮件。未手动修改该真实账号任何数据。
- 后端：
  - `email_verification.py`：新增 `PURPOSE_RESET="reset"`，把发码逻辑收敛为 `_issue_code`（事务 + advisory lock、冷却/小时上限、插入失败回滚、成功后消费同 purpose 旧码）；新增 `request_password_reset(email)` 与 `reset_password(email, code, new_password)`；验证码匹配支持同一 purpose 下的多活动码并保留原子尝试计数；重置成功调用 Supabase Admin `update_user_by_id(user_id, {"password": new_password, "email_confirm": True})`，并消费该用户全部重置码与注册码；密码校验 6 字符起且 ≤72 UTF-8 字节；重置邮件主题“【AISpeak 爱说】重置密码验证码”，文案说明未操作则密码不变；注册 409 `ACCOUNT_EXISTS` 增加 `email_verified` 元数据；`SmtpVerificationMailer.send_code` 支持 `kind` 切换邮件模板。
  - `api/v1/auth.py`：新增 `POST /api/v1/auth/password-reset/request`（202，含 `email_verified`、`expires_in_seconds`、`resend_cooldown_seconds`；未知邮箱 404 `ACCOUNT_NOT_FOUND`；未配置 SMTP 503 `EMAIL_NOT_CONFIGURED`）与 `POST /api/v1/auth/password-reset/confirm`（200 `{status:"reset", email}`）；新增按 IP Redis 限流 `reset_request_rate_limit` 10 次/10 分钟、`reset_confirm_rate_limit` 20 次/10 分钟。
  - `core/problems.py`、`main.py`：`api_problem(..., extra=...)` 把附加字段合并到 `error.extra`，用于 `email_verified`。
  - 新增 migration `supabase/migrations/0009_password_reset_codes.sql`（扩展 `purpose` check 约束为 `signup`/`reset`）并应用到真实 Supabase。
- 前端：
  - `api/auth.ts`、`stores/auth.ts`：新增 `requestPasswordResetCode`、`resetPasswordWithCode`；移除旧 Supabase `resetPasswordForEmail` 调用；`registerEmailAccount` 返回 `{status:'account-exists', emailVerified}`。
  - `lib/auth.ts`：新增 `emailVerifiedFromError`；`authErrorMessage` 增加 `reset` 上下文，映射 `ACCOUNT_NOT_FOUND`、重置校验错误、限流（重置请求透传后端“N 秒后”、登录/忘记密码用通用文案）、验证码错误/过期/上限、弱密码与网络错误；保留离线 `file://` 明确提示。
  - `views/LoginView.vue`：“忘记密码”改为两步内联流程：第一步输入邮箱发送重置码并显示脱敏摘要与冷却；第二步输入 6 位验证码、新密码、确认密码，校验两次一致与 6–72 UTF-8 字节，提交重置后立即用新密码自动登录并进入 redirect 目标；若自动登录偶发失败则切回登录并预填邮箱/新密码并提示。注册已有账号时根据 `email_verified` 显示指引（已验证/未知：“账号已经存在，请直接登录；忘记密码可在下方用邮箱验证码重置。”；未验证：“账号已经存在，但邮箱尚未验证；可通过邮箱验证码重置密码并完成验证。”），仅此时显示“忘记密码？用邮箱验证码重置”/“已经有账号？返回登录”；登录密码错误时提示“邮箱或密码不正确，请检查后重试，或用邮箱验证码重置密码。”并提供保留邮箱的“用邮箱验证码重置密码”按钮。保留密码图标语义、验证弹窗、防重复提交、关闭/返回锁定、冷却与可访问性修复。
- 冲突/取舍记录：
  - v2.54 记录“忘记密码仍走 Supabase 默认邮件”；按用户本次明确授权“自行彻底解决注册登录各问题、可修改 PRD”，改为后端 163/QQ 同一 SMTP 发送 6 位重置码，Supabase 仅负责最终改密与确认邮箱，PRD §4.1/§5.1/§13.5/§16 与 v2.57 已同步。
  - 为让用户不再陷入“账号存在 vs 密码错误”死胡同，`ACCOUNT_EXISTS` 返回 `email_verified`、重置请求对未知邮箱返回 `ACCOUNT_NOT_FOUND`（二者可被用于探测账号是否存在）；这是明确的产品可用性取舍，不返回密码或其他用户数据，并受 IP 限流约束，已记录在 `docs/api-contract.md`。若未来公开部署需进一步降低枚举风险，可改为统一响应并配合邮箱验证，但不改变当前可操作恢复指引。
  - 重置码不自动注销 Supabase 全部既有会话（Supabase Admin 改密后现有 refresh token 行为由 Supabase 管理）；当前网页端完成重置后自动登录即签发新 session。
- 验证：
  - 后端 `uv run pytest -q` **101 passed**（20 个测试文件；`test_email_verification.py` 47 项，新增重置邮件绑定/请求/确认/改密与确认邮箱/purpose 隔离/字节与尝试校验/路由与 `email_verified`/限流等）。
  - 前端 `npm run test` **88 passed**（15 文件）；`npm run build` 通过（1,311.39 kB / gzip 357.75 kB）。
  - Playwright：`auth-ux.spec.ts` **9 passed**（新增“已有账号→验证码重置→自动登录，旧密码 mock 拒绝”“密码错误→重置入口并保留邮箱”）；`batch2.spec.ts` 12 项与 `device-guard.spec.ts` 1 项合计 **13 passed**；此前 9 项 auth-ux 中注册弹窗、未验证重发、SMTP 错误、冷却重发、慢注册锁定、密码图标与无演示入口均通过。
  - 真实外部重置验收：本机 FastAPI 使用用户已填 163 SMTP（授权码仅存本机 `.env`）；对临时 mail.tm 外部邮箱账号先确认重置邮件延迟到达，重试请求 202 后 **14.4 秒**收到主题“【AISpeak 爱说】重置密码验证码”（发件域 `163.com`）；从邮件读取 6 位码调用 `/api/v1/auth/password-reset/confirm` 返回 200 `{"status":"reset"}`；随后 Supabase 登录旧密码返回 400 拒绝、新密码返回 200 且有 session。测试账号（重置测试账号与未确认注册测试账号）已通过 Admin 删除，数据库恢复 `auth.users=5`、`email_verification_codes=0`；临时文件清理；未向真实用户邮箱投递，未修改真实用户 QQ 账号。
  - `uv run --project backend python scripts/security_scan.py` 通过；`uv run --project backend python scripts/verify_rls.py` 16 表通过；迁移 0009 已应用。
- 遗留/下一步：
  - 用户可用 `http://localhost:5173/#/login`（不要打开 `frontend/dist/index.html`）对既有 QQ 账号走“忘记密码 → 输入邮箱 → 收 6 位重置码 → 设置新密码 → 自动登录”。163→QQ 投递可能延迟数分钟或被归入垃圾邮件，建议同时检查垃圾邮件并等待；若持续收不到，可把 `backend/.env` 的 `SMTP_*` 切换为 QQ 邮箱 SMTP 授权码（`smtp.qq.com:465`）后重启后端（需用户自行提供授权码，不写入代码/文档）。
  - 公开部署前仍建议：过期验证码/未验证账号定时清理、SMTP 发信期间释放数据库连接、按需评估账号枚举风险与自有域名 SPF/DKIM；当前本机 Redis 未启动，认证限流在开发环境按 1.5 秒超时降级放行，练习实时功能仍需 Redis 7。
  - 后端与前端开发服务器继续保持运行，便于用户直接实测账号恢复；提交后核对 `git log`/`git show --stat`，不 push。

## v2.58：练习链路 Redis/JWKS 降级与设备检测授权记忆（2026-12-21）

- 现场与根因：
  - 用户反馈“登录界面没问题，但练习阶段出现网络相关报错”，附图为对话压缩提示（未包含应用界面）；检查后端日志定位到 `POST /api/v1/sessions` 在 `sessions.py:58` 的 `enforce_rate_limit` 抛出 `redis.exceptions.ConnectionError: 127.0.0.1:6379 拒绝连接`（本机 Redis 未启动），接口直接返回 500，前端显示“服务暂时不可用（HTTP 500）/暂时无法完成真实练习”。同类未降级点还包括上传授权限流、提交与复练入队、实时 ticket。
  - 修复 Redis 后，重启后端首次带 Bearer JWT 的请求在 `core/security.py` 拉取 Supabase JWKS 时 `_ssl.c:999 handshake timed out`（`PyJWKClient` 默认 30 秒超时，`PyJWKClientConnectionError` 未捕获）→ 500，前端 30 秒超时后显示网络错误。真实冒烟暴露该冷启动隐患，一并修复。
  - 麦克风重复询问：`QuestionsView.start()`/`FavoriteCollection.openItem()` 每次选题都强制 `practice.deviceReady=false` 并跳 `/device-check`，每次检测又调用 `getUserMedia`；Edge 配置已对 `http://127.0.0.1:5173` 与 `http://localhost:5173` 记录 `media_stream_mic=allow`，但流程本身没有“记住首次通过”的概念，导致每道题都重复检测并再次触发授权请求；练习页 `beginRecording` 与 `startCapture` 还各自调用一次 `getUserMedia`。
- 后端改动：
  - `core/rate_limit.py`：新增 `enforce_rate_limit_or_degrade`，1.5 秒探测超时（`asyncio.wait_for`）；开发环境连接失败/超时/缺失只记录 `scope` 与异常类型并返回 `False`；生产环境抛 503 `RATE_LIMIT_UNAVAILABLE`；原有超额 429 原样抛出。
  - `api/v1/sessions.py`、`api/v1/uploads.py`：会话创建与上传授权改用上述降级限流，并把数据库连接移到限流之后，429/503 不再泄漏连接；移除 uploads 重复的 `ArqRedis` 导入。
  - 新增 `core/jobs.py`：`enqueue_analysis_job` 设 3 秒入队上限，异常只告警并返回 `False`；`uploads.py` 的 `submit_response` 与 `reports.py` 的 `retry_analysis` 改用它，Redis 不可用时仍返回 202 并保留 `queued` job 由 worker 每 30 秒 reconciler 补偿。
  - `api/v1/realtime.py`：`create_realtime_ticket` 对限流与 ticket 写入设 1.5 秒上限，Redis 不可用/超时返回 503 `REALTIME_UNAVAILABLE`（detail“实时反馈服务暂时不可用，录音会继续，提交后统一转写分析。”），保留 429（超额/并发）与 404/409 语义。
  - `core/security.py`：`PyJWKClient` HTTP 超时 4 秒；`_get_signing_key` 单步 `asyncio.wait_for` 5 秒、最多 2 次尝试（间隔 0.25 秒）；连接失败/超时返回 503 `AUTH_VERIFICATION_UNAVAILABLE`（可重试），无效令牌/未知 kid 仍 401；日志只记录异常类型。
  - 测试：`test_rate_limit.py` 新增开发/生产缺失与连接失败、超时、429 保留、读取环境配置等；`test_practice.py` 新增入队失败、入队超时与 job_id 格式；`test_reports.py` 新增入队失败仍返回 processing；`test_security.py` 新增 JWKS 两次失败 503、一次失败后恢复、挂起超时快速 503；新增 `test_practice_resilience.py`（真实路由函数 + fake DB/Redis/Storage）覆盖开发降级创建会话 201、生产 503 且不碰数据库、429 不碰数据库、上传授权开发降级 201、提交入队失败仍 202、实时 ticket Redis 不可用 503 与 429 保留。
- 前端改动：
  - 新增 `lib/deviceReadiness.ts`：`aispeak-device-readiness-v1` 按规范化邮箱保存 `{passedAt, peakDb, mimeType}`，仅保留当前标签页内存兜底（localStorage 写失败时不丢当次状态）；`isDeviceReady(email)` 校验存储记录、安全上下文/`getUserMedia`/`MediaRecorder`/MIME 支持、`navigator.onLine` 与 `navigator.permissions.query({name:'microphone'})`（仅 `denied` 失效；`prompt` 保留记忆以避免每道题重复检测，实际录音仍由浏览器决定是否再次请求授权）；记录损坏/非法字段忽略；提供 `saveDeviceReadiness`/`clearDeviceReadiness`/`microphonePermissionState`。
  - `views/QuestionsView.vue`、`components/FavoriteCollection.vue`：选题/收藏入口先异步 `isDeviceReady(auth.user?.email)`，有效则设 `deviceReady=true` 直接进 `/practice/new`，否则仍去 `/device-check`；题库按钮提交中禁用防重复。
  - `views/DeviceCheckView.vue`：挂载时恢复有效记忆，显示“设备已就绪，无需重复检测（上次时间/峰值 dBFS）+ 重新检测”与“已记住”徽标，底部“进入练习”可用；首次完整检测通过后保存记忆（记录真实峰值与首支持 MIME），失败时清除；更新标题/说明/帮助（浏览器未记住授权时引导“允许/记住此决定/允许每次访问”），不自动请求权限、页面不保留轨道。
  - `audio/startCapture.ts`：支持传入已有 `MediaStream`；已有活跃音轨时不再调用 `getUserMedia`，且 `stop()` 不停止调用方轨道；自带流仍负责停止；`PracticeView.connectRealtime` 传入录音流，`beginRecording` 约束补 `autoGainControl`；一次作答仅一次 `getUserMedia`。
  - `views/PracticeView.vue`：麦克风错误中文化（拒绝/无设备/被占用），失败时清除设备记忆并设 `deviceReady=false`；错误态新增“重新检测设备”按钮（取消当前未终态会话后跳 `/device-check`）；实时采集复用录音流。
  - `audio/realtime.ts`：`RealtimeReconnect` 识别 `code=REALTIME_UNAVAILABLE` 或 HTTP 503，立即停止重试并提示“实时反馈服务暂不可用，已切换录音后上传分析。”，不再空等三次重连。
  - 测试：新增 `tests/deviceReadiness.test.ts`（按账号隔离、损坏存储、写失败内存兜底、权限 granted/prompt/denied/unknown、离线/格式/安全上下文失效、能力探测）7 项；新增 `tests/capture.test.ts`（复用录音流不再请求/不停止调用方轨道、自带流停止、已结束流回退新请求）3 项；`tests/realtime.test.ts` 新增实时 503 立即降级 1 项；`e2e/device-guard.spec.ts` 新增“设备检测通过后下一题跳过设备检测直达 `/practice/new`”E2E。
- 验证：
  - 后端 `uv run pytest -q` **123 passed**（21 个测试文件；新增 22 项，含畸形 JWKS 负载返回 503）。
  - 前端 `npm run test` **99 passed**（17 个测试文件）；`npm run build` 通过（`dist/index.html` 1,316.63 kB / gzip 359.31 kB）。
  - Playwright：`auth-ux` 9、`batch2` 12、`device-guard` 2、`final-ui` 5、`history` 1，合计 **29 passed**。
  - 真实 Redis 客户端对不可用端口（6399）实测：开发 `enforce_rate_limit_or_degrade` 约 1.5 秒返回 `False` 并关闭客户端不阻塞；生产返回 503 `RATE_LIMIT_UNAVAILABLE`。
  - 环境：通过 WSL 启动项目外便携 Redis 7.0.15（`127.0.0.1:6379`，`/health/ready` 返回 database/redis ready），启动 arq worker（日志显示 `analyze_session` 与两个 cron 运行）；后端 API、前端 dev server 持续运行。
  - 真实冒烟（零付费调用）：临时 Supabase 账号 → 登录 200 → `POST /api/v1/sessions` 201（首个已发布题，guided，4 子题，JWKS 冷启动重试后成功，约 10 秒；后续请求复用缓存）→ `/responses/{id}/upload-url` 201（path/token/expires_in 均返回，不打印敏感值）→ `/sessions/{id}/cancel` 200（cancelled）→ Admin 删除临时账号；清理后无残留 session/analytics/auth 行，表计数与测试前一致（`auth.users=5`、`email_verification_codes=1`、`practice_sessions=79`），未触碰用户既有验证码行。
  - `scripts/security_scan.py` 通过；`scripts/verify_rls.py` 16 表通过。
- 遗留/下一步：
  - 用户请刷新 `http://localhost:5173`（或 `http://127.0.0.1:5173`）后重新选择题目；首次需点“开始检测”完成一次真实检测，通过后同账号后续题目会直接进入练习（Edge 已记录两地址麦克风允许；清除站点数据/换浏览器/无痕窗口需重新允许一次）。若浏览器被设置为每次询问，按检测页帮助改为“允许/记住此决定”。
  - 完整实时字幕与异步报告依赖 Redis 7 + arq worker 持续运行（当前已启动；机器重启后需重新启动）。缺少 Redis 时仅会话创建/上传授权可降级，实时立即降级，分析 job 等待 worker 恢复后补偿；生产环境限流按 503 失败关闭。
  - 真实用户完成作答会按现有产品额度调用 MOSS/Embedding/DeepSeek（每月 3 次分析、10 分钟实时额度）；本轮冒烟未触发任何付费模型调用，未上传真实音频。未 push、未部署。


## v2.59：面向真实用户的界面收敛与考官形象升级（2026-12-22）

- 来源：用户提供《改进汇总》并要求按截图意见全面优化界面（去技术/演示文案、去重复中英文、隐藏侧栏改悬浮展开、反馈归入个人中心、考官写实化且性别匹配语音、对话与官网视觉升级）。
- 前端外壳：`AppShell.vue` 隐藏常驻侧栏，改为左上角悬浮按钮（悬停展开、点击固定、Esc/点击遮罩/路由切换收起，`inert` 与焦点管理）；移除顶栏“Supabase 已连接/真实服务/本地演示”徽标、`AISpeak爱说 /` 面包屑、演示通知气泡与重复身份副标题；真实账号侧栏额度只保留“本月分析额度 + 剩余次数/分钟”，离线演示保留一个“离线演示”诚实标记。
- 文案收敛：移除各页英文 eyebrow（PERSONAL CENTER / MY COLLECTION / PRACTICE LIBRARY / YOUR PRACTICE JOURNEY / SYSTEM SETTINGS / HELP & FEEDBACK / WHY AISPEAK 等）与“本机/不云同步/不代表服务端”等工程说明；`ProfileView` 移除“本机”说明、反馈表单不再展示路径与精确时间、记录状态显示“已记录”并保留“仅保存在这台设备上，未发送到服务器”诚实说明；`ReportView` 移除报告编号、时间戳、冗余版本卡片与演示兜底文案，维度只显示中文名；`PracticeView` 上传页只保留转圈与“正在安全提交”，移除三步列表、演示提示、city/topic 副标题与头部品牌/状态噪声；`AnalysisView`/`DeviceCheckView`/`QuestionsView`/`HistoryView`/`LandingView`/`LoginView` 同步精简，登录页左侧去密集化、按钮文案改为“进入学习空间/注册并开始”，移除英文大字与多余说明；`App.vue` 离线/兜底文案缩短。
- 考官与视觉：新增 `ExaminerAvatar.vue`：写实 AI 生成肖像（`emma.webp` 女性默认、`daniel.webp` 男性，Pollinations/Flux 生成、非真实人物；项目内联，无外部 CDN）置于深层，Three.js 粒子（仅 `ambient`）与光斑在更深处，姓名/状态/示例提问以高对比玻璃层浮于表层；官网 Hero 与“虚拟考官”区块复用，练习页采用紧凑考官卡 + 页面深层低透明度肖像 + CSS 极光/网格动态背景与玻璃字幕卡；删除 `AvatarScene.vue` 卡通 3D 人物（Three.js 依赖保留用于粒子层）。
- 兼容性：`frontend/e2e/*.spec.ts` 同步新文案与侧栏操作（悬浮按钮打开后点击品牌）、考官 WebGL 回退断言改为图像可见；`frontend/index.html` noscript 去掉“3D”。
- 验证：前端 `npm run test` **100 passed**；`npm run build` 通过（单文件 1,381.75 kB / gzip 413.07 kB）；Playwright `auth-ux` 9、`batch2` 12、`device-guard` 2（23 passed）、`final-ui` 5、`history` 1 通过；`guided-rerecord`/`multi-item` 仅更新按钮文案，真实后端依赖项未在本轮重跑。未调用任何付费模型。


## v2.60：实时连接频繁中断根因修复与考官音色固定（2026-12-22）

- 根因（代码问题，非用户网络）：`POST /sessions/{id}/realtime-ticket` 的 `realtime_active:{user_id}` 使用 `SET NX` 并发锁；断开重连时旧 WebSocket 处理函数需等事件队列 `drain`（最多 10 秒）后才释放锁，前端 0.5/1.0/1.5 秒的 3 次重连全部拿不到 ticket（429），随即显示“已重连 3 次并切换录音上传分析”。此外 MOSS 上游握手 `ping_timeout=20` 在抖动网络下易误判；前端把任何 429（如月额度耗尽）也当作可重试断线。
- 后端：`core/realtime_tickets.py` active 锁改为 `session_id:lease`；同会话重签 ticket 不再 429，`consume_ticket` 消费时替换 lease；`release_active/refresh_active` 按 lease 比较，旧连接不会删除新连接锁；未消费的重连 ticket 不替换在线 lease。`api/v1/realtime.py` 关闭流程先按 lease 释放锁再 drain，异常关闭仅记录类型。`integrations/moss_live.py`：上游 `ping_interval=20`、`ping_timeout=30`、`close_timeout=5`；新增 `MOSS_VOICE_NAME`（默认 `6c3152b1-1d4f-4e49-ade3-09f447712fec` 女声“暖暖”，与前端女性 Emma 形象一致），`session.updated` 后发送 `change_voice`，等待 `voice_changed` 最多 3 秒，拒绝或超时仅告警不中断会话。
- 前端：`audio/realtime.ts` 重连提示改为“语音连接中断，正在恢复 i/3”，最终降级“语音实时连接暂时不可用，已重连 3 次并切换为录音后上传分析。”；`REALTIME_UNAVAILABLE`/503/429 直接降级“实时语音暂不可用，已切换录音后上传分析。”；新增 429 降级单测。`backend/.env.example` 增加 `MOSS_VOICE_NAME`。
- 验证：后端 `uv run pytest -q` **127 passed**（新增同会话 lease 替换、旧 lease 不释放新锁、未消费重连 ticket 不夺锁、429 降级等测试）；前端 `npm run test` **100 passed**。真实 MOSS 会话需付费额度，本轮未实测；RealtimeReconnect 的 3 次上限与降级策略未变。


## v2.61：公开部署前硬化（2026-12-22）

- 按此前 `docs/progress.md` / `docs/deploy.md` 记录的公开部署前待办执行：
  1. SMTP 发信期间释放数据库连接：`api/v1/auth.py` 用可释放的 `AuthDb` 取代请求级长连接（`acquire/release/close` + 查询代理）；`services/email_verification.py` 在 `register` 与 `_issue_code` 发送邮件前 `release()`，异常清理/发送后更新前 `acquire()`；`FakeDb` 测试无这些方法时保持兼容。
  2. 过期验证码与未验证账号清理：worker 新增 `cleanup_verification_data` 每小时 cron（`minute=7`），删除过期或消费超过 1 天的验证码；`UNVERIFIED_ACCOUNT_CLEANUP_DAYS`（默认 7 天，0 关闭）清理超期未确认、无练习会话、近 1 天无新发码的账号（单次 25 个，Supabase Admin，失败只记录异常类型）；`startup` 保存 `ctx["admin"]`。未对真实数据库执行清理。
  3. 每日成本硬停止：`services/quotas.py` 增加 `daily_analysis_usage`/`daily_realtime_usage_ms` 与上限判断；`DAILY_ANALYSIS_LIMIT`（默认 100 次/日）在创建会话与 worker 调用 DeepSeek 前检查，超限返回 429 或标记 `failed/daily_budget_exceeded`；`DAILY_REALTIME_MS_LIMIT`（默认 3,600,000 ms/日）在 realtime ticket 前检查返回 429；0 表示关闭；`AnalysisView` 增加 `daily_budget_exceeded` 文案。真实货币预算/告警联系人仍待用户提供。
- 验证：后端 `uv run pytest -q` **128 passed**（在 v2.60 的 128 项中含本次新增的 SMTP 释放连接、清理任务、每日硬停止 3 项；计入 ticket 测试调整后的实际套件总数）；前端 `npm run test` **100 passed**、`npm run build` 通过。未调用付费模型、未删除真实数据。


## v2.62：临时公网预览部署与真实用户冒烟（2026-12-22）

- 发布前检查：`python scripts/security_scan.py` 通过；`git ls-files` 无 `.env`/`node_modules`/`dist/`/`test-results`/音频；前端构建包逐项比对后端 `.env`：`SUPABASE_SECRET_KEY`/`DATABASE_URL`/`MOSS_API_KEY`/`DEEPSEEK_API_KEY`/`EMBEDDING_API_KEY`/`SMTP_PASSWORD` 全部 absent，仅含允许公开的 `VITE_SUPABASE_URL`/`VITE_SUPABASE_PUBLISHABLE_KEY`/`VITE_API_URL`。
- 隧道方案：本机出口 IP 的 Cloudflare quick tunnel 返回 429（多次重试）；localhost.run 可连通但免费带宽约 1.4KB/s（1.38MB 单文件 60s 仅下 85KB）不可用；最终使用 Tunnelmole 无账号 HTTPS/WSS 隧道（约 220KB/s，1.38MB 前端约 4–6 秒）。隧道二进制/日志/启动脚本放在项目外 `C:\Users\45441\Desktop\aispeak-live\`。
- 运行栈：WSL 便携 Redis 7.0.15（127.0.0.1:6379，GETDEL 验证通过）；FastAPI 生产模式（127.0.0.1:8000，`ENVIRONMENT=production`、`CORS_ORIGINS=["https://wrtqaf-ip-39-170-26-199.tunnelmole.net"]`、`TRUST_PROXY_HEADERS=false`）；arq worker（4 functions：analyze_session + reconciler + 过期录音清理 + 验证码/未验证账号清理，日志显示 Redis 7.0.15 正常）；`frontend/dist/index.html` 用 `VITE_API_URL=https://bh8uit-ip-39-170-26-199.tunnelmole.net` 重新构建，由 `python -m http.server 4173 --bind 127.0.0.1 --directory frontend/dist` 提供。
- 公网地址（临时预览，非永久生产托管）：前端 `https://wrtqaf-ip-39-170-26-199.tunnelmole.net`、API `https://bh8uit-ip-39-170-26-199.tunnelmole.net`。
- 验证：公网前端 200、公网 `/api/v1/health/ready` 200（database/redis ready）、API CORS 返回前端 Origin；公网 Playwright（真实 HTTPS，`isSecureContext=true`）使用一次性测试凭据完成真实账号登录→`/api/v1/me/quota` 200→真实题库 10 套（修正 `titleZh` 重复后卡片无重复话题）→题目弹窗→`检查设备并开始`→设备检测全部通过，全程 `pageerror=[]`；真实登录后侧栏、个人中心与额度渲染正常。未启动 MOSS/DeepSeek 付费调用，未创建练习会话，未删除真实数据。
- 附带修复：`api/questions.ts` 远端题目不再把英文 `topic` 当作中文副标题重复显示；`QuestionCard`/`QuestionsView`/`DeviceCheckView` 对空白副标题隐藏；`.gitignore` 忽略 `.vscode/`；提交 `8fc91b4`。
- 遗留/限制：Tunnelmole 免费隧道可能约 1 小时到期、域名变化后需重新构建前端并更新 CORS；本机需保持开机在线；这不是永久生产托管（无云平台账号/凭据，未创建/绑定任何托管服务）。永久上线需用户提供托管平台账号（前端静态托管 + 支持 WebSocket 的后端/worker + 托管 Redis）或服务器，按 `docs/deploy.md` 配置自有域名与 HTTPS；真实物理麦克风/移动端/真实 MOSS 付费链路/200 份校准等既有未验收项保持未验收。未执行 git push。


## v2.63：GitHub 推送与路演临时预览一键重启（2026-12-22）

- 登录页：移除左侧与顶部 BrandLogo 重复的“AISpeak 爱说”大标题，保留标语与品牌图标（提交 `19c078c`）。
- GitHub：按用户明确指令创建私有仓库 `https://github.com/xingyuzhi07/aispeak` 并推送 `main`（`origin` 已设置）；推送前 `git ls-files` 确认无 `.env`、`node_modules`、`dist/`、`test-results`、音频，`scripts/security_scan.py` 通过；未改为公开仓库。用户 Vercel 登录选择 GitHub 时收不到验证码，Vercel 部署暂缓，未创建任何托管服务。
- 临时预览一键脚本：项目外 `C:\Users\45441\Desktop\aispeak-live\start_preview.py`（后端 venv Python 运行）依次清理旧预览进程（4173/8000/worker/tunnelmole）→确认 WSL Redis 7→启动静态服务 4173→创建前端 Tunnelmole 隧道→生成带当前前端域名的 `run_api.py`/`run_worker.py` 并以生产模式启动 FastAPI/arq worker→创建 API Tunnelmole 隧道→以新 API 地址 `VITE_API_URL` 重建前端→验收本地/公网前端、公网 `health/ready` 与 CORS。调试中修正：PowerShell 子进程调用改为不占用父管道（`stdout/stderr=DEVNULL`），`npm run build` 输出按 UTF-8 容错解码。
- 实测：脚本运行输出 `PREVIEW_READY`，新地址前端 `https://pbf9jt-ip-39-170-26-199.tunnelmole.net`、API `https://jyjvrm-ip-39-170-26-199.tunnelmole.net`；公网 Playwright 真实账号登录→`/api/v1/questions` 10 套加载成功、`isSecureContext=true`、`pageerror=[]`；worker 日志显示 reconciler cron 正常运行。URL 与重启步骤记录在 `urls.json` 与本地助手记忆，路演时用户发送约定暗号即可重新开启。


## v2.64：补齐文字作答与维度分报告（2026-12-22）

- 对照赛题（托福雅思口语陪练版）发现两处需要补齐：① “提供语音和文字两种输入方式”；② 报告需包含各维度得分（此前真实报告 `dimensions=[]`，因 DeepSeek 提示词对维度数组约束不足）。
- 文字作答：后端 `POST /api/v1/responses/{id}/text` 接收 1–8000 字符文本（去空白至少 2 字符），校验 owner/会话与 response 状态，幂等处理已提交 response，删除未提交的 recording 占位并写入 `transcript`/`transcript_source='text'`/metrics（`duration_ms=0`、`wpm=null`），最后子题创建唯一 `analysis_jobs` 并经 `enqueue_analysis_job` 入队（Redis 异常保留 queued 由 reconciler 补偿）；worker 对无录音但有文本的 response 跳过下载/ffprobe/ASR，直接进入同一 RAG + DeepSeek + 证据校验 + 报告链路。前端 `PracticeView` 准备/作答阶段提供“改用文字作答”，停止计时/录音/实时连接并丢弃未提交录音，文字卡片显示词数/字数、错误提示与 Ctrl/⌘+Enter 提交，可返回语音作答；提交后进入分析/报告；`ReportView` 时长为 0 显示“文字作答”，`HistoryView` 同样显示并隐藏 0 WPM；新增 `test_text_answer.py` 4 项（最后子题入队、非最后子题保持 recording、越权/过短拒绝、已提交幂等）。
- 维度分修复：`integrations/deepseek.py` 的 `required_shape` 明确 `dimensions` 必须为四项数组（`fluency_coherence`/`lexical_resource`/`grammatical_range_accuracy` 为 0–9 或 0–5 半档数值，`pronunciation` 为 null）且词表 `unassessed_dimensions` 含 `pronunciation`、`phoneme_accuracy`；真实 DeepSeek 直接调用验证返回 `[6.5, 6.5, 6.5, None]`、1 亮点 + 3 改进（1010 输入 + 761 输出 tokens）。因 pronunciation 无文本分，IELTS 四项齐全才计算的 raw_score 保持 null，不伪造总评分。
- 端到端真实验收：重启预览后，用新建演示账号 `roadshow-demo@aispeak.cn`（凭据保存在项目外 `Desktop/aispeak-live/demo-account.txt`）经公网 HTTPS 完成 IELTS Part 1 文字作答 → `/analysis` → `/report`，47 秒生成真实报告（DeepSeek 1572 输入 + 739 输出 tokens，Embedding 检索 6 条引用，`pageerror=[]`）；但该次为修复提示词前，报告 `dimensions=[]`，修复后的带维度报告待重建验证。演示账号当前 analysis 剩余 2/3、realtime 剩余 10 分钟。
- README：新增“赛题提交材料索引（对应赛题第六章第 1–3 项）”，明确源代码、本地知识库、工程过程材料路径；更新技术栈（Three.js 环境粒子层 + 写实 AI 考官）与“语音与文字两种作答”功能说明。
- 验证：后端 pytest 132 项、前端 Vitest 100 项、`tsc`/build 通过；预览脚本已重启并 `PREVIEW_READY`。未删除真实用户数据；演示账号为本次新建测试账号。


## v2.65：路演前真实实时链路复测与现场演示方案（2026-12-22）

- 用户授权可承担真实 AI API 费用后完成：
  - 文字作答真实报告 2 次：首次（修复提示词前）DeepSeek 1572 输入 + 739 输出 tokens，报告 `dimensions=[]`；清除演示账号旧会话后重建（修复后）DeepSeek 1739 + 778 tokens，报告显示三维度分（流利度与连贯性 6.5 / 词汇资源 6.5 / 语法范围与准确性 6.5）+ 发音与音素未评估，6 条检索引用，41s 完成（公网 HTTPS）。
  - 维度提示词直测 1 次（1010 + 761 tokens）：`dimensions=[fluency_coherence 6.5, lexical_resource 6.5, grammatical_range_accuracy 6.5, pronunciation None]`。
  - 引导模式考官提示词调整后，本地真实 MOSS 实时会话 2 次（临时账号）：`6a936ac9…` 25,158 ms、`54485b0d…` 26,791 ms；WS 直连 `ws://127.0.0.1:8001`，收到 `session_attached`、输入转写 15/16 次、`response.created`×3、`response.audio.context` 9–10 次、下行音频 9–10 帧、`playback.chunk.completed` 9–10 次、`output.transcript` 更新与 `session.closed`；`turns` 8 条、MOSS usage 与 provider_session_id 真实入库；`change_voice`（女声暖暖）无拒绝/超时告警。测试用 `spikes/input_16k.wav` 循环作为 fake microphone，MOSS 在连续无停顿音频下只输出 backchannel “Mm.”；真实说话需在回答后停顿约 1–2 秒，考官才会给出追问。
- 隧道 WebSocket 限制：Tunnelmole 免费隧道对 `/ws/realtime` 返回 404（WebSocket 握手失败），公网预览实时会按设计降级为“录音后上传分析”，其余 HTTP 功能（登录/题库/设备检测/文字作答/报告）正常；Cloudflare quick tunnel 继续 429；Serveo 支持 WS 但吞吐约 5–14KB/s、延迟约 0.6s，不适合实时音频。
- 现场方案：新增项目外 `Desktop/aispeak-live/start_local_demo.py`：开发模式 FastAPI（127.0.0.1:8001，CORS 允许 `http://127.0.0.1:4174`）→ 构建 `aispeak-live/dist-local`（`VITE_API_URL=http://127.0.0.1:8001`，不覆盖公网 `frontend/dist`）→ 静态服务 127.0.0.1:4174；实测本地 API ready 200、静态 200、Playwright 真实账号经 4174 完成 IELTS Part 1 实时录音会话（WS 直连、字幕、考官响应、退出取消）。公网预览仍由 `start_preview.py` 提供（当前 `https://l3ynms-ip-39-170-26-199.tunnelmole.net`，API `https://yntoes-ip-39-170-26-199.tunnelmole.net`，200）。
- 演示账号：新建 `roadshow-demo@aispeak.cn`（已确认，昵称“路演演示”），凭据写入 `Desktop/aispeak-live/demo-account.txt`（不入仓库）；已生成 1 份带三维度分的 IELTS Part 1 真实报告 `aa9a162a-8611-495f-b2b7-7477d9405148`，当前 demo 账号本月分析已用 1/3（剩余 2 次），实时额度未使用（10 分钟）。
- README 同步真实调用/测试数字（后端 132、前端 100、E2E 29）。未 push 敏感文件；提交材料归档与路演行动手册另存桌面。


## v2.66：GitHub 仓库转为 Public（2026-12-22）

- 用户明确指令“把仓库改成公开”：执行 `gh repo edit xingyuzhi07/aispeak --visibility public --accept-visibility-change-consequences`。
- 验证：`gh repo view` 显示 `visibility: PUBLIC`、`isPrivate: false`；匿名访问 `https://github.com/xingyuzhi07/aispeak` 返回 200，匿名 GitHub API 返回 `private=false`、默认分支 `main`；公开前复跑 `scripts/security_scan.py` 通过；仓库仅包含 tracked 源文件/文档/知识库/截图（无 `.env`、`node_modules`、`dist`、测试产物、音频）。
- 同步更新桌面 `AISpeak-路演行动手册.md`（提交材料 4 已满足、无需再加协作者）与本地助手记忆；提交压缩包仍可用（可在提交前用 `git archive HEAD` 重新生成以包含本记录）。


## v2.67：更新仓库真实截图与 README 隐私清理（2026-12-22）

- 用户指出 GitHub README 截图仍是旧版 UI，要求删除 README「快速开始」及其下全部内容（涉及对话隐私），并删除零基础实施手册。
- 截图：使用本机 4174（新版 UI + 真实服务/路演演示账号）重新生成 `docs/screenshots/` 全部 13 张截图：`landing-desktop/mobile`、`login-real`、`questions-real`、`question-detail-real`、`device-check-real`（等待 `.pass-badge` 全部通过后截取）、`practice-realtime`（复制真实 MOSS 会话截图 `moss-local-live.png`）、`practice-review`（真实试录回放）、`report-real`（真实报告：三维度 6.5 + 发音/音素未评估 + 文字作答）、`history-real`、`profile-real`、`profile-data-real`、`account-delete-confirm`；同步 README 截图说明，截图不含密码/密钥/完整转写/真实个人邮箱。
- README：删除从 `## 快速开始` 到文件末尾的全部原有内容；仅保留赛题硬性要求的极简 `## 目录结构`、`## 提交材料路径（赛题第六章第 1–3 项）`、`## 基本运行方法`（指向 `docs/deploy.md` 与 `docs/progress.md`），不含环境变量/配置/测试数字/已知限制等对话内容。
- 删除 `AISpeak-零基础实施手册.md` 与 `docs/AISpeak-零基础实施手册.md`；说明：旧版本仍在 Git 历史提交中，公开仓库的 history 仍可查看；如需彻底清除需重写历史并强推，当前未擅自执行。
- 验证：README 标题仅剩 真实界面截图/功能一览/技术栈/架构/真实服务 vs 本地演示/目录结构/提交材料路径/基本运行方法；`git ls-files` 无两份实施手册；截图全部为新版 UI；`security_scan.py` 通过。

## v2.68：按用户要求恢复 README「快速开始」以下内容（2026-12-23）

- 用户要求把 v2.67 删除的 README「快速开始」及以下内容找回来并补充回去；从 Git 历史 `c5c3466^:README.md` 提取 `## 快速开始` 至文件末尾（共 213 行）恢复，保留当前新版截图说明、功能一览、技术栈、架构、真实服务 vs 本地演示（顶部 111 行）。
- 恢复内容：前置条件、1 配置环境变量（只列变量名）、2 启动本机服务、3 离线单文件、4 测试与检查与最近基线表、赛题提交材料索引（第六章第 1–3 项）、详细目录结构、安全与隐私、当前已知限制、文档导航、License 说明。
- 恢复时仅同步少量已过期事实，不改变原结构：基线表日期更新为 2026-12-22/v2.65；目录树后端测试 21 文件/123 项→22 文件/132 项、前端 15 文件/87 项→17 文件/100 项；已知限制与真实/演示对照中的 MOSS 会话更新为 5 次（12-19 3 次 + 12-22 2 次）、真实分析样本补充 12-22 两次文字作答报告（三维度 6.5 + 发音未评估）；离线包体积改为 1.38 MB / gzip 413 kB；公网冒烟范围补上文字作答/报告；UI 截图账号改为路演演示测试账号。
- 未恢复被 v2.67 删除的两份零基础实施手册（用户本次只要求恢复 README）；未包含任何密钥或变量值。
- 验证：`git diff` 与旧版逐行比对确认恢复；`grep -n "^## " README.md` 显示 11 个章节（真实界面截图/功能一览/技术栈/架构/真实服务 vs 本地演示/快速开始/赛题提交材料索引/目录结构/安全与隐私/当前已知限制/文档导航/License）；`python scripts/security_scan.py` 通过；本次仅文档改动，未改代码，未重跑测试。
