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
