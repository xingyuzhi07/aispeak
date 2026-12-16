# M0 技术验证清单

**当前状态：未通过。** 本清单只记录真实证据；脚本存在、语法通过或 mock 成功均不算 M0 通过。当前未调用任何付费或外部服务。

## 前置准备

- [ ] 用户已在本机创建 `backend/.env` 与 `frontend/.env`，并填入实际配置（不要把密钥发到对话或提交仓库）。
- [ ] Python 3.11、后端依赖和 ffmpeg/ffprobe 可用；Redis 服务可供后续 worker 使用。
- [ ] Supabase 已启用 `vector`、`pg_trgm`，Auth 使用非对称 Signing Keys，`recordings` 为私有 bucket（25 MiB、音频 MIME 白名单）。
- [ ] MOSS 测试音频已转为 `spikes/input_16k.wav`：16 kHz、单声道、S16LE。

安装依赖（确认 Python 3.11 后）：

```bash
uv sync --project backend
python scripts/check_env.py
```

## 四条真实链路

### 1. DeepSeek JSON Output

- [ ] 返回合法 JSON，包含至少一条 `improvements`。
- [ ] `evidence` 是输入转写的连续子串。
- [ ] 已记录实际返回 `model`、输入/输出 token，不记录 API Key。

```bash
uv run --project backend python spikes/deepseek_json_test.py
```

### 2. MOSS-Live 双工

- [ ] 收到 `session_attached` → `session.updated`（无 error）。
- [ ] 收到真实转写/回复事件，PCM 输出写入 `spikes/output_48k.pcm`。
- [ ] 收到 `session.closed`，保存 `data.usage`；未收到 usage 不得记为 0。

```bash
uv run --project backend python spikes/moss_smoke.py
ffmpeg -f s16le -ar 48000 -ac 1 -i spikes/output_48k.pcm spikes/output.wav
```

### 3. Supabase / Storage

- [ ] JWKS 返回非对称公钥。
- [ ] asyncpg 可连接，`vector` 与 `pg_trgm` 均存在。
- [ ] `recordings` 为私有 bucket。
- [ ] 设置 `M0_RUN_SIGNED_UPLOAD=1` 后成功创建 signed upload grant；token 不打印、不写入日志、不提交。

```bash
uv run --project backend python spikes/supabase_connect_test.py
# 完整 signed-upload grant 验证（PowerShell）
$env:M0_RUN_SIGNED_UPLOAD="1"
uv run --project backend python spikes/supabase_connect_test.py
Remove-Item Env:M0_RUN_SIGNED_UPLOAD
```

### 4. BGE-M3 Embedding

- [ ] 英文和中文输入各返回一个向量。
- [ ] 两个向量维度均为 1024；不打印向量内容。

```bash
uv run --project backend python spikes/embedding_test.py
```

## 证据记录

| 链路 | 实际结果 | model / usage / 维度 | 日期 | 备注 |
|---|---|---|---|---|
| DeepSeek | 未执行 | 待填 | 待填 | 只运行一次最小样本 |
| MOSS | 未执行 | 待填 | 待填 | 只运行一次短录音 |
| Supabase | 未执行 | 待填 | 待填 | 不记录 token |
| Embedding | 未执行 | 待填 | 待填 | 只输入两句最小样本 |

四条全部勾选并有真实证据后，才进入 M1 的接口冻结和 migration 实施。若 MOSS 不可用，必须先保存失败证据，再按 PRD §2.5 记录“录音后上传分析”的降级决定。
