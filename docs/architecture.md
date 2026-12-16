# AISpeak P0 架构与职责边界

## 模块关系

```text
公开 Vue 页面（LandingView / LoginView）
  └─ 本地演示或 Supabase Auth（真实环境按功能切换并明确标识）

学习空间 Vue 页面
  ├─ Questions / DeviceCheck / Practice / Analysis / Report / History / Profile
  ├─ HTTPS JSON → FastAPI REST → Supabase Postgres
  ├─ Signed Upload → 私有 recordings bucket
  └─ WSS PCM ↔ FastAPI Realtime Proxy → MOSS-Live

FastAPI API
  ├─ JWKS 验证 Supabase JWT；所有 repository 查询绑定 user_id
  ├─ Redis：单次 ticket、限流、arq 队列与分布式锁
  └─ Supabase Storage：只由服务端签发指定路径上传凭证

arq Worker
  ├─ 读取私有录音并检查真实格式
  ├─ ASR / MOSS 最终转写 → 客观指标
  ├─ rubric 快照 + BGE-M3 / pgvector RAG
  ├─ DeepSeek JSON 候选 → 证据/引用/分制校验
  └─ 原子写 Report / UsageEvent / Session 状态

展示与本地演示增强（不代替真实后端）
  ├─ AvatarScene：只表示语义状态，不代表真实音频或评分
  ├─ activity store / PracticeHeatmap：当前 localStorage 活动量
  └─ vite-plugin-singlefile：离线 dist/index.html
```

## 数据职责

- `profiles`：目标与偏好；管理员身份只能由受控后端维护。
- `questions` / `question_items`：现行题库、有序子题、计时、授权与 rubric 版本。
- `practice_sessions` / `responses`：练习状态机、规则快照和幂等键。
- `recordings` / `turns`：私有音频元数据与可修订转写。
- `reports` / `analysis_jobs`：经校验的报告与可重试任务。
- `usage_events` / `admin_audit_logs`：用量事实与受控管理审计。
- `knowledge_documents` / `knowledge_chunks`：授权文档、向量、来源与版本。

所有业务表启用 RLS，默认撤销 anon/authenticated 的直接业务 DML；FastAPI secret 仍必须在每个查询中带 owner 条件。Storage 只接受 `{user_id}/{session_id}/{response_id}.{ext}` 路径。

## 当前边界

- Three.js、本地活动计时、收藏、头像和离线包不依赖真实后端，页面必须标识本地演示。
- `practice_daily_activity` 仅是后续生产契约，本阶段不建表，不把 localStorage 活动量宣称为云同步。
- 本文件组只建立基础与健康检查；录音、评分、实时语音按 M2/M3 推进。
- 单题不输出 section band，文本不得推断音素分；未达到 §6.7 不宣称官方估分。
