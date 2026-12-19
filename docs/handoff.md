# AISpeak 一页交接

- 日期：2026-12-19。
- 当前分支：`main`；基线 `ce5bb9b`；代码工作提交 `367d368` → `c558b63`（14 个独立 Conventional Commits）；最终文档/截图提交见 `git log -1 --oneline`。
- 状态：**未 push、无 git remote、未公开部署、未创建 `LICENSE` 文件**；`frontend/node_modules_old/` 未删除、未提交。

## 本轮已完成（最终版 A/B/C）

### A · UI/UX 与健壮性（`367d368` → `b614eba`）

- 清理脚手架残留与 `.gitignore`（`node_modules_old/`、`*.wav`、`*.pcm`）；前端 README 指向根 README。
- 本地演示数据（收藏/反馈/活动/头像/设置）按规范化邮箱隔离并迁移旧键；未登录不展示不写入。
- 设计令牌收敛、44px 触摸目标、`BaseModal`（焦点陷阱/Esc/焦点返回/滚动锁定）、`StateNotice`。
- 报告证据高亮（普通文本 `<mark>`）、真实空维度/音素未评估不伪造、真实录音删除接入报告/历史（404 视为已删除、失败聚合）。
- 练习状态机、`waitForAttach` 重连计数、字幕分槽、绝对截止计时、零准备等待点击、上传分步与瞬时重试、退出/卸载清理。
- 分析页读取失败与任务失败分离、仅 failed 重试、终态原因；设备检测真实峰值 dBFS 与错误分类；题库 `BaseModal`/Ctrl+K/深链/收藏定位；登录服务状态探测/密码重置/隐私弹窗；个人中心真实导出/账号删除/设置持久化/真实热力图；官网/外壳令牌化与额度/面包屑/通知可访问性；API 30 秒超时与全局错误兜底；新增 `final-ui.spec.ts` 5 项。

### B · 后端真实缺陷修复（`decc8ce`、`c558b63`）

- `retry-analysis`：事务恢复 `transcribed` 响应为 `submitted`，延长 `max_attempts` 生成新 attempt ID；缺 job 409。
- 实时 `session.closed`：仅 `ready/preparing/recording` 回 `ready`，不回退其他状态。
- `RealtimeEventStore`：跳过中间态 `*.transcript.updated` 与瞬态事件，复用会话级 DB 连接并在退出关闭，`drain` 5s→10s。
- `PcmPlayer.markDone`：未知 done 键且存在活动队列时统一收尾活动队列一次。

### C · 真实性交付（文档提交）

- 根 `README.md`（6 张主真实截图、mermaid 架构、真实/演示对照、快速开始、测试数字、安全隐私、已知限制、License 待定）。
- `docs/final-release-notes.md`（问题→效果、文件清单、测试、真实调用清单、截图清单、验收清单、push 清单）。
- `docs/screenshots/` 13 张真实界面截图（`landing-desktop/mobile`、`questions-real`、`device-check-real`、`practice-realtime`、`practice-review`、`report-real`、`history-real`、`profile-real`、`profile-data-real`、`account-delete-confirm`、`login-real`、`question-detail-real`；不含展开完整转写的截图）。
- 同步更新 `PRD.md`（§15.4 实测记录、§16 状态、v2.38–v2.53 变更）、`docs/full-project-report.md`、`docs/progress.md`、本文件。

## 最近一次验证

- 后端 `uv run pytest -q`：**54 passed**。
- 前端 `npm run test`：**74 passed**（14 文件）；`npm run build` 通过，单文件 1,290.53 kB（gzip 352.49 kB）。
- 本机 Edge `npm run test:e2e:local`：**22 passed**（基线 17 + final-ui 5；无付费调用）。
- `python scripts/security_scan.py`：未发现常见密钥形状。
- 真实调用（授权额度内，2026-12-19）：DeepSeek `deepseek-flash` **2/4 次**（2,233 + 2,116 = 4,349 tokens，0 次修复）；Embedding `BAAI/bge-m3` **2/10 次**（token 未落库）；MOSS `moss-live-1.1` **3/3 会话**（27,792 ms 已落库；27,548 ms 事件当时未落库；会话 3 约 35.1 s 精确 usage 未捕获；累计约 90.4 s ≤180 s，每个 ≤60 s）。
- 真实 UI 验收（一次性账号，已通过真实 UI 删除）：10 套题库、额度 1/3、设备检测峰值 -3 dBFS 四项通过、4 子题上传→DeepSeek 报告→针对复练、报告/历史删除 8 段录音（DB deleted、Storage 0）、真实导出 6,835 字节/2 报告且不含邮箱、真实热力图不填演示历史、账号删除 UI 202/audit_id/审计 deleted/业务表与 Storage 0、其他 5 个账号未受影响。
- 失败/局限记录：旧 token 二次请求本轮 URL 误拼返回 404 未直接复测（pytest 与 V2.35 真实脚本覆盖 401）；真实报告改进证据与亮点同区间，转写仅标亮点色（卡片仍显示原话/改写）；MOSS 用户打断/`playback.stopped`/`playback.completed` 未真实复现；`c558b63` 修复后未再跑真实 MOSS 复测。

## 尚未验收及原因

- **MOSS**：打断（`response.interrupted`/`audio.stop`/`playback.stopped`）、`playback.completed` 真实回执；`c558b63` 后的真实 usage 落库/重连复测（3 次额度用尽）。需新授权 1–2 个约 35 秒会话。
- **负载**：50 条实时 30 分钟未跑；真实移动、弱网未测。
- **硬件**：真实物理麦克风未通过（本轮为 Edge WAV 采集设备 -3 dBFS）；Android/iOS 实机未测。
- **邮件/备份/Docker**：真实邮件确认、真实备份恢复、Docker 构建未执行。
- **质量与商业**：每考试 200 份、两名评分者校准；真实费率/预算/告警/联系人；Embedding token 未落库。
- **内容**：目标 50 套，当前 10 套；剩余 40 套未生成（需确认范围、审题人、license）。
- **交付**：公开部署、20–50 人试点、git push/remote、License 均未授权/未执行。

## 待用户操作

| 我需要做什么 | 怎么做 | 做完怎么验证 |
|---|---|---|
| 验收本轮成果 | 阅读 `README.md`、`docs/final-release-notes.md`、`docs/screenshots/`；运行 `cd backend && uv run pytest -q`、`cd frontend && npm run test`、`cd frontend && npm run build`、`cd frontend && npm run test:e2e:local` | 54 / 74 / 构建通过 / 22；工作区干净 |
| 决定 License 与仓库可见性 | 确认是否开源/保留权利；建议先建 Private 仓库 `aispeak`，待发布门槛满足后再转 Public | 补 `LICENSE`（另开提交）或保持无 License；`git remote -v` 由你决定 |
| 授权 MOSS 复测 | 确认新额度后授权 1–2 个约 35 秒会话：① 验证 usage 落库与 `playback.completed`；② 验证真实打断/`playback.stopped` | `usage_events` 行与额度扣减正确；回执/打断与浏览器日志一致；每个 ≤60 s |
| 提供真实硬件 | 在 Edge 选择实际输入设备完成 5 秒试录并听回放；用 Android Chrome / iOS Safari 跑主链路 | 回放清晰、真机无横向溢出且上传/报告成功 |
| 提供校准样本与评分者 | 每考试 200 份匿名授权样本，两名评分者独立评分 | `calibration_metrics.py` 通过 §6.7；否则关闭估分卖点 |
| 提供真实费率、预算和联系人 | 填 `docs/cost_rates_template.csv` 并确认免费预算、硬停止与事故联系人 | `cost_report.py` 输出真实闭环成本；超限硬停止演练通过 |
| 验证邮件确认 | 在 Supabase 开启邮件确认，用自己邮箱完成注册确认 | 未确认不能登录，确认后可读本人资料 |
| 提供 Docker | 安装/启动 Docker，执行 `docker_preflight.py`、`docker compose config/build/up` | api/worker/redis 健康、ready 200、worker 消费测试任务 |
| 演练备份恢复 | 安装 pg_dump/pg_restore，加密备份，仅恢复到 `aispeak_restore_*` 隔离库 | 表计数/RLS 一致，不覆盖原库 |
| 确认 40 套扩题 | 审核 `docs/content-expansion-estimate.md` 并确认范围/审题人/license | 分批产出后五族各 10 套，provenance/license 与抽样音频验收 |
| 授权公开部署/试点 | 上述门槛满足后，单独确认域名、部署目标与 20–50 人试点 | 生产 HTTPS/WSS、邮件、备份、成本/告警与试点反馈达标 |

## 给下游 Claude Code 的第一句指令

先读 `AGENTS.md`、`PRD.md`、`README.md`、`docs/full-project-report.md`、`docs/final-release-notes.md`、`docs/progress.md` 与本文件；本轮最终版代码/测试/文档已完成并本地提交，**未 push、未配置 remote、未部署**。下一步只在用户明确授权后做：新额度 MOSS 打断/usage 复测、50 条负载、真实硬件/移动/邮件、校准/成本、备份/Docker 与部署；默认零付费，禁止假验收、push 或公开部署。
