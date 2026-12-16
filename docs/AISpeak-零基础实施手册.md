# AISpeak 零基础实施手册

**用 Qoder + Kimi K3.1 Pro + DeepSeek V4.1 Flash，把 `PRD.md` 做成能跑、能演示的产品**

> 适用对象：只学过 Java 基础、第一次做全栈项目的同学。
> 使用方式：先通读第 0、1、4 章；之后每做一个阶段，就翻到对应章节，**提示词直接复制粘贴**。
> 唯一总指引：项目根目录的 `PRD.md`（v2.0）。本手册只负责告诉你"先做什么、怎么点、说什么话、怎么验收"，遇到冲突以 PRD 为准。

---

## 0. 先看懂全局

### 0.1 一句话说清你在造什么

AISpeak 是一个**托福 / 雅思口语陪练与提分平台**。它真正值钱的地方不是"能聊天"，而是这个闭环：

```text
登录 → 选考试与题目 → 设备检测 → 作答（录音 / 实时对话）
→ 提交后异步分析 → 报告：1 个亮点 + 最多 3 个带"原话证据"的改进点
→ 一键"针对复练" → 对比前后变化
```

P0（封闭试点必须做）只做这个闭环。**不做**：支付、PDF、管理后台、完整模考、听力阅读写作、社区排行榜。PRD 第 2.1 节写得很清楚，别被 AI 带着跑偏。

### 0.2 六个角色，各干各的（先记住这张表）

| 角色 | 它是什么 | 在项目里干什么 | 谁付钱 / 注意 |
|---|---|---|---|
| **Qoder** | 你的 AI 编程 IDE（工作台） | 打开项目、和模型对话、读写文件、跑终端命令、看 diff | 免费版/专业版；自定义模型是否可用取决于你的 Qoder 版本和套餐 |
| **Kimi K3.1 Pro** | 你的"总架构师 + 老师 + 审稿人"（**只在开发时用**） | 读 PRD、出方案、拆任务、解释代码、审查代码、定位疑难 bug、写验收清单 | 用 Moonshot 开放平台的 API Key，按 token 计费，需先充值（最低 10 元）。**产品运行时不用它** |
| **DeepSeek V4.1 Flash** | 双重身份：① 开发时的"施工队" ② 产品运行时的"评分分析引擎" | ① 按明确指令批量写代码、写页面、写测试、改小 bug；② 后端 worker 调 `deepseek-flash` 生成结构化评分 JSON | platform.deepseek.com 的 API Key；便宜、快；PRD 要求分析时**关闭 thinking** |
| **MOSS-Live 1.1** | 产品运行时的实时语音引擎 | 全双工语音对话：边听边说、打断、字幕、音频上下行、usage 计费 | platform.moss.cn 创建 API Key；**只能放在后端**，浏览器不能直接持有 |
| **Supabase** | 账号 + 数据库 + 私有文件存储 + 向量库 | Auth 邮箱登录；Postgres 存业务数据；pgvector 存知识库向量；Storage 存私有录音 | 你截图里项目已建好（东京区、Nano、Healthy）；免费套餐 |
| **Embedding 服务（BGE-M3）** | 把文字变成 1024 维向量的"翻译器" | 知识库入库时向量化、检索时把问题向量化 | **这是你目前唯一缺的账号**：推荐硅基流动（SiliconFlow）的 `BAAI/bge-m3`，有免费额度、OpenAI 兼容、正好 1024 维 |

> 再加两个"幕后角色"：**Redis**（存一次性 WS ticket、arq 异步任务队列、限流；本机用 Docker 跑，或用 Upstash 云 Redis）和 **ffprobe/ffmpeg**（worker 检查录音真实格式与时长）。

### 0.3 一共八个板块，按这个顺序做

| 顺序 | 板块 | 对应 PRD 章节 | 你要拿到的产出 | 难度 | 业余时间预估（每周 10–12 小时） |
|---|---|---|---|---|---|
| 0 | **准备**：装软件、配模型、收密钥、建仓库 | §14.5、§8.4 | Qoder 能对话、`.env` 齐了、git 有第一个 commit | ★ | 1–2 天 |
| 1 | **M0 技术验证**：四条外部链路先通 | §16 M0、§17 | `spikes/` 下 4 个脚本全部跑通 | ★★ | 3–5 天 |
| 2 | **M1 基础与内容**：数据库、后端/前端骨架、题库、rubric | §3、§4、§9、§10、§11、§13.1 | 能注册登录、能看到题目 | ★★★ | 2 周 |
| 3 | **知识库与 RAG**：官方评分标准 + 教学策略入库、可检索 | §7、§18 | `knowledge/` 文档 + 入库脚本 + 检索脚本能返回带来源的片段 | ★★★ | 与 M1 并行，3–5 天 |
| 4 | **M2 离线闭环**：录音上传 → 异步分析 → 报告 → 复练 | §4.3、§4.4、§6、§8.3、§12 | 走通"IELTS Part 2 练习 → 报告 → 复练" | ★★★★ | 2–3 周 |
| 5 | **M3 实时语音**：MOSS-Live 代理、PCM、字幕、打断、降级 | §8.2、§10.3、§11.3–11.4、§13.3–13.4 | 浏览器里能和 AI 考官实时对话并打断 | ★★★★★ | 1–2 周 |
| 6 | **M4 质量与成本**：检索金标、评分校准、额度、埋点 | §6.7、§7.4、§14.4、§15.2 | 有验收数字，知道一次练习花多少钱 | ★★★ | 1 周 |
| 7 | **M5 硬化与试点**：测试、安全、部署、隐私、20–50 人试用 | §14、§15 | 一个可分享的线上链接 + 检查清单 | ★★★ | 1–2 周 |

**时间预期说实话**：PRD 说单人全栈 12–16 周、小团队 8 周。你业余做，**完整 P0 大约 10–14 周**；如果只是课程演示，做"最小演示版"（板块 0–4，实时语音先降级为"录音后上传分析"）**4–6 周**就能跑通核心价值。PRD 第 2.5 节本来就允许"MOSS 连不上就切换录音后上传分析"，所以这不是偷懒，是 PRD 设计的降级路径。

### 0.4 给初学者的 10 条真话

1. **AI 写代码，你负责验收。** 你不需要会写 Python/Vue，但必须每步都亲手运行、亲眼看结果；看不懂就让 AI 用"给大二学生讲"的方式解释。
2. **一次只让 AI 做一个板块、一个文件组。** 一句话让它"把整个项目写出来"＝得到一堆跑不起来的代码，而且你没法排查。
3. **先离线闭环，再实时语音。** 实时全双工是 PRD 里最难的部分（PCM 重采样、打断、回执、重连），先让"录音 → 报告 → 复练"跑通，你才有可演示的东西。
4. **Kimi 想，DeepSeek 做。** 方案、审查、难 bug 找 Kimi；按方案批量写文件找 DeepSeek。反了会又贵又乱。
5. **密钥永远不进代码、不进聊天记录、不进前端。** 只放 `backend/.env`（以及 Qoder 的模型设置里）。前端只能有 `VITE_SUPABASE_URL` 和 `VITE_SUPABASE_PUBLISHABLE_KEY`。
6. **AI 记不住你的项目。** 每次新开对话，先 `@PRD.md` 和 `@docs/progress.md`；每完成一步，让 AI 把进度写进 `docs/progress.md`。
7. **考试规则以官方 PDF 为准，不以 AI 的记忆为准。** 2026 年托福口语已经改成 Listen and Repeat + Take an Interview，AI 很可能还背旧题。知识库必须你（和 AI 一起）从官方资料核对后提供。
8. **报错是常态，不是失败。** 把完整报错原文贴给 AI，而不是说"跑不起来"。
9. **每完成一个能跑的小版本就 `git commit`。** 改坏了能回退，这是你唯一的安全网。
10. **版权和估分承诺是红线。** 官方 PDF 不要整份搬进公开仓库/产品；评分没达到 PRD §6.7 的校准门槛前，只能叫"练习反馈/练习估计"，不能宣传"预测官方分数"。

---

## 1. 准备阶段（第 0 天）

### 1.1 装软件（Windows）

| 软件 | 干什么用 | 怎么装 | 装完验证 |
|---|---|---|---|
| **Qoder IDE** | 你的工作台 | 官网下载 Windows 安装包，安装后登录（你已有账号） | 能打开项目、右侧能对话 |
| **Git** | 版本存档 | git-scm.com 下载，一路默认 | `git --version` |
| **Python 3.11** | 后端语言 | python.org 下载 3.11.x，安装时**勾选 Add python.exe to PATH** | `python --version` 显示 3.11.x |
| **uv** | Python 包管理（PRD 指定） | PowerShell 运行 `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`，或 `pip install uv` | `uv --version` |
| **Node.js LTS（20+）** | 前端运行环境 | nodejs.org 下载 LTS，一路下一步 | `node -v`、`npm -v` |
| **Docker Desktop** | 本机跑 Redis（worker 需要） | docker.com 下载；需开启 WSL2。嫌重可改用 Upstash 云 Redis（注册后复制 `rediss://...` 地址） | `docker --version` |
| **ffmpeg（含 ffprobe）** | worker 检查录音格式/时长 | PowerShell：`winget install Gyan.FFmpeg`，重开终端 | `ffprobe -version` |

> 这些验证命令可以直接在 Qoder 的终端里运行（菜单 Terminal → New Terminal，或按 `` Ctrl+` ``）。把输出贴给 AI，它就知道你环境缺什么。

### 1.2 打开项目，认识 Qoder Desktop 界面

> 本手册使用的是 **Qoder Desktop**，不要把 Qoder IDE 的菜单路径混进来。

1. 在 Qoder Desktop 选择 **New workspace**，添加 `C:\Users\45441\Desktop\project-AISpeak` 作为项目文件夹；如果它已出现在工作区列表中，直接打开并确认你信任该目录。执行位置选择 **Local**，前期不要急着用 Worktree。
2. 在本地工作区中新建任务。任务输入框底部可以切换**模型**和执行位置；输入需求时可引用项目文件（例如 `PRD.md`，具体引用方式以你当前版本输入框提示为准）。
3. AI 请求运行命令、访问网络或修改文件时，先核对路径、命令和 diff，再点允许 / Accept。不要为了追求速度放开全部权限；每次只做一个可验证的小任务。
4. 验证命令可以让 Agent 在本地工作区执行并返回完整输出；需要手动运行时，使用当前工作区的终端面板，或打开 Windows Terminal / PowerShell 后进入对应项目目录。后端、前端、worker 需要分开的终端进程。
5. 项目里的 `fastapi`、`supabase`、`rag-implementation` 技能用于约束对应实现；它们不是产品运行时组件，也不会替你完成真实 API 联调。

### 1.3 在 Qoder Desktop 里配置 Kimi K3.1 Pro 和 DeepSeek V4.1 Flash

**点击路径**（依据 Qoder Desktop 官方 Custom models 文档）：

```text
用户菜单 → Settings（Windows 也可按 Ctrl+,）→ Models → Add model
```

Qoder 已提供 **Kimi** 和 **DeepSeek** 预设提供商：优先选择对应 Provider 和目标模型，在配置页输入自己的 API Key，不要贴进聊天框。若预设列表没有你需要的准确模型 ID，再选 **Provider → Custom → OpenAI Compatible → Chat Completions API**，填写服务商给出的准确 Base URL、API Key 和 Model ID。

| 配置项 | Kimi K3.1 Pro（架构与审查） | DeepSeek V4.1 Flash（明确任务施工） |
|---|---|---|
| 提供商 | 预设 `Kimi`，或 OpenAI Compatible | 预设 `DeepSeek`，或 OpenAI Compatible |
| 自定义 Base URL（仅预设不可用时） | `https://api.moonshot.cn/v1` | `https://api.deepseek.com`（若服务商要求 `/v1`，以其文档为准） |
| 模型 ID | `kimi-k3.1-pro` | `deepseek-flash`（稳定别名，不要填展示名 `DeepSeek-V4.1-Flash`） |
| API Key | 在 Moonshot 开放平台创建并确认额度 | 在 DeepSeek 开放平台创建并确认余额；建议与产品运行时使用不同 Key |
| 显示名称 | `Kimi-K3.1Pro-架构师` | `DS-V4.1Flash-施工队` |

按模型服务商公布的能力设置 Context window、Thinking、Maximum output tokens 等选项，然后点击 **Validate and add model**。验证通过后，回到任务输入框底部的模型选择器，选择刚添加的模型。

**配置完必须做一次验证**：分别切到 Kimi 和 DeepSeek，发送下面这句话。模型自我报名字只能作辅助，最终以 Models 配置和任务选择器里显示的值为准：

```text
请不要修改任何文件。阅读 PRD.md 第 2.1 节，用 5 条以内列出 P0 必须做的功能，并指出哪些 P1 功能现在不能做。
```

> 自己的 API Key 由对应服务商直接计费，不消耗 Qoder Credits；直接使用 Qoder 内置模型则按选择器显示的 Credits 规则计费。Repo Wiki 是另一项代码文档功能，使用固定模型并单独计费，它不是本项目的托福/雅思 RAG 知识库。

### 1.4 给 Qoder 立规矩：创建 `AGENTS.md`

在 Qoder 里**切到 DeepSeek**（这种写文档的活不用 Kimi），发送：

```text
请先完整阅读项目根目录的 PRD.md（它是本项目唯一总指引），然后创建 AGENTS.md，写入以下规则：
1. 任何改动前先读 PRD.md 的相关章节；发现需求冲突先停下来问我，不要自行改需求或加 P1 功能。
2. 技术栈固定：Vue 3 + TypeScript + Vite + Pinia + Vue Router；Python 3.11 + FastAPI + Pydantic v2；Supabase（Postgres + pgvector + Storage + Auth）；Redis + arq；MOSS-Live 1.1；DeepSeek 模型名固定用 deepseek-flash；Embedding 固定用 BAAI/bge-m3（1024 维）。
3. 密钥只放 .env，绝不写进代码、日志、前端、测试文件；前端只允许 VITE_SUPABASE_URL 和 VITE_SUPABASE_PUBLISHABLE_KEY。
4. 每完成一个任务，把"做了什么、改了哪些文件、怎么运行、怎么验证、下一步"追加到 docs/progress.md。
5. 我是只学过 Java 基础的大二学生：每次改完要用通俗中文告诉我改了哪些文件、为什么这么改、我怎么亲手验证；解释报错原因。
6. 一次只做一个板块，不要一次性生成整个项目。
写完后创建 docs/progress.md，记录"阶段 0：准备中"，并用 5 行以内总结你读到的 P0 范围。
```

验收：项目根目录多出 `AGENTS.md` 和 `docs/progress.md`。

### 1.5 收集密钥：去哪点、复制什么、放哪

> 原则：先全部记在你自己的密码管理器/记事本里，**等 1.6 建好 `.env` 再手动粘进去**，不要贴进任何 AI 对话框。

| 变量名 | 去哪拿（点击路径） | 长什么样 | 放哪 |
|---|---|---|---|
| `VITE_SUPABASE_URL` | Supabase 项目首页 Project URL 右侧 **Copy**，或 Project Settings → API Keys；以控制台实际复制值为准，不要根据截图手敲 | `https://<PROJECT_REF>.supabase.co` | 前端 `.env` + 后端 `SUPABASE_URL` |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | 同上 → **Publishable key** | `sb_publishable_...` | 前端 `.env`（可公开） |
| `SUPABASE_SECRET_KEY` | 同上 → **Secret keys** → default secret key | `sb_secret_...` | 仅后端 `.env`，**绝不能进前端** |
| `DATABASE_URL` | 项目页顶部绿色 **Connect** 按钮 → Connection string → 选 **Session pooler**（IPv4 可用，端口 5432）→ 复制 URI → 把 `[YOUR-PASSWORD]` 换成数据库密码 | `postgresql://postgres.xxxx:密码@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres` | 仅后端 `.env`（密码有 `@ : #` 等字符要做 URL 编码） |
| `MOSS_API_KEY` | platform.moss.cn/app/api-keys/ → 创建密钥 | `sk-...` 或平台格式 | 仅后端 `.env` |
| `DEEPSEEK_API_KEY` | platform.deepseek.com → API keys → 创建 | `sk-...` | 后端 `.env`（建议给 Qoder 和给产品各建一个 Key，方便看各自用量） |
| `EMBEDDING_API_KEY` | cloud.siliconflow.cn 注册 → API 密钥 → 新建；模型用 `BAAI/bge-m3` | `sk-...` | 仅后端 `.env` |
| `REDIS_URL` | 本机 Docker 跑就是 `redis://localhost:6379`；用 Upstash 就是它给的 `rediss://...` | — | 后端 `.env` |

**关于你截图里的 Supabase 项目**：项目名 `454414672@qq.com's Project`，区域 Northeast Asia (Tokyo)，Nano 规格，状态 Healthy，还没有 migration、没有备份、没连 GitHub——正好从零开始。页面顶部有一条维护通知（12 月 15 日 22:15–23:15），**那个时间段别做数据库迁移或演示**。免费项目长期不访问会被暂停，演示前提前打开。

**数据库密码忘了**：Project Settings → Database → Reset database password。重置后 `DATABASE_URL` 里的密码也要同步改。

### 1.6 建 `.env` 和 git 仓库

在 Qoder 里对 **DeepSeek** 说：

```text
请阅读 PRD.md 第 14.5 节环境变量表，然后：
1. 创建 backend/.env.example 和 frontend/.env.example，只写变量名和示例占位符（不要真实密钥）。后端变量至少包含：ENVIRONMENT、SUPABASE_URL、SUPABASE_PUBLISHABLE_KEY、SUPABASE_SECRET_KEY、DATABASE_URL、REDIS_URL、MOSS_API_KEY、MOSS_WS_URL、MOSS_MODEL、DEEPSEEK_API_KEY、DEEPSEEK_BASE_URL、DEEPSEEK_MODEL、EMBEDDING_API_KEY、EMBEDDING_BASE_URL、EMBEDDING_MODEL、EMBEDDING_DIM、CORS_ORIGINS。前端只放 VITE_SUPABASE_URL、VITE_SUPABASE_PUBLISHABLE_KEY、VITE_API_URL。
2. 创建根目录 .gitignore：忽略 .env、.venv/、node_modules/、dist/、__pycache__/、*.pyc、.pytest_cache/、spikes/*.pcm、spikes/*.wav、.DS_Store。
3. 初始化 git 仓库并提交第一个 commit（提交 PRD.md、AGENTS.md、docs/progress.md、两个 .env.example、.gitignore）。
4. 运行 git status 和 git log --oneline，把输出给我看，确认没有任何 .env 被跟踪。
```

然后你自己把 `backend/.env.example` 复制成 `backend/.env`、`frontend/.env.example` 复制成 `frontend/.env`，把 1.5 收集的真实值填进去。填完让 AI 跑一个"只检查变量是否齐全、不打印值"的小脚本（可以直接说："写个 scripts/check_env.py，只打印每个变量是已设置还是缺失，不要打印值"）。

### 1.7 提问公式：以后每句话都按这个结构说

```text
【背景】我在做 AISpeak 的哪一步（@PRD.md 第几节 / @docs/progress.md）
【目标】这次只要一个具体结果（例如：新增一个接口 / 修一个报错）
【约束】技术栈、目录、不要动哪些文件、安全要求
【验收】怎么算成功（命令、页面、测试），写完后告诉我怎么亲手验证
```

**报错时用这个模板**（比"跑不起来"有用一百倍）：

```text
我在执行【命令/操作】时遇到这个错误：
【把完整报错原文整段粘贴，包括最后几行】
我刚才做过的步骤是：【…】
请先判断是环境问题、代码问题还是配置/密钥问题；给我最可能的 2 个原因和按顺序的排查命令；先不要大改代码，等我确认。
```

---

## 2. 板块一：M0 技术验证（3–5 天，别跳过）

PRD §17 说"唯一推荐实施顺序：先做 M0 四个真实技术验证"。目的不是做功能，而是**用最小脚本证明四个外部服务在你的电脑上真的能用**。四个脚本都放 `spikes/`，每个不超过 100 行。

### 2.1 验证 DeepSeek：能否返回合法 JSON

**模型：DeepSeek**。提示词：

```text
请阅读 @PRD.md 第 6.4、6.5、11.5 节。在 spikes/deepseek_json_test.py 写一个最小验证脚本：
- 从 backend/.env 读取 DEEPSEEK_API_KEY、DEEPSEEK_BASE_URL、DEEPSEEK_MODEL（默认 deepseek-flash）；
- 用 openai SDK 调用 chat.completions.create：model 用环境变量里的值，response_format={"type":"json_object"}，extra_body={"thinking":{"type":"disabled"}}，temperature=0，max_tokens=2000；
- 给一段约 60 词的英文口语回答（关于 cities）和一小段评分要点，要求模型只返回一个 JSON，字段按 PRD 6.4：raw_score_estimate、strengths、improvements（每项含 dimension、priority、evidence、issue、suggestion、rewrite、next_drill、citation_ids）、confidence、unassessed_dimensions；
- 打印返回的 model、token 用量，以及 json.loads 后的 improvements[0]；
- 不要写入任何真实密钥。
写完后告诉我怎么运行（uv run python ...），以及成功时应该看到什么。
```

运行后**成功标准**：终端打印出 `model`（形如 deepseek-v4.1-flash-xxxx）、token 数、以及一条包含 `evidence` 的改进项。把输出贴给 AI 看一遍，让它确认结构符合 PRD。

### 2.2 验证 MOSS-Live：服务端能否连上并完成一次会话

先准备一段测试录音（10 秒左右、16 kHz 单声道）：

```bash
ffmpeg -i 你的测试音频.m4a -ar 16000 -ac 1 -c:a pcm_s16le spikes/input_16k.wav
```

**模型：Kimi**（协议细节多，让它先核对官方文档）。提示词：

```text
请先阅读 @PRD.md 第 8.2、11.4 节，并打开 https://platform.moss.cn/docs/scenarios/moss-live 与 https://platform.moss.cn/docs/reference/moss-live 核对最新协议。然后写 spikes/moss_smoke.py（服务端脚本，不超过 120 行）：
1) 从 backend/.env 读 MOSS_API_KEY、MOSS_WS_URL、MOSS_MODEL；
2) 用 websockets 连接 wss://api.mosi.cn/v1/realtime?model=moss-live-1.1，API Key 只放握手请求头 Authorization: Bearer <key>；
3) 发送 {"action":"attach_session","session_id":null}，打印收到的 session_attached；
4) 发送 session.update 设置一个英文雅思口语考官 persona（名字 AISpeak Examiner，简短人设），等待 session.updated，检查 data.error 为空；
5) 发送 {"action":"mic_state","enabled":true}；
6) 如果 spikes/input_16k.wav 存在：按 20ms 一帧（640 字节）以实时速度发送 16k 单声道 PCM；打印所有 transcript 事件；把收到的二进制音频按 48k 单声道 PCM 追加写入 spikes/output_48k.pcm；
7) 约 10 秒后发送 {"action":"session.close"}，最多等 5 秒，打印 session.closed 和 data.usage。
写完后告诉我：怎么运行、成功标准是什么、如果 Windows 下 websockets 的请求头参数名与 PRD 示例不同该以哪个为准。
```

**成功标准**：看到 `session_attached` → `session.updated`（无 error）→ 若干 `input.transcript.*` / `output.transcript.*` → `session.closed` 带 usage。把 `output_48k.pcm` 转成 wav 听一下：
`ffmpeg -f s16le -ar 48000 -ac 1 -i spikes/output_48k.pcm spikes/output.wav`

> 如果连不上：先查 Key 是否复制完整、账户是否有余额/额度、网络是否需要代理。MOSS 1.1 是 2026-12-14 刚发布的版本，若 `moss-live-1.1` 不可用，按官方文档改用可用快照 ID，并记到 `docs/progress.md`。

### 2.3 验证 Supabase：扩展、JWKS、数据库连接、私有桶

**你手动在控制台点（约 5 分钟）**：

1. 左侧 **Database → Extensions**：搜索 `vector` 和 `pg_trgm`，都打开。
2. 左侧 **Authentication → Providers / Sign In**：确认 Email 开启。**开发期**可以先把 "Confirm email" 关掉（方便测试账号立刻能登录）；**试点上线前再打开**（PRD AUTH-1 要求未验证邮箱不能创建练习）。
3. 左侧 **Authentication → Signing Keys / JWT Keys**：确认在用非对称签名密钥（ECC/RSA）。验证方法：把控制台复制的 Project URL 与 `/auth/v1/.well-known/jwks.json` 拼接后在浏览器打开，即 `https://<PROJECT_REF>.supabase.co/auth/v1/.well-known/jwks.json`；能看到 `{"keys":[...]}` 就对了。
4. 左侧 **Storage → New bucket**：名字 `recordings`，**不要勾 Public**，文件大小上限 25 MiB，Allowed MIME types 填 `audio/webm,audio/ogg,audio/wav,audio/mpeg`。

**然后对 DeepSeek 说**：

```text
请阅读 @PRD.md 第 9 节，为我输出一份 Supabase 控制台核对清单（只输出清单，不改文件）：
1) Database → Extensions 要启用哪两个扩展；
2) 如何确认 Auth 正在使用非对称签名（JWKS 地址是什么，返回里应该有什么）；
3) Storage 私有桶 recordings 的参数；
4) Project Settings → API Keys 里哪些 key 分别填到后端/前端哪些变量；
5) DATABASE_URL 为什么选 Session pooler 而不是 Direct，密码含特殊字符怎么处理。
```

再让它写一个 15 行的 `spikes/supabase_connect_test.py`：用 asyncpg 连 `DATABASE_URL`，执行 `select now()` 和 `select extname from pg_extension`，打印结果。成功标准：能连上、能看到 `vector`。

### 2.4 验证 Embedding：BGE-M3 是否返回 1024 维

**模型：DeepSeek**。提示词：

```text
请写 spikes/embedding_test.py：从 backend/.env 读 EMBEDDING_API_KEY、EMBEDDING_BASE_URL（https://api.siliconflow.cn/v1）、EMBEDDING_MODEL（BAAI/bge-m3）、EMBEDDING_DIM（1024），用 openai SDK 调 embeddings.create，分别输入一句英文和一句中文，打印返回向量的维度，并断言等于 1024，不等于就报错退出。告诉我怎么运行、成功输出是什么。
```

**M0 退出条件**：`docs/m0-checklist.md` 里四条全打勾：

- [ ] DeepSeek 返回合法 JSON（记录实际 model 名与 token 数）
- [ ] MOSS 完成一次 attach → 对话 → close（记录是否收到 usage）
- [ ] Supabase 扩展启用、JWKS 正常、asyncpg 能连库、recordings 私有桶已建
- [ ] BGE-M3 返回 1024 维

让 **Kimi** 审查一遍："请阅读 @docs/m0-checklist.md 和 spikes/ 下四个脚本，判断四条验证是否真的通过，有没有把'假通过'（比如 mock 掉了、异常被吞了）当成通过。"

---

## 3. 板块二：M1 基础与内容（第 1–2 周）

目标：数据库建好、后端能启动、前端能注册登录、题库里有题、知识库能入库。**这一步不碰录音和评分。**

### 3.1 冻结架构与接口契约（Kimi 出方案）

切到 **Kimi**，提示词：

```text
请以"总架构师"身份，只读不改代码。完整阅读 @PRD.md 第 3、4、9、10 节，输出两份文档草案给我确认：
A. docs/architecture.md：P0 模块图（Vue 页面、FastAPI 路由、worker、Supabase 各表、Redis、MOSS、DeepSeek、BGE-M3 的关系，用文字箭头图表示），并写明每个模块的职责边界。
B. docs/api-contract.md：把 PRD 10.1 的每个接口整理成表格：方法、路径、请求体、成功响应、错误 code、是否需要 JWT、幂等要求。
要求：严格按 PRD，不新增 P1 功能；PRD 没写细、需要我拍板的地方单独列成"待确认清单"（最多 8 条）。
```

你逐条看"待确认清单"，拿不准就选最简单的方案（例如"分析失败重试先手动点按钮，不做自动重试"）。确认后让 Kimi 把文档写入 `docs/`。

### 3.2 数据库迁移（DeepSeek 写 SQL → 你在 SQL Editor 执行）

对 **DeepSeek** 说：

```text
请按 @PRD.md 第 9.2、9.3、9.4 节生成数据库迁移文件：
- supabase/migrations/0001_init.sql：开头先 create schema if not exists extensions; 再 create extension vector / pg_trgm；包含 9.2 的全部表、索引、9.3 的 match_knowledge_chunks 函数（及 revoke）、9.4 中除 storage 外的 RLS 策略和 revoke 语句。
- supabase/migrations/0002_storage.sql：只放 storage.objects 的 recordings 策略。
- supabase/migrations/0003_feedback.sql：新增 report_feedback 表（report_id、user_id、rating 1-5、comment、created_at），启用 RLS，仅本人可插入/查看。
每段 SQL 加中文注释。生成后告诉我：应该先执行哪个文件、在 SQL Editor 里怎么执行、每张表的用途，以及执行完怎么核对。
```

**你手动执行**：Supabase 左侧 **SQL Editor → + New query** → 粘贴 `0001_init.sql` 全文 → 点 **Run**。成功后依次执行 `0002`、`0003`。到 **Table Editor** 看表是否都在（profiles、questions、question_items、practice_sessions、responses、recordings、turns、reports、analysis_jobs、usage_events、knowledge_documents、knowledge_chunks…）。

常见报错：`schema "extensions" does not exist` → 先单独执行 `create schema if not exists extensions;`；`function auth.uid() does not exist` → 你连错了项目，确认 SQL Editor 打开的是这个项目。

### 3.3 后端骨架（DeepSeek 写，Kimi 审）

对 **DeepSeek** 说：

```text
请按 @docs/architecture.md 和 @PRD.md 第 8.4 节目录、第 11.1~11.3 节，创建后端骨架（只做骨架和健康检查，不做业务）：
- backend/pyproject.toml（用 uv 管理，Python 3.11，依赖按 PRD 11.1：fastapi[standard]、pydantic-settings、PyJWT[cryptography]、httpx、openai、websockets、asyncpg、supabase、arq、redis 等）
- backend/app/main.py、app/core/config.py、app/core/security.py（按 PRD 11.2 用 JWKS 验签）
- app/api/v1/health.py：GET /api/v1/health/live 和 /api/v1/health/ready（ready 只检查 Postgres 和 Redis，不调用任何付费模型）
- backend/tests/test_health.py
完成后告诉我：怎么 uv sync、怎么启动（uv run fastapi dev app/main.py）、浏览器打开哪个地址、怎么跑 pytest，以及每个文件的作用。
```

**你验收**：`uv sync` 成功；启动后浏览器打开 `http://127.0.0.1:8000/api/v1/health/live` 返回 200；`/docs` 能看到接口文档。

### 3.4 前端骨架 + 登录注册（DeepSeek 写）

```text
请按 @PRD.md 第 8.4 节和第 13.1 节，在 frontend/ 创建 Vue3 + TS + Vite + Pinia + Vue Router 骨架：
1) 路由：/login、/、/questions、/device-check、/practice/:sessionId、/report/:reportId、/history（后四个先用占位组件）
2) src/lib/supabase.ts、src/api/client.ts 按 PRD 13.1
3) src/stores/auth.ts：邮箱注册、登录、登出、监听 onAuthStateChange；未登录访问受保护页面跳 /login
4) 登录页：邮箱 + 密码，注册/登录切换，错误信息用中文显示；登录成功跳首页并显示邮箱和"退出登录"
5) 样式干净即可，不引入大型 UI 库
写完后告诉我怎么 npm install / npm run dev，以及我要在 Supabase Authentication 里检查什么设置才能注册成功。
```

**你验收**：浏览器打开 `http://localhost:5173`，用一个真实邮箱注册 → 登录 → 首页显示邮箱 → 刷新页面仍保持登录 → 退出登录。

#### 3.4.1 当前本地前端演示：导航、页脚与头像（2026-12-16）

上面的生产目标仍是 Supabase Auth；当前仓库同时提供**纯前端本地演示**，不能把本地登录、头像或图片处理当成真实账号、上传和云端同步。本轮没有新增后端、数据库表、SQL 迁移或环境变量。

| 文件 | 本轮作用 |
|---|---|
| `frontend/src/views/LandingView.vue` | 桌面顶部未登录保留首页、学习空间、个人中心，已登录只保留首页；绿色按钮未登录显示“注册/登录”，已登录显示“进入学习空间”。删除整个公开页脚及废弃样式；Hero 与底部 CTA 继续显示“免费开始” |
| `frontend/src/data/avatars.ts` | 10 个原创暖色卡通内联 SVG，统一 `viewBox="0 0 120 120"`；提供预设查询与按邮箱 / 昵称稳定回退 |
| `frontend/src/stores/auth.ts` | 不改变 `DemoUser { nickname, email }`；新增 `avatar`、`setAvatar`、`resetAvatar`、`removeCustomAvatar` 和纯函数 `isValidAvatar`，按邮箱读写 `aispeak-avatar-v1` |
| `frontend/src/components/UserAvatar.vue` | 统一渲染预设 SVG、自定义图片与非法值回退，提供可读 aria-label、圆形裁切和圆环 |
| `frontend/src/components/AvatarDialog.vue` | 头像预览、10 个预设、随机选择、恢复默认、图片点击 / 拖拽上传、2MB 与格式校验、canvas 居中裁切为 256×256，以及保存失败提示 |
| `frontend/src/components/AppShell.vue` | 替换侧边栏、移动端和顶栏昵称首字；顶栏菜单包含查看资料、更换头像、退出登录 |
| `frontend/src/views/ProfileView.vue` | 个人信息卡使用 76px 头像；打开 / 关闭弹窗并恢复焦点；读取并清理 `?avatar=1`；限制网格子项最小宽度以消除移动端横向溢出 |
| `frontend/src/App.vue` | 等路由匹配完成后再创建过渡节点，避免首次打开公开首页或登录深链接时出现 AppShell 空壳 |
| `frontend/src/tests/avatar.test.ts` | 校验预设唯一性、非法数据、损坏存储、跨 Pinia 恢复、退出保留与写入失败回滚 |

**本地数据怎么清**：

- 只清头像：浏览器开发者工具 Console 执行 `localStorage.removeItem('aispeak-avatar-v1')`，刷新后回退默认头像。
- 清登录：`localStorage.removeItem('aispeak-auth-v1')`。退出登录不会清头像，同一邮箱重新登录会恢复。
- 当前头像结构是 `{ [email]: AvatarValue }`；键名中的 `v1` 是版本号。损坏 JSON、未知 presetId、非图片 data URL 或超长数据会被容错，不应导致白屏。

**运行与自动验收**：

```bash
cd frontend
npm run dev
npm run test
npm run build
```

**你亲手验收**：

1. 未登录打开 `/`：桌面只有三项文字导航和绿色“注册/登录”；点击应进入注册模式，URL 带 `redirect=/questions`。登录后桌面文字导航只保留“首页”，不再重复显示“学习空间 / 个人中心”，同一按钮显示“进入学习空间”；Hero 和底部 CTA 仍是“免费开始”。
2. 页面滚到底：最后一段是底部 CTA，没有 Logo / 版权页脚；首屏样张和 FAQ 的“AI 练习反馈，非官方成绩”仍在。用浏览器设备模式检查 1180、901、390、375px，无重叠和整页横向溢出。
3. 登录后进入个人中心，点击头像或“更换头像”：默认头像桌面 5 列、手机 4 列；选择预设后保存，个人中心、侧边栏、顶栏和移动端应同步，刷新后保留。
4. 上传非图片和大于 2MB 的图片，应看到文字错误；合法 PNG / JPG / WebP 应生成 256×256 本地预览。保存失败时原头像不变。点击“移除自定义图片”并保存可恢复默认。
5. 顶栏头像菜单的“更换头像”会进入 `/profile?avatar=1`，弹窗自动打开后 URL 回到 `/profile`。Esc、遮罩、焦点返回和减少动态效果也要检查。
6. 构建后双击 `frontend/dist/index.html`，确认 `file://` 下预设头像仍显示；这不代表图片已上传服务器。

### 3.5 Rubric 快照（结构化评分标准）

评分标准**不能只靠向量检索**（PRD §7.1：官方核心 rubric 要结构化为版本快照、精确读取）。让 **Kimi** 起草结构、你来核对官方原文：

```text
请阅读 @PRD.md 第 6.1、6.2、6.3、6.4 节。设计两个评分标准快照文件的 JSON 结构并生成骨架：
- backend/app/rubrics/ielts_speaking_v1.json：四个维度（fluency_coherence、lexical_resource、grammatical_range_accuracy、pronunciation），每个维度含 0-9 各 band 的"官方描述要点（英文原句摘要）+ 中文解释 + 常见表现"；pronunciation 标注"无 Acoustic 证据时不得打分"。
- backend/app/rubrics/toefl_speaking_2026_v1.json：listen_and_repeat 与 take_an_interview 两个任务族，各含 0-5 分描述、关注维度、raw 0-55 与 band 1-6 的说明（band 映射标注为 null/待官方映射确认）。
要求：你记忆里不确定的官方描述一律写成 "TODO_VERIFY" 并列出需要我对照的官方文件，绝对不要编造官方措辞。先输出结构，我确认后再写文件。
```

写完后你对照第 4 章下载的官方 PDF，把 `TODO_VERIFY` 全部核对掉。

### 3.6 题库种子（先少量，跑通再扩到 10 套）

对 **DeepSeek** 说：

```text
请按 @PRD.md 第 2.3、4.2、9.2 节，完成题库种子三件事：
1) data/questions_seed.schema.json：定义 questions 与 question_items 的 JSON Schema（字段与 PRD 9.2 两张表对齐）。
2) scripts/validate_questions.py：校验 task_type 枚举（只允许 ielts_part_1/2/3、listen_and_repeat、take_an_interview）、每题子题数量、prep/speak 秒数范围、slug 唯一、reference_answer 非空、source/license 必填；报错要定位到具体题目和字段。
3) data/questions_seed.json：先小批量——IELTS Part 1/2/3 各 2 套；TOEFL Listen and Repeat 2 个场景（每场 7 句）；TOEFL Take an Interview 2 个场景（每场 4 问，每问 speak_seconds=45）。source 和 license 写 "self-authored"。托福只用 2026 新题型，绝对不要出现旧 Task 1-4。
再写 scripts/import_questions.py：先整体校验，全部通过后用事务写入 questions/question_items 并置 published，任何一行失败则全部回滚。
写完后告诉我怎么运行、导入后怎么在 Table Editor 核对数量。
```

**验收**：`questions` 表有 8 套题；`question_items` 里 Listen and Repeat 场景各 7 条、Interview 各 4 条。后面内容扩充到 PRD 要求的每族 10 套时，重复用同一校验器即可。

### 3.7 知识库

见下一章。**知识库入库（3.6 之后、进入 M2 之前必须完成）**，因为评分流水线要用它。

**M1 退出条件**：能注册登录；题库已导入；rubric 快照无 `TODO_VERIFY`；知识库至少 8 篇 P0 文档已入库并能检索出结果。

---

## 4. 知识库与 RAG（你最关心的问题，单独讲透）

### 4.1 AI 到底会不会"自己检索"？

要分三层看，很多初学者就是在这里搞混的：

| 层 | 谁 | 它能不能自己查资料 | 对你意味着什么 |
|---|---|---|---|
| 开发时 | **Qoder 里的 Kimi / DeepSeek** | 能读你项目里的文件；开启联网/搜索工具时能查网页 | 可以帮你"找资料、整理成文档、提取官方 rubric"，但它**查到的东西不会自动变成产品知识库**；而且它可能记错或编造官方措辞，必须你拿官方 PDF 核对 |
| 产品运行时 | **后端调用的 DeepSeek API（`deepseek-flash`）** | **不能。** 它不联网、不记得你的文档，只看得见你这一次请求里塞给它的文字 | 所谓"AI 自动检索知识库"，必须由你实现 RAG：文档 → 分块 → 向量化 → 存进 pgvector → 用问题时检索 Top 6 → 把片段塞进 prompt → 要求模型引用 chunk_id → 你校验引用 |
| 产品运行时 | **MOSS-Live** | 不负责查资料 | 它只负责实时语音对话、字幕、音频；评分分析是 worker 里 DeepSeek 的活 |

**结论**：知识库必须**你提供并入库**；入库之后，产品里的 AI 才能"检索"。PRD §7.1 还特别说明：官方核心 rubric 应该结构化成版本快照直接读取，RAG 主要负责"教学依据和练习建议"（为什么错、怎么改、怎么练），以及给引用来源。检索不到依据时，可以给通用语言建议，但**不能伪造引用**。

### 4.2 具体要提供什么？（14 份文档清单）

全部放在项目根目录 `knowledge/` 下。P0 = 必须先有；P1 = 有余力再加。

| # | 文件（建议路径） | 考试/任务 | 写什么 | 来源 | 优先级 |
|---|---|---|---|---|---|
| 1 | `knowledge/ielts/speaking-band-descriptors.md` | 雅思通用 | 四个维度（FC / LR / GRA / P）× band 0–9 的官方描述（英文原句摘要 ≤40 词 + 中文解释 + 典型表现）。**按"维度+band"整行保存，不能拆断** | IELTS 官方 Band Descriptors PDF | P0 |
| 2 | `knowledge/ielts/speaking-format.md` | 雅思通用 | Part 1/2/3 各自时长、流程、允许与禁止事项（Part 2 有 1 分钟准备、说 1–2 分钟） | ielts.org 官方 Speaking 格式页 | P0 |
| 3 | `knowledge/ielts/part1-strategy.md` | IELTS Part 1 | 如何答：直接回答 + 1–2 句展开；常见追问；不要背长答案 | 自建（可让 AI 起草后人工改） | P0 |
| 4 | `knowledge/ielts/part2-strategy.md` | IELTS Part 2 | 1 分钟准备怎么写提纲；2 分钟独白的"开头-经过-转折-感受"故事线；卡壳时怎么续 | 自建 | P0 |
| 5 | `knowledge/ielts/part3-strategy.md` | IELTS Part 3 | 观点类问题展开框架：观点 → 原因 → 例子 → 对比/让步；如何避免一句话结束 | 自建 | P0 |
| 6 | `knowledge/ielts/topic-vocab.md` | 雅思通用 | 高频话题词伙：education、work、technology、environment、city life、travel、friends & family（每话题 10–15 个自然搭配，带例句） | 自建 | P1 |
| 7 | `knowledge/toefl/speaking-2026-format.md` | TOEFL 2026 | Listen and Repeat + Take an Interview；共 11 项、约 8 分钟；每句只听一次、8–12 秒复现；每问 45 秒；raw 0–55、band 1–6；**明确写"旧 Task 1–4 已不适用"** | ETS 官方 Speaking 页 + Test Overview PDF | P0 |
| 8 | `knowledge/toefl/listen-and-repeat-rubric.md` | TOEFL L&R | 官方 0–5 分描述 + 评分关注点（准确复现、完整度、可理解度） | ETS 官方评分说明/Test Overview；找不到原文的条目写 `TODO_VERIFY` | P0 |
| 9 | `knowledge/toefl/take-an-interview-rubric.md` | TOEFL Interview | 官方 0–5 分描述 + 关注点（切题展开、语速与会话流畅、可理解度/节奏/语调、词汇语法） | 同上 | P0 |
| 10 | `knowledge/toefl/listen-and-repeat-strategy.md` | TOEFL L&R | 怎么听意群、抓主干（谁+做什么+什么结果）、影子跟读、复现时宁可少一个修饰词也别改结构 | 自建 | P0 |
| 11 | `knowledge/toefl/interview-strategy.md` | TOEFL Interview | 45 秒结构：直接回答 → 理由 1 + 细节 → 理由 2 或例子 → 收尾；没听清/没思路时怎么争取时间 | 自建 | P0 |
| 12 | `knowledge/shared/common-errors.md` | 通用 | 中国学生高频语法/用词问题：时态不一致、第三人称单数、冠词、单复数、介词搭配、中式表达；每条给"错句 → 对句 → 原因" | 自建 | P0 |
| 13 | `knowledge/shared/coaching-playbook.md` | 通用 | **教学法核心**：每个维度从 band X 到 band X+1 具体要做什么；如何把"问题"变成"下一次可练的动作"；常用复练题型（如"用 45 秒重答，必须加入一个原因和一个例子"） | 自建（这是 RAG 最该被引用的文档） | P0 |
| 14 | `knowledge/shared/sample-answers.md` | 通用 | 自己写的 6.5–7 分示例回答 3–5 篇，每篇标注"好在哪里、还能怎么改" | 自建（**不要抄培训机构的范文**） | P1 |

**不要放进知识库的**：网上爬的"机经/真题回忆"、培训机构的付费讲义、来源不明的口语模板、旧托福 Task 1–4 的评分标准（只能进只读归档，不能混入现行题库）。

### 4.3 去哪里找官方资料？

PRD §18 已经给了权威清单，直接照这个来：

| 资料 | 地址 | 拿什么 | 注意 |
|---|---|---|---|
| ETS：TOEFL iBT Speaking 介绍 | https://www.ets.org/toefl/test-takers/ibt/about/content/speaking.html | 现行题型、任务顺序、题量 | 官方页面 |
| ETS：Updated TOEFL iBT Test Overview（PDF） | https://www.eu.ets.org/pdfs/toefl/toefl-ibt-test-overview.pdf | 题型、计时、0–5 rubric、raw 0–55、band 1–6 | **核对 2026 新题型的第一依据** |
| ETS：理解分数 | https://www.ets.org/toefl/test-takers/ibt/scores/understand-scores.html | 新分制说明、旧分对照 | 用于免责声明与展示口径 |
| IELTS：Speaking 考试格式 | https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-speaking | Part 1/2/3 时长与流程 | 官方页面 |
| IELTS：Speaking Band Descriptors（PDF） | https://ielts.org/cdn/ielts-downloadable-assets/ielts-guidance-and-support/ielts-guides/ielts-speaking-band-descriptors.pdf | 四维 0–9 官方描述 | **rubric 快照的唯一依据** |
| 免费练习题 | ETS 官网 Prepare → Free Practice / TestReady；ielts.org 与 British Council Take IELTS 官网的 Sample Questions | 口语样题、Part 2 话题卡、托福样题 | 只用官方免费样题，或自己改编 |

**版权怎么处理**（PRD §14.3、§4.2 要求记录 source 和 license）：官方 PDF 是受版权保护的。课程试点里，正确做法是——把 PDF 下载到本地 `knowledge/_raw/`（不提交到公开仓库），由你/AI **提炼成自己的话 + 少量原文短句引用**，每篇文档 front-matter 写清 `source_url` 和 `license: "ETS/IELTS official public document — quoted briefly for non-commercial coursework; not redistributed"`；自建文档写 `license: "self-authored, CC BY-NC 4.0"`。不要把整份官方 PDF 塞进向量库，更不要公开转载。

### 4.4 文档模板（每篇 `.md` 开头必须有的 front-matter）

```markdown
---
title: IELTS Speaking Part 2 答题策略
source_url: https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-speaking
license: self-authored, CC BY-NC 4.0
exam: ielts            # ielts | toefl | null(通用)
task_type: ielts_part_2  # 通用文档写 null
rubric_version: ielts_speaking_v1
effective_from: 2026-12-15
---

# IELTS Speaking Part 2 答题策略

## 1. 任务要求（官方口径）
- 准备 1 分钟，独白 1–2 分钟（来源：官方格式页）。

## 2. 1 分钟准备怎么做
...
```

写作要求：**按标题分小节，每个小节能独立成块**；每节 150–400 字；评分描述按"维度 + band"整行保存，不要机械切断；提到官方规则时必须能在官方文档找到出处。

### 4.5 入库：让知识库能被检索

**流程**（对应 PRD §7.3）：解析 front-matter → 按标题分块（400–700 tokens、重叠 80）→ 调 BGE-M3 生成 1024 维向量 → 算 checksum / content_hash → 幂等写入 `knowledge_documents` / `knowledge_chunks` → 维度不符立即终止 → 抽样检查。

对 **DeepSeek** 说：

```text
请阅读 @PRD.md 第 7.2~7.4、9.2、12.1 节。创建两个脚本：
1) scripts/ingest_knowledge.py：
   - 扫描 knowledge/ 下所有 .md（跳过 _raw/ 和 _templates/），解析 front-matter（title、source_url、license、exam、task_type、rubric_version、effective_from）；
   - 按 Markdown 标题分块，每块约 400–700 tokens、相邻重叠约 80 tokens，绝不把"维度+band"的评分描述拆开；
   - 复用 spikes/embedding_test.py 的方式调用 BAAI/bge-m3，得到 1024 维向量，维度不等于 1024 立即报错退出；
   - 计算文档 checksum 和 chunk 的 content_hash，幂等写入 knowledge_documents / knowledge_chunks：相同 checksum 跳过；内容变了则新建文档版本，不物理覆盖旧记录；
   - 最后打印：扫描文档数、写入 chunk 数、跳过重复数。
2) scripts/query_knowledge.py：接受命令行参数 --exam --task --q，调用 public.match_knowledge_chunks 返回前 6 条，打印 document_title、score、source_url 和前 80 字内容。
写完后告诉我先放哪两篇文档试跑、怎么运行、成功时应该看到什么。
```

**验收**：先只放第 1、7 两篇文档试跑 → 在 Table Editor 看 `knowledge_documents` 有 2 行、`knowledge_chunks` 有若干行 → 运行：
`uv run python scripts/query_knowledge.py --exam ielts --task ielts_part_2 --q "Part 2 如何展开到两分钟"`，应返回 Part 2 策略片段且带来源。再跑一次入库脚本，应全部"跳过重复"（幂等）。

### 4.6 把检索接进评分流水线（M2 会用）

```text
用户转写 + 客观指标 → 生成检索 query（如"雅思 Part 2 fluency_coherence 如何提升 展开 例子"）
→ match_knowledge_chunks 返回 Top 6（带 chunk_id、内容、来源、rubric_version）
→ 只把 {id, content, source_url, rubric_version} 塞进 DeepSeek prompt
→ 要求 improvements[].citation_ids 只能从这些 id 里选
→ 后端校验 citation_ids ⊆ 本次检索集合，evidence 必须是转写的连续子串，否则不展示该条
```

### 4.7 怎么问 AI 帮你建知识库（四条现成提问）

**提问 A（Kimi，先规划，不改文件）**：

```text
请阅读 @PRD.md 第 6、7、18 节。为 AISpeak 设计知识库方案并写入 docs/knowledge-plan.md：
1) 列出 P0 必须的文档清单（文件路径、exam、task_type、要写什么、来源 URL）；
2) 给每篇文档的 front-matter 模板；
3) 明确哪些内容必须逐字来自官方原文、哪些可以由你起草；
4) 列出你记忆里不确定、需要我对照官方 PDF 核对的口径（特别是 2026 托福口语题型和分制）。
不要编造官方描述，不确定的写 TODO_VERIFY。写完后用 10 行以内向我汇报。
```

**提问 B（Kimi，核对并提取官方评分标准）**：先把官方 PDF 下载到 `knowledge/_raw/`，在 Qoder 里 `@` 引用它（或把关键段落贴进对话）：

```text
请逐条对照 @knowledge/_raw/ielts-speaking-band-descriptors.pdf 提取 IELTS Speaking 四个维度 band 0–9 的描述，写入 knowledge/ielts/speaking-band-descriptors.md：
- 每个维度一个二级标题，每个 band 一条记录，格式：band 数字 | 英文原句（≤40 词，保持官方措辞）| 中文解释 | 典型表现；
- 必须保留"维度+band"完整成行，不要改写官方措辞；
- 文件头 front-matter 写 source_url 和 license；
- 找不到或看不清的条目写 TODO_VERIFY，不要凭记忆补。
写完后随机抽 5 条把原文和你的提取并排给我核对。
```

**提问 C（DeepSeek，批量起草自建教学文档）**：

```text
请按 knowledge/_templates/doc.md 的 front-matter 模板，为 knowledge/ielts/part2-strategy.md 写一篇 1200 字左右的教学文档，读者是雅思 5.5–6.5 分的考生：
- 内容：任务要求（只引用官方口径，标注来源）→ 1 分钟准备提纲法 → 2 分钟故事线结构（开头/经过/转折/感受）→ 卡壳时的 3 个续说技巧 → 3 个常见错误 → 2 个可立刻做的练习；
- 每个二级标题下 150–400 字，能独立成块；
- 不要编造官方规则，不要写"保分""必过"之类承诺；
- 写完后列出你引用了哪些官方事实，方便我核对。
```

**提问 D（Kimi，审查知识库）**：

```text
请审查 knowledge/ 下所有文档（先读 docs/knowledge-plan.md），输出问题清单：
1) 与官方口径冲突的地方（尤其托福 2026 题型、分制、时长）；
2) 缺少 source_url / license / rubric_version 的文档；
3) 整段复制官方 PDF、可能有版权风险的段落；
4) 不能独立成块、被切断的评分描述；
5) 空泛无教学价值的"正确的废话"。
每条给出文件路径和小节名，并给出修改建议。先不要改文件，等我确认。
```

---

## 5. 板块三：M2 离线闭环（第 3–4 周，项目的核心价值）

目标：不接实时语音，先把 **"选真题 → 设备检测 → 录音 → 上传 → 异步分析 → 报告 → 针对复练"** 跑通。这一章做完，你的项目就已经能演示了。

```text
浏览器（Vue）                         FastAPI                      Worker（arq）             外部
设备检测/录音 MediaRecorder  ──→  POST upload-url ──→ Supabase Storage（私有）
                              ──→  POST submit（事务+建 job）──→ Redis 队列 ──→ 抢占 job
                                                                  ├─ 下载录音 + ffprobe 质检
                                                                  ├─ 转写（MOSS 最终转写 / ASR 适配器）
                                                                  ├─ 客观指标（时长/词数/WPM/停顿）
                                                                  ├─ 读 rubric 快照 + RAG 检索 Top6
                                                                  ├─ 调 DeepSeek 生成 JSON 候选
                                                                  ├─ 校验证据/引用/分数 → 写 reports
                                                                  └─ usage_events + 状态 completed
报告页  ←── 轮询 GET /sessions/{id}（2s 起，最高 10s）←── Postgres
```

### 5.1 会话、上传、提交 API（DeepSeek 写）

```text
请严格按 @docs/api-contract.md 和 @PRD.md 第 10.1、10.2、12.2 节，实现 P0 离线闭环所需的后端接口（先不做 realtime）：
- POST /api/v1/sessions（Idempotency-Key 必填，服务端读取题目规则生成 rules_snapshot，不信任前端传的秒数）
- GET /api/v1/sessions/{id}
- POST /api/v1/responses/{id}/upload-url（按 PRD 12.4，服务端生成路径 {user_id}/{session_id}/{response_id}.{ext}，用 secret key 调 Supabase create_signed_upload_url）
- POST /api/v1/responses/{id}/submit（按 PRD 12.2 的事务：校验归属与状态 → 写 submitted + processing + 唯一 analysis_jobs → 入队 → 返回 202）
- GET /api/v1/reports、GET /api/v1/reports/{id}
- POST /api/v1/sessions/{id}/retry-analysis、POST /api/v1/sessions/{id}/retry
- DELETE /api/v1/recordings/{id}、GET/PATCH /api/v1/me
要求：每个查询都带 user_id 归属条件；错误统一用 PRD 10.1 的 problem+json 和固定 code；submit 幂等（同一 Idempotency-Key 重试返回同一结果）。每完成一个接口在 backend/tests/ 补一个最小测试。完成后告诉我怎么用 /docs 页面或 curl 手动验证。
```

**验收**：`/docs` 里能看到这些接口；用测试账号拿到的 JWT 能创建 session；重复 submit 不会建第二个 job。

### 5.2 异步 worker 与转写（DeepSeek 写）

先确认 Redis 能连（Docker Desktop 启动后 `docker run -d --name aispeak-redis -p 6379:6379 redis:7`，或换成你的 Upstash 地址）。然后：

```text
请按 @PRD.md 第 8.3、12.2、12.3 节实现异步分析 worker：
- 用 arq + Redis，backend/app/workers/analysis.py，WorkerSettings 包含 analyze_session 和 reconcile_queued_jobs（每 30 秒补偿"数据库 queued 但没进 Redis"的任务）
- worker 流程：条件更新抢占 job → 用 secret key 下载私有录音 → 用 ffprobe 检查真实编码/时长/音量（ffprobe 不存在时给出清晰报错）→ 取得最终转写 → 算客观指标（duration_ms、word_count、wpm）→ 读 rubric 快照 → RAG 检索 → 调 DeepSeek → 校验 → 写 reports/usage_events/状态 completed → 标 job succeeded
- 转写做成适配器接口，先实现 MockTranscriptAdapter（同目录下找同名 .txt，方便联调），再实现 FasterWhisperAsrAdapter：用本地 faster-whisper 把离线录音转成英文文本，保存原始转写，不做语法纠正；如果本机性能不足，保留适配器接口并列出可选的独立 ASR 服务，绝不要让 DeepSeek 聊天模型直接"听"音频
- 只有 429/5xx/网络错误才重试，4xx 直接失败；重试带指数退避 + jitter；超过 max_attempts 进 dead
写完后告诉我：backend/.env 还要加什么变量、怎么启动 worker（uv run arq app.workers.analysis.WorkerSettings）、怎么确认 worker 连上 Redis、怎么手动触发一次分析并看日志。
```

> 说明：PRD 优先用 MOSS 的最终转写；离线闭环阶段还没有实时会话，所以必须使用"独立 ASR 适配器"。初学者可先用本地 `faster-whisper` 小模型（CPU 也能跑，但首次下载较大），或另行选择有英文转写能力的 ASR 服务。DeepSeek V4.1 Flash 在本项目中只负责文本分析，不能假定它提供语音转写。

### 5.3 DeepSeek 评分与校验（DeepSeek 写，Kimi 审）

```text
请按 @PRD.md 第 6.3~6.5、11.5、12.3 节实现评分核心（backend/app/services/scoring.py 和 app/integrations/deepseek.py）：
1) 用 PRD 11.5 的 Pydantic 模型 AnalysisCandidate / Improvement（extra="forbid"）；
2) 调 DeepSeek：model=deepseek-flash，response_format json_object，extra_body={"thinking":{"type":"disabled"}}，temperature=0，max_tokens=4000；保存返回的 model 和 token usage；
3) 校验：evidence 必须是最终转写的连续子串（空白归一化后比较）；citation_ids 必须是本次检索到的 chunk id 的子集；校验失败最多"带着错误原因修复重试" 1 次，仍失败抛可重试错误，绝不"修一修继续展示"；
4) 服务端计算：IELTS 四维齐全才计算 practice_estimate（half-up 到 0.5）；TOEFL 只输出 raw_score_estimate 0..5，section_band_estimate 一律 null；模型给的 section_band_estimate 直接丢弃；
5) 写 backend/tests/unit/test_scoring.py：至少覆盖 evidence 不存在、citation 不存在、IELTS 四舍五入、TOEFL 不产出 band、thinking 关闭参数。
完成后告诉我怎么跑 pytest，以及每条测试在保护什么。
```

**验收**：`uv run pytest` 全绿；用一份假转写走一次 worker，`reports` 表出现一行、`practice_sessions.status=completed`、`usage_events` 有 DeepSeek 用量。

### 5.4 前端：设备检测 + 练习页 + 分析页 + 报告页（DeepSeek 写）

```text
请按 @PRD.md 第 5 节页面契约、第 4.3 节 EX-1/EX-2、第 13.2 节，实现前端最小离线流程（先不做实时语音）：
1) /device-check：检测浏览器、HTTPS/localhost、麦克风权限（getUserMedia）、输入音量条、5 秒试录并回放；失败给出具体修复提示，不进入正式计时；
2) /questions：从 GET /questions 拉取题目，支持 exam/task 筛选；
3) /practice/:sessionId：显示题目与规则说明，准备倒计时、作答倒计时、超时自动停止；用 MediaRecorder 录音（保留浏览器实际 MIME），停止后按 PRD 13.2 调 uploadAndSubmit，然后跳到分析页；
4) 分析页：每 2 秒轮询 GET /sessions/{id}，最高 10 秒退避；显示真实状态（submitted/processing/completed/failed），提示可离开页面；failed 给"重试分析"按钮；
5) /report/:reportId：首屏只突出 1 个亮点 + 最多 3 个改进点（原话证据、问题、建议、改写、下一次练习）+ "开始针对复练"按钮 + 免责声明"AI 练习反馈，非官方成绩"；发音维度显示"未评估"；
不要用 v-html 渲染模型文本。完成后告诉我怎么本地联调（前端 5173、后端 8000、CORS 怎么配），以及我需要准备哪些环境变量。
```

**验收（你亲手走一遍）**：注册新账号 → 设备检测通过 → 选 IELTS Part 2（strict）→ 录 40 秒 → 停止上传 → 分析页看到状态变化 → 报告页有证据、有改写、有引用 → 点"开始针对复练"生成新会话，旧报告还在。

### 5.5 历史、对比与反馈（DeepSeek 写）

```text
请实现报告与复练的剩余部分（@PRD.md 4.4 RPT-1~RPT-8、10.1）：
- 报告页展示 citations（来自本次检索的文档标题与来源）、unassessed_dimensions 显示"发音未评估"、免责声明常驻；
- 报告底部 1–5 分反馈 + 可选文本，写入 report_feedback 表；
- POST /sessions/{id}/retry：创建新 session，写 retry_of_session_id，默认带入 priority=1 的维度；
- /history：历史报告列表；对比页展示同题型、同维度的前后变化，样本不足时明确提示"不足以判断趋势"，不夸大提升；
- 写完后告诉我改了哪些文件，以及怎么验证"复练不覆盖旧报告"。
```

### 5.6 让 Kimi 做一次阶段审查

```text
请以严格代码审查者身份，阅读 @PRD.md 第 3.2、4.3、4.4、6.4、6.5、8.3、10.1 节和当前 git diff，按以下维度审查 M2 离线闭环：
1) 是否违反 PRD 硬约束（逐条列条款号）：状态机、幂等、证据必须是转写连续子串、引用必须来自本次检索、单题不输出 section band、不从文本推断音素分、错误不"修一修继续展示"；
2) 安全：密钥是否只在后端、每个查询是否带 user_id、日志是否脱敏；
3) 初学者最容易误解或后续会踩坑的地方。
输出"必须改 / 建议改 / 可以不改"三档，每条给文件路径和行号。先不要改代码，等我确认后让 DeepSeek 按清单修改。
```

**M2 退出条件**：主链路真实跑通一次；pytest 全绿；Kimi 审查的"必须改"全部清零；`docs/progress.md` 已更新；git commit。

---

## 6. 板块四：M3 实时语音（第 5 周，最难，放最后加）

### 6.1 先理解三件事

1. **为什么必须后端代理**：MOSS 的 API Key 要放在 WebSocket 握手请求头 `Authorization` 里，浏览器的 WebSocket API 不能自定义请求头——所以必须 FastAPI 在后端连 MOSS，浏览器只连你的后端。
2. **为什么要一次性 ticket**：浏览器连你的 WebSocket 时不能把长期登录 JWT 放 URL（会进日志）。所以先 `POST /sessions/{id}/realtime-ticket` 拿一个 30 秒有效、只能用一次的随机 ticket，再用它连 `/ws/realtime/{session_id}?ticket=...`。
3. **音频格式**：上行 16 kHz 单声道 S16LE PCM（20ms 一帧 = 640 字节）；下行 48 kHz 单声道 PCM。浏览器麦克风通常是 44.1/48 kHz，所以要用 AudioWorklet 重采样。播放时每段二进制音频要跟最近的 `response.audio.context`（含 run_id / turn_id / chunk_id）配对，按实际播放进度回执；用户打断时收到 `response.audio.stop` 立刻清空该轮待播队列并回 `playback.stopped`。

### 6.2 后端：ticket + MOSS 代理（DeepSeek 写，Kimi 审）

```text
请按 @PRD.md 第 10.3、11.3、11.4 节实现实时语音后端：
1) app/core/realtime_tickets.py：按 PRD 11.3，ticket 是 32 字节随机串，Redis 存 SHA-256 摘要，30 秒过期，GETDEL 原子消费，值绑定 user_id:session_id；
2) POST /api/v1/sessions/{id}/realtime-ticket：校验 JWT、会话归属、状态、额度、每用户并发上限（1 条）；
3) WebSocket /ws/realtime/{session_id}?ticket=...：accept 之前先消费 ticket，失败关 4401/4404；
4) app/integrations/moss_live.py：按 PRD 11.4 用 websockets 连 MOSS（Authorization 只在握手头）；attach_session → session.update（按题型设置英文考官 persona，如雅思 Part 1/2/3 用不同 examiner_prompt）→ 等 session.updated 并检查 data.error → mic_state；双向转发二进制音频和白名单 JSON action（只允许 playback.*、session.close、ping）；
5) on_event：保存 provider_session_id、input/output transcript 的 updated/done/revised 到 turns 表、response.audio.stop/interrupted 记录事件、session.closed 保存 usage；
6) 任何日志都不记录 API Key、ticket、完整音频。
先给我一个 30 行以内的时序说明，我确认后再写代码。写完后告诉我怎么用两个测试账号验证 ticket 只能用一次、且 A 用户拿不到 B 用户的会话。
```

### 6.3 前端：PCM 采集、播放、字幕、打断（DeepSeek 写）

```text
请按 @PRD.md 第 13.3、13.4 节实现前端实时语音：
1) frontend/public/audio/pcm-capture.worklet.js 与 src/audio/startCapture.ts：16k 单声道 20ms PCM 上行；同时用 MediaRecorder 并行保存一份可回放录音（保留真实 MIME）；
2) src/audio/PcmPlayer.ts：48k 下行播放、按 response.audio.context 配对、播完回执 playback.chunk.completed / playback.completed、收到 response.audio.stop 立即清空对应队列并回 playback.stopped；
3) 练习页接入：状态机 preparing / listening / speaking / uploading / reconnecting / interrupted；字幕 updated 覆盖显示、revised 更新原 turn；
4) 实时连接失败自动重连最多 3 次（复用 provider_session_id，不可恢复时新建并提示），仍失败则切到"录音后上传分析"并明确提示当前不再实时追问；
5) strict 模式禁止暂停/重录；雅思 Part 2 独白、托福 Listen and Repeat 作答中不得插入 AI 追问；guided 模式才允许追问；
6) 所有音频按钮有文字标签、可键盘操作；断线时不能继续显示"正在正常评分"。
写完后告诉我怎么在 Chrome 测试（必须 localhost 或 https）、怎么用耳机避免回声、我该说什么来验证打断。
```

**联调建议**：不要直接改正式练习页。先做一个独立的 `spikes/realtime_demo.vue`（或临时路由 `/realtime-demo`），只放"开始/结束"两个按钮 + 字幕 + 播放，把音频链路调通，再合并进练习页。

### 6.4 M3 验收清单（照 PRD 官方"验证接入"）

- [ ] 说一句话 → 看到用户字幕 → 听到 AI 回复
- [ ] AI 说话时插话 → 旧回复立即停止播放 → AI 回应新输入
- [ ] 正常播完一轮 → 已发送播放回执 → 收到 `output.transcript.done` 与 `response.ended(status=completed)`
- [ ] 关闭会话 → 麦克风、播放器都停止；`session.closed` 的 usage 写进 `usage_events`
- [ ] 刷新/断网重连：最多 3 次；失败自动降级为录音上传分析
- [ ] 两用户交叉访问：拿别人的 session_id 申请 ticket 返回 404/403
- [ ] strict 模式下刷新页面 → 会话标记 interrupted，不能暂停/重录

> 如果 M3 卡住超过一周：回到 PRD §2.5 的降级路径——"实时连接失败：切换录音后上传分析"。你的离线闭环已经是完整可用的产品，实时语音是加分项，不是演示的前提。

---

## 7. 板块五：M4 质量、成本与埋点（第 6 周）

### 7.1 检索与引用质量

```text
请按 @PRD.md 第 6.7、7.4、15.2 节帮我做质量与成本的最小实现：
1) scripts/eval_retrieval.py：读取 data/retrieval_gold.json（每条含 question、exam、task_type、expected_doc_titles），调用检索函数计算 Recall@5 和 MRR，打印未命中的问题；
2) 报告引用检查：统计 citation_ids 不在本次检索集合中的次数（应为 0），并加进 pytest；
3) scripts/cost_report.py：按 usage_events 汇总各 provider 的用量、估算成本、单次完整闭环平均成本；
4) 埋点：新增 analytics_events 表（migration 0004），按 PRD 15.2 记录事件名和公共属性，绝不发送原始音频、完整转写、邮箱；
5) 额度：按 PRD 1.5，免费用户每月 3 次完整分析 + 2 次各 5 分钟实时体验，超额返回 RATE_LIMITED，不静默扣费。
写完后告诉我怎么运行、金标集怎么填、看到什么数字算达标（Recall@5 ≥ 90%，无依据引用率 = 0）。
```

金标集先写 30 条就够自测：每个任务族 5–6 条真实用户会问的问题（中英文混合），标注应该命中的文档标题。

### 7.2 评分校准：诚实比数字重要

PRD §6.7 要求每个考试至少 200 份匿名授权样本、两名合格人工评分者——**你一个人、业余时间基本做不到**。PRD 给的出路是第 5 条："未达门槛仍可上线文本反馈与训练建议，但必须隐藏营销性估分承诺。"

所以你的做法：用 20–30 条自己/同学录音做小样本校准，只用于检查"模型有没有明显离谱"，并在报告页和演示时明确说"这是 AI 练习估计，不是官方分数"。**不要**在 PPT 或宣传里写"预测雅思 7 分"。让 DeepSeek 生成校准表模板：

```text
请按 @PRD.md 第 6.7 节生成 docs/calibration_template.csv（列：sample_id、exam、task_type、transcript、human_rater1、human_rater2、adjudicated、model_estimate、notes）和 scripts/calibration_metrics.py：读取填好的 CSV，按任务族计算 MAE、±0.5 内一致率、Spearman 和系统偏差，并按口音/性别/设备/水平分组输出。先告诉我：没有 200 份样本时，PRD 要求我隐藏什么、报告页应该怎么写。
```

---

## 8. 板块六：M5 硬化与试点（第 7–8 周）

### 8.1 部署与安全清单

```text
请按 @PRD.md 第 14.1~14.6、15.3 节为试点部署做准备（只做配置和文档，不改业务代码）：
1) backend/Dockerfile（python:3.11-slim，安装 ffmpeg）、根目录 docker-compose.yml（api、worker、redis 三个服务；api 与 worker 分进程）；
2) docs/deploy.md：前端静态托管步骤；API/worker 部署到支持 WebSocket 长连接的容器平台（不要用短生命周期 Serverless 跑 WS）；需要配置的全部环境变量；CORS 只列真实前端域名；健康检查地址；
3) docs/security-checklist.md：两用户交叉访问测试步骤、RLS 验证 SQL、日志脱敏检查（Authorization/ticket/signed URL）、.env 与 secret 扫描、超大文件与伪造 MIME 测试；
4) docs/privacy-policy-draft.md：录音默认保留 30 天、可提前删除；第三方处理者（MOSS、DeepSeek、Supabase、硅基流动）；用户如何导出文本、删除录音、删除账号；
5) docs/pilot-checklist.md：按 PRD 15.3 的发布门槛逐条打勾，并标注哪些项你当前做不到（例如 50 并发压测、200 份校准）。
写完后给我一份"上线前逐项打勾"的清单。
```

**部署的现实建议**：前端用 Vercel / Netlify / Cloudflare Pages 静态托管；后端 API + worker 用一个支持长连接的容器平台（Railway、Render、Fly.io 或阿里云/腾讯云轻量容器，选你付得起的）；Redis 用 Upstash；Supabase 继续用你现在的项目（PRD 建议开发/生产分开，课程试点可以先用同一个，但演示前不要乱改表）。上线后把 `VITE_API_URL` 改成 https 域名，Supabase 的 CORS/重定向地址加上你的前端域名。

### 8.2 试点前最后一遍端到端验收

对 **Kimi** 说：

```text
请阅读 @PRD.md 第 15.1、15.3 节和 @docs/pilot-checklist.md，为我生成一份"人工验收脚本"（docs/e2e-walkthrough.md），按顺序列出我要在真实浏览器里做的每一步和预期结果：
1) 注册 → 验证邮箱 → 登录；
2) 设备检测（含拒绝麦克风的情况）；
3) IELTS Part 2 strict → 上传 → 报告 → 复练对比；
4) TOEFL Take an Interview guided（如果实时已做：打断 → 重连 → 报告；没做：降级路径）；
5) 第二个账号尝试访问第一个账号的报告/录音（必须失败）；
6) 删除录音后签名 URL 失效；
7) 分析失败后一键重新入队且不重复扣额度。
每一步写清"点什么、看什么、不对时记录什么"。不要改代码。
```

---

## 9. 附录

### 9.1 时间表：完整版 vs 最小演示版

| 周 | 完整版（10–14 周业余） | 最小演示版（4–6 周） |
|---|---|---|
| 第 1 周 | 准备 + M0 四条验证 | 同左 |
| 第 2 周 | M1 数据库/骨架/登录 | M1 数据库 + 登录 + 题库（每类 2 套） |
| 第 3 周 | M1 题库 + 知识库入库 | 知识库 P0 文档 + 入库 |
| 第 4 周 | M2 接口 + worker + 转写 | M2 评分 + 报告页，跑通主链路 |
| 第 5 周 | M2 前端练习/报告/复练 + 审查 | 复练对比 + 部署上线 + 演示 |
| 第 6 周 | M3 ticket + MOSS 代理 | （可选）加实时语音 |
| 第 7 周 | M3 前端 PCM/打断/降级 | — |
| 第 8 周 | M4 检索金标 + 成本 + 额度 | — |
| 第 9–10 周 | M5 安全/部署/隐私 | — |
| 第 11–12 周 | 小范围试点 + 修问题 | — |

### 9.2 常见报错速查

| 现象 | 最可能原因 | 你该做什么 |
|---|---|---|
| Qoder 模型设置里没有"自定义 OpenAI 兼容接口" | 版本旧 / 基础版不支持 | 更新 Qoder；或装 Roo Code 插件填同样的 Base URL / Key / Model |
| Kimi 401 / 402 / 余额不足 | Key 错、没充值 | platform.moonshot.cn 核对 Key；最低充 10 元 |
| DeepSeek 404 model not found | 模型名写成 `DeepSeek-V4.1-Flash` 等显示名 | 模型 ID 必须是小写 `deepseek-flash` |
| `schema "extensions" does not exist` | 先建扩展没建 schema | SQL Editor 先执行 `create schema if not exists extensions;` |
| asyncpg 连接 Supabase 失败 | 用了 Direct（IPv6）或事务池 + 预编译语句 | 改用 Session pooler（端口 5432）；必要时连接参数加 `statement_cache_size=0` |
| `DATABASE_URL` 认证失败 | 密码没替换或特殊字符没 URL 编码 | 重置数据库密码；密码里 `@ : # / ?` 用百分号编码 |
| 前端 401 / CORS 报错 | `VITE_API_URL` 不对、CORS_ORIGINS 没列 5173 | 后端 `.env` 的 `CORS_ORIGINS=["http://localhost:5173"]`；前端 `VITE_API_URL=http://127.0.0.1:8000` |
| 注册后不能登录 | 开了邮箱确认 | 开发期关 Confirm email；上线前打开并验证真实邮箱 |
| worker 报 ffprobe not found | 没装 ffmpeg | `winget install Gyan.FFmpeg` 后重开终端；Docker 镜像里 `apt-get install -y ffmpeg` |
| worker 一直 queued | Redis 没起 / worker 没启动 / 地址不对 | `docker ps` 看 Redis；确认 `uv run arq ...` 在另一个终端运行 |
| MOSS 握手 401 | Key 没放对 / 复制多了空格 | 只在握手头 `Authorization: Bearer <key>`，不要放 URL 查询参数 |
| MOSS 连上但没声音 | 麦克风 PCM 格式不对 / 没发静音帧 | 确认 16k 单声道 S16LE 无文件头、20ms 640 字节、按实时速度发 |
| 浏览器听不到 AI 声音 | AudioContext 没被用户点击解锁 / 没按 context 配对 | 先点"开始"再创建/恢复 AudioContext；检查 `response.audio.context` |
| 向量入库报维度不对 | 换过 embedding 模型或模型名写错 | 全库统一 `BAAI/bge-m3`、1024 维；维度不符立即停止，不要 ALTER 凑合 |
| 报告里 evidence 校验失败 | 模型改写了原话 / 转写修订过 | 这是校验在起作用：让模型重试 1 次，仍失败就重跑任务，不要放宽校验 |

### 9.3 每天开工/收工固定话术

**开工**（新开对话先做这两件事）：

```text
请先阅读 @PRD.md 和 @docs/progress.md，用 5 行以内告诉我：项目现在到哪一步、上次做到哪、今天建议做的下一件事是什么。先不要改任何文件。
```

**收工**：

```text
今天完成了：【…】。请把"做了什么、改了哪些文件、怎么运行、怎么验证、遗留问题、下一步"追加到 docs/progress.md，然后运行 git status，并给我一条建议的 git commit 信息。不要顺手改其他代码。
```

### 9.4 官方链接与学习资料

- ETS TOEFL Speaking：https://www.ets.org/toefl/test-takers/ibt/about/content/speaking.html
- ETS TOEFL iBT Test Overview（PDF）：https://www.eu.ets.org/pdfs/toefl/toefl-ibt-test-overview.pdf
- ETS 分数说明：https://www.ets.org/toefl/test-takers/ibt/scores/understand-scores.html
- IELTS Speaking 格式：https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-speaking
- IELTS Speaking Band Descriptors（PDF）：https://ielts.org/cdn/ielts-downloadable-assets/ielts-guidance-and-support/ielts-guides/ielts-speaking-band-descriptors.pdf
- MOSS-Live 接入：https://platform.moss.cn/docs/scenarios/moss-live ；协议参考：https://platform.moss.cn/docs/reference/moss-live ；Key：https://platform.moss.cn/app/api-keys/
- DeepSeek 模型与价格：https://api-docs.deepseek.com/quick_start/pricing/ ；思考模式：https://api-docs.deepseek.com/guides/thinking_mode/ ；JSON Output：https://api-docs.deepseek.com/guides/json_mode/
- Kimi 开放平台：https://platform.moonshot.cn/ （模型 `kimi-k3.1-pro`，Base URL `https://api.moonshot.cn/v1`）
- 硅基流动（BGE-M3）：https://cloud.siliconflow.cn/ （Base URL `https://api.siliconflow.cn/v1`）
- Supabase：JWKS https://supabase.com/docs/guides/auth/jwts ；Storage 权限 https://supabase.com/docs/guides/storage/security/access-control ；向量列 https://supabase.com/docs/guides/ai/vector-columns

### 9.5 术语速查（看不懂 AI 回答时回来查）

| 术语 | 一句话解释 |
|---|---|
| RAG | 检索增强生成：先从你的知识库找相关片段，再让模型基于片段回答/评分 |
| Embedding | 把文字变成一串数字（向量）；意思相近的文字向量也相近，用来做语义检索 |
| 分块（chunk） | 把长文档切成 400–700 token 的小段，方便检索和引用 |
| pgvector | Supabase Postgres 的向量插件，用来存 Embedding 并做相似度检索 |
| RLS | 行级安全：数据库按用户隔离数据，A 用户读不到 B 用户的行 |
| JWT / JWKS | 登录令牌 / 验证令牌签名的公钥集合 |
| ticket | 一次性、30 秒有效的 WebSocket 入场券，避免把 JWT 放进 URL |
| 幂等（Idempotency-Key） | 同一个请求重试多次，结果和只做一次一样，不会重复建会话/重复扣费 |
| 异步 worker | 后台进程，专门处理耗时的分析任务，接口提交后立刻返回 202 |
| arq | Python 的异步任务队列库，基于 Redis |
| PCM / 采样率 | 未压缩的原始音频数据；16 kHz 上行、48 kHz 下行，S16LE 表示 16 位小端整数 |
| 全双工 | 可以边听边说、随时打断的实时语音对话 |
| rubric | 评分标准（维度 + 分数档描述） |
| section band | 整套口语的最终等级分；PRD 要求单题不得输出它 |
| 校准集 | 一批有人工评分的录音样本，用来检验 AI 评分靠不靠谱 |

---

**最后一句话**：这份 PRD 的工程量对初学者不小，但它的路线是对的——先用 M0 证明四条链路能通，再用 M1/M2 做出"练习 → 有证据的反馈 → 针对复练"的闭环，实时语音和质量硬化都建立在这个闭环之上。每完成一个阶段就停下来运行、演示、提交 git，别等"全部写完"才第一次运行。


