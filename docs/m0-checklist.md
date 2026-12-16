# M0 技术验证清单

**当前状态：通过（2026-12-16）。** 四条外部链路均已各运行一次最小真实样本并取得证据；没有使用 mock 代替外部服务，没有打印或提交密钥、signed-upload token、向量或完整音频。

## 前置准备

- [x] `backend/.env` 与 `frontend/.env` 已由助手从模板创建；真实密钥仍待用户自行填写，模板 URL 不视为已设置。
- [x] Python 3.11、后端依赖和 ffmpeg/ffprobe 已由助手安装并检查；`backend/uv.lock` 已生成。
- [x] Supabase 已通过 SQL/API 启用 `vector`、`pg_trgm`，确认 Email provider 开启和 JWKS 非对称 Signing Keys，创建 `recordings` 私有 bucket（25 MiB、音频 MIME 白名单）。开发环境邮件自动确认关闭，试点前必须恢复真实邮箱验证。
- [x] MOSS 测试音频已由助手用 Windows 英文语音合成并转为 `spikes/input_16k.wav`：13.46 秒、16 kHz、单声道、S16LE。
- [x] Redis 已由助手通过 WSL 便携包在项目外启动；WSL `PONG`、Windows Python Redis 读写与 `GETDEL` 均通过。

安装依赖（已执行，可用作复核）：

```bash
uv sync --project backend
python scripts/check_env.py
```

当前环境检查为全部已设置；模板占位符不会被当作真实配置。Supabase URL 中的 `/rest/v1` 后缀已在本机 `.env` 归一化为项目根地址。

## 四条真实链路

### 1. DeepSeek JSON Output

- [x] 返回合法 JSON，包含至少一条 `improvements`。
- [x] `evidence` 是输入转写的连续子串。
- [x] 已记录实际返回 `model`、输入/输出 token，不记录 API Key。

```bash
uv run --project backend python spikes/deepseek_json_test.py
```

### 2. MOSS-Live 双工

- [x] 收到 `session_attached` → `session.updated`（无 error）。
- [x] 收到真实转写事件，PCM 输出写入 `spikes/output_48k.pcm` 并生成可播放 WAV。
- [x] 收到 `session.closed`，保存 `data.usage`；未收到 usage 不得记为 0。

```bash
uv run --project backend python spikes/moss_smoke.py
ffmpeg -f s16le -ar 48000 -ac 1 -i spikes/output_48k.pcm spikes/output.wav
```

### 3. Supabase / Storage

- [x] JWKS 返回非对称公钥。
- [x] asyncpg 可连接，`vector` 与 `pg_trgm` 均存在。
- [x] `recordings` 为私有 bucket。
- [x] 设置 `M0_RUN_SIGNED_UPLOAD=1` 后成功创建 signed upload grant；token 不打印、不写入日志、不提交。

```bash
uv run --project backend python spikes/supabase_connect_test.py
# 完整 signed-upload grant 验证（PowerShell）
$env:M0_RUN_SIGNED_UPLOAD="1"
uv run --project backend python spikes/supabase_connect_test.py
Remove-Item Env:M0_RUN_SIGNED_UPLOAD
```

### 4. BGE-M3 Embedding

- [x] 英文和中文输入各返回一个向量。
- [x] 两个向量维度均为 1024；不打印向量内容。

```bash
uv run --project backend python spikes/embedding_test.py
```

## 证据记录

| 链路 | 实际结果 | model / usage / 维度 | 日期 | 备注 |
|---|---|---|---|---|
| DeepSeek | 通过 | `deepseek-flash`；输入 225 tokens、输出 183 tokens | 2026-12-16 | JSON 含 1 条 improvement；evidence 为转写连续子串；thinking disabled、temperature=0 |
| MOSS | 通过 | `audio_duration_ms=21592`；`video_duration_ms=0`；`web_search_count=0` | 2026-12-16 | attach/update 无错误；收到多次 input.transcript.updated/done；下行 PCM 184320 字节（约 1.92 秒）；首次本地资源管理错误未联网，修复后一次通过 |
| Supabase | 通过 | JWKS 1 个非对称公钥；vector/pg_trgm 已启用；私有 recordings；signed-upload grant 成功 | 2026-12-16 | Email provider 开启；25 MiB 与 4 种音频 MIME；token 未打印、未上传文件；URL 后缀已规范化 |
| Embedding | 通过 | `BAAI/bge-m3`；`[1024, 1024]` | 2026-12-16 | 英文、中文各一句；未打印向量 |

四条全部勾选并有真实证据后，才进入 M1 的接口冻结和 migration 实施。若 MOSS 不可用，必须先保存失败证据，再按 PRD §2.5 记录“录音后上传分析”的降级决定。
