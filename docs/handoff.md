# AISpeak 一页交接

- 日期：2026-12-18。
- 当前 HEAD：`b4b906e`（`test: 使用专用过期对象验证录音清理`）。本文件与 `full-project-report.md` 属于后续文档提交，最终文档 HEAD 以 `git log -1 --oneline` 为准。
- 分支：`main`；未 push、未公开部署。

## 已完成批次

1. `4498d7b` 零付费两用户/RLS/Storage/ticket/上传/埋点/响应头矩阵。
2. `5c2e126` 三次重连、取消/中断、strict 无追问、播放回执。
3. `7b8f29b` dist 离线深链、五宽度、热力图、Three.js 生命周期、失败路径、备份只读预检。
4. `6002426` 成本/校准模板、30 天清理、Docker 静态前检。
5. `1542c89` 现有 4 套 draft 的 16 个本地 TTS 音频发布，总计 10 套；剩余 40 套只有估算。
6. `c59516c` 多子题逐项 prep/listen/speak/upload。
7. `138da5b` guided 提交前回放重录。
8. `0696a49` 重连前释放旧 PcmPlayer。
9. `6b9e334` 首次练习 deviceReady 路由守卫。
10. `2a1d8de` HistoryView 真实 GET /reports 与演示分区。
11. `fee74a1` 422 RequestValidationError problem+json。
12. `360b3a8` 题库 next_cursor 分页去重。
13. `64e69cb` 一次性账号删除审计与旧 token 失效。
14. `b4b906e` only_recording_id 专用过期对象 Storage/DB 集成清理。

## 最近一次验证

- 后端 `pytest`：**51 passed**。
- 前端 Vitest：**31 passed**；生产构建通过。
- 本机 Edge Playwright：**17 passed**，含 L&R 7 句、Interview 4 问、guided 重录、device guard 和真实 History。
- 两用户/RLS/Storage/取消矩阵通过；真实 `/questions` 返回 10 套、limit=2 五页去重。
- 一次性账号删除 202/audit_id、token 401、admin_id=NULL、签名失效；专用过期对象 Storage/DB 清理通过。
- secret scan 通过；health ready 200；空校准样本拒绝；成本未确认不估算；备份/恢复和 Docker 仅预检。

## 尚未验收及原因

- 真实 MOSS 插话/断网、50 条 30 分钟：本轮默认零付费，未获调用授权。
- 多子题真实 DeepSeek 评分：当前只验证逐项上传和 unscorable，需单独授权 1 次 RAG Embedding + 1 次分析及必要时 1 次修复。
- 普通 Edge 麦克风两次 -91 dB；真实移动设备未测。
- 每考试 200 份/两名评分者、真实费率/预算/联系人未提供。
- 邮件真实确认、真实备份恢复、Docker 构建未执行；pg 工具/Docker 缺失。
- 题库目标 50 套，当前 10 套；剩余 40 套未生成；公开部署和 20–50 人试点未授权。

## 待用户操作

| 我需要做什么 | 怎么做 | 做完怎么验证 |
|---|---|---|
| 验证真实麦克风 | 在 Edge 选择实际输入设备，完成 5 秒试录并听回放，不修改系统权限给自动化程序 | 回放清晰；重新上传不再为 -91 dB/unscorable |
| 授权最小 MOSS 测试 | 先确认 `moss-live-1.1` 单价后，授权 1 次约 35 秒插话会话和 1 次断网会话（最多 3 次重连） | stopped/played_audio_ms 与 usage 对账；断网第 4 次不再重试，降级上传 |
| 授权多子题真实评分 | 授权 1 次 RAG Embedding、1 次 DeepSeek 分析及必要时 1 次修复 | 多段 evidence/引用合法、usage 真实；不得用 unscorable 替代评分验收 |
| 授权 50 条负载 | 先跑免费 2 条 1 分钟预检，再确认 50×30 分钟的真实费用和时间 | 错误率/P95/RSS/句柄/队列报告；达不到则降低试点容量 |
| 提供校准样本与评分者 | 每考试 200 份匿名授权样本，两名评分者按 `docs/calibration_template.csv` 独立评分 | 两人基线可接受，再运行 `calibration_metrics.py` 检查 §6.7 |
| 提供真实费率、预算和联系人 | 按账单填写 `docs/cost_rates_template.csv` 的单价/币种/来源/确认人，并设定免费预算和事故联系人 | `cost_report.py` 计算真实闭环成本；超限硬停止和告警演练通过 |
| 验证邮件确认 | 在 Supabase 开启邮件确认，使用自己的邮箱完成一次注册确认 | 未确认不能登录，确认后可登录并读取本人资料 |
| 提供移动设备 | 用 Android Chrome 或 iOS Safari 跑登录→设备→练习→报告 | 无横向溢出，录音/上传/报告成功；与桌面结果一致 |
| 提供 Docker | 安装并启动 Docker，执行 `python scripts/docker_preflight.py`、`docker compose config`、`docker compose up --build` | api/worker/redis 健康，ready 200，worker 可消费测试任务 |
| 演练备份恢复 | 安装 pg_dump/pg_restore，先加密备份，再仅在 `aispeak_restore_*` 隔离库恢复 | 表计数一致、RLS 有效、应用只读验证通过；不覆盖原库 |
| 确认 40 套扩题 | 审核 `docs/content-expansion-estimate.md`，确认范围、审题人和 CC BY-NC 4.0 | 分批产出后五族各 10 套，license/provenance 和抽样音频验收通过 |
| 授权公开部署/试点 | 上述门槛确认后，单独提供域名、部署目标和 20–50 人试点许可 | 生产 HTTPS/WSS、邮件、备份、成本/告警和试点反馈达标；未授权前不 push/不部署 |

## 给下游 Claude Code 的第一句指令

先读 `AGENTS.md`、`PRD.md`、`docs/full-project-report.md`、`docs/progress.md` 和本文件；本轮代码任务已完成，下一步只做用户授权的硬件、真实 MOSS、50 条负载、多子题真实评分、校准/成本与部署验收，默认零付费，禁止假验收、push 或公开部署。
