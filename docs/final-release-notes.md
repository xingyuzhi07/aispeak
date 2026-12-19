# AISpeak 爱说 · 最终发布说明（Final Release Notes）

- 发布日期：2026-12-19
- 分支：`main`；基线：`ce5bb9b`（`docs: 同步零付费任务与剩余授权项`）
- 代码工作提交：`367d368` → `c558b63`（共 14 个独立 Conventional Commits）；文档/截图收尾提交见 `git log -1 --oneline`
- 状态：**未 push、未配置 git remote、未公开部署、未创建 `LICENSE` 文件**
- 保密边界：本说明不含任何密钥、token、ticket、signed URL、邮箱地址、完整转写或完整音频；真实模型调用只记录 model、token/时长、用途与结论。

---

## 1. 范围与结论

本批次按最终收口计划完成三组工作，并对受控付费额度内的真实链路做了最小样本实测：

1. **A · UI/UX 打磨**：设计令牌收敛、可访问弹窗/状态组件、逐页面交互与边界修复、全局错误/超时兜底；保留原有暖色视觉、品牌与既有 E2E 契约，未新增 PRD 外功能或依赖。
2. **B · 能力闭环与后端安全修复**：真实录音删除接入报告/历史、证据高亮、本地演示数据按邮箱隔离与迁移、个人中心真实导出/删除账号、登录服务状态与隐私入口；后端只修复 4 个真实缺陷（分析重试卡住、实时关闭状态回退、实时事件队列丢失 usage、播放完成键错位），评分规则、RLS 与契约字段未改。
3. **C · GitHub 就绪**：清理脚手架残留、`.gitignore` 忽略 `node_modules_old/` 与临时音频、真实界面截图进入 `docs/screenshots/`、根 `README.md`、本发布说明；`frontend/node_modules_old/` 未删除、未提交。

**最终验证**：后端 **54 passed**、前端 Vitest **74 passed**、`npm run build` 通过（单文件 1,290.53 kB / gzip 352.49 kB）、本机 Edge Playwright **22 passed**、安全扫描通过；真实 UI 验收与受控调用结果见 §4–§5。

---

## 2. 改了什么：问题 → 效果（Before → After）

### A. 体验、可访问性与健壮性

| 领域 | 改之前 | 改之后 |
|---|---|---|
| 设计系统 | 页面内大量硬编码颜色/圆角/字号，按钮与触摸目标大小不一，弹窗各自实现 | `style.css` 收敛表面/文字/品牌/语义状态/边框/阴影/圆角/间距/字号/动效/热力图色阶令牌；统一按钮与 44px 触摸目标；所有自写弹窗迁移 `BaseModal`（焦点陷阱、Esc、焦点返回、滚动锁定、`data-autofocus`），提示统一 `StateNotice` |
| 本地演示数据 | 收藏/反馈/活动/头像全局共享，换邮箱会串数据；旧键无迁移 | 收藏、反馈、活动 v2 键升级为 `{version:2, users:{规范化邮箱:…}}`，头像按规范化邮箱映射；旧全局收藏/反馈/活动 v2 与 v1 迁移到首个登录邮箱；未登录不展示不写入，退出隐藏、同邮箱重登恢复；设置键 `aispeak-profile-v1` 同样按邮箱存储并校验损坏/回滚 |
| 报告页 | 真实报告 `dimensions=[]` 时会回填演示 6.0/5.5；真实加载失败回退演示；`deleteRecording` 有 API 无 UI；证据只能靠文本对照 | 删除演示数值回填，空维度明确空态，音素未评估动态展示，section band 始终空；真实读取失败显示重试且不回退演示；转写按原文高亮亮点/改进证据（普通文本 `<mark>`，跨子题空白归一）；报告接入真实录音删除（二次确认、加载/删除中/失败重试/成功状态、多子题多段录音）；修复“改进证据与亮点证据同区间时仅保留亮点高亮”的重叠策略（详见 §7 已知限制） |
| 历史页 | 只有静态展示，无真实游标加载更多/错误重试/行级删除 | 真实 `GET /reports` cursor 分页、筛选空态仍可加载更多、读取失败重试、行级删除真实录音并显示行内“录音已删除”状态；真实与演示分区明确 |
| 练习实时状态机 | 异步握手失败可绕过三次重连上限；字幕重复/子题残留；`response.audio.done` 不回到倾听；退出口不可访问；重试上传撞 `upsert:false`；计时误差 | `off/connecting/connected/reconnecting/degraded/closed` 状态机；只有收到 `session_attached` 才重置失败计数；`response.audio.done` 回倾听；字幕按角色分槽替换；绝对截止时间倒计时 + `visibilitychange` 同步；上传分步（grant→uploading→submitting），已上传后重试只提交；瞬时网络/超时自动重试一次；退出弹窗 `BaseModal`；代际守卫与资源清理 |
| 分析页 | 读取状态失败被当成任务失败并可触发 `retry-analysis`（非 failed 必 409）；unscorable/cancelled/interrupted 文案混淆；假两步进度 | 读取失败保留会话并自动退避 + 立即重试，不发重试任务；仅 `failed` 可重新入队；unscorable 显示原因映射，cancelled/interrupted 分开说明；真实三步状态与 `aria-live`；卸载停轮询 |
| 设备检测 | MediaRecorder 异常可能卡住；权限/无设备/占用不分类；无真实 dBFS 显示；失败提示与检查行重复 | `try/finally` 防卡死、特性检测、权限错误分类；真实峰值 dBFS 与 ≥ -40 dBFS 阈值展示；立即停止试录与资源释放；试录/回放/语音合成错误复位；文案不夸大能力 |
| 题库页 | 详情弹窗自写不可访问；`?question=` 深链在异步加载完成后不打开；切考试不重置筛选；虚报“50+”；无键盘搜索 | 详情 `BaseModal`；`Ctrl/⌘+K` 聚焦搜索；深链/收藏 `?focus=` 自动展开并滚动；切考试清理无效筛选；失败回退明确“本地演示题库”+重试；真实题量统计；卡片/弹窗焦点样式与 44px |
| 登录/认证 | 无会话也显示“Supabase 已连接”；真实模式预填演示凭据；假“记住我”；忘记密码不发送；隐私链接跳需登录页 | `/auth/v1/health` 探测区分 `local/checking/ready/connected/unavailable`；真实模式不预填、移除假记住我；真实可用时调用 `resetPasswordForEmail` 并防账号枚举；未登录可读隐私政策 `BaseModal`；退出始终清理 Supabase 会话；登录/注册/重置 20 秒超时 |
| 个人中心/外壳/官网 | 设置仅组件态；导出是演示文本；删除账号仅演示；真实账号热力图填入演示历史；侧栏额度/连接状态不准确；官网残留冷灰与过小字号 | 设置按邮箱持久化并诚实反馈保存结果；真实导出全部真实报告文本（题目/转写/反馈/引用）；真实删除账号（输入 `DELETE_MY_ACCOUNT`、失败可重试、成功退出并提示）；真实热力图不填演示历史 + 前一天/后一天 44px 按钮；真实额度/连接状态/面包屑/演示通知 Esc 与焦点返回；官网暖色令牌化、隐私口径与触摸目标提升 |
| 全局健壮性 | 请求无超时；组件/路由异常白屏；离线无提示 | API 30 秒超时与网络/超时映射，保留 problem 字段；`onErrorCaptured` + `router.onError` 可重试兜底页；离线顶部提示；`client.ts` 6 项测试 |
| E2E 暴露的回归 | 零准备时间题目 250ms 自动开录导致开始按钮消失；设备检测失败文本与检查行重复撞严格模式；瞬时网络抖动导致上传/登录失败 | 准备期为 0 等待显式点击；失败提示改写不重复；上传瞬时错误自动重试一次；登录 20 秒超时；`expect.timeout` 15 秒；新增 `final-ui.spec.ts` 5 项 |

### B. 后端真实缺陷修复（独立提交，未改评分规则/RLS/契约字段）

| 问题 | 根因 | 修复 | 回归测试 |
|---|---|---|---|
| 失败分析点击重试后卡在 processing | `retry-analysis` 只重置 job/会话状态，未恢复上一轮已 `transcribed` 的 responses，新 attempt 被条件抢占 SQL 拒绝；`max_attempts` 未给新 attempt 留额度 | 事务内将 `transcribed` 响应恢复 `submitted`，`max_attempts = GREATEST(max_attempts, attempt_count + 1)` 生成新 arq attempt ID；job 不存在返回 409 | `test_retry_analysis_requeues_transcribed_responses_and_extends_attempt_budget` |
| 实时 `session.closed` 把已提交/分析中会话状态回退为 `ready` | 关闭事件无条件 `set status='ready'` | 仅允许 `ready/preparing/recording` 回到 `ready`，不覆盖 `submitted/processing/completed/failed/unscorable/cancelled/interrupted` | `test_session_closed_records_usage_without_regressing_submitted_status` |
| 真实 MOSS 会话 2/3 浏览器收到 `session.closed` usage，但数据库无 usage 行 | 每个事件新建 DB 连接；高频 `*.transcript.updated` 与瞬态音频/语音事件塞满队列；5 秒 drain 超时后取消后台任务，`session.closed` 未入库 | `RealtimeEventStore` 只持久化 `session_attached`/`*.done`/`*.revised`/`session.closed`；整个会话复用单连接（异常关闭重建、退出释放）；`drain` 5s→10s | `test_event_store_skips_intermediate_events_and_reuses_connection` 等 |
| 真实会话收到 21 次 `playback.chunk.completed` 但 `playback.completed` 为 0 | 上游 `response.audio.done` 的 turn 键与音频 context 键可能不一致，`markDone` 只给未知键打标，活动队列永不完成 | 未知 done 键且仍有活动队列时，将所有活动键加入 `done` 统一收尾且不重复发 completed | `pcmPlayer.test.ts` 新增错位 turn 键用例 |

### C. 仓库清理与文档

- 删除未引用脚手架文件：`frontend/src/components/HelloWorld.vue`、`frontend/src/assets/{hero.png,vite.svg,vue.svg}`、`frontend/public/icons.svg`；全局检索确认无残留。
- `.gitignore` 增加 `node_modules_old/`、`*.wav`、`*.pcm`；`frontend/README.md` 指向根 `README.md`。
- **未触碰** `frontend/node_modules_old/`（保持本地、不提交）。
- 新增根 `README.md`、本文件、`docs/screenshots/` 真实截图；同步更新 `docs/full-project-report.md`、`docs/handoff.md`、`PRD.md`、`docs/progress.md`。
- 未创建 `LICENSE` 文件（License 待项目所有者确认）。

---

## 3. 提交与改动文件清单

| 提交 | 类型 | 摘要 | 主要文件 |
|---|---|---|---|
| `367d368` | chore | 清理脚手架残留与忽略规则 | `.gitignore`、`frontend/README.md`、删除 5 个未引用资源 |
| `45ae8cd` | feat | 本地演示数据按邮箱隔离与旧键迁移 | `lib/localActor.ts`、`stores/{favorites,feedback,activity,auth}.ts`、`components/{FavoriteCollection,PracticeHeatmap}.vue`、`views/ProfileView.vue`、`tests/{activity,avatar,localStores}.test.ts` |
| `442098a` | feat | 设计令牌与可访问组件 | `style.css`、`components/{BaseModal,StateNotice}.vue` |
| `6fd73e4` | feat | 报告证据高亮、真实录音删除、真实数据空态 | `lib/{evidence,recordings}.ts`、`views/{ReportView,HistoryView}.vue`、`api/practice.ts`、`types.ts`、`data/mock.ts`、`tests/{evidence,recordings,reports}.test.ts` |
| `5ea2e9e` | feat | 练习实时状态机、计时与上传重试 | `views/PracticeView.vue`、`components/AvatarScene.vue`、`audio/{realtime,PcmPlayer,startCapture}.ts`、`api/practice.ts`、`style.css`、`tests/{pcmPlayer,realtime,reports}.test.ts` |
| `fba6709` | fix | 分析页读取失败与任务失败分离 | `views/AnalysisView.vue` |
| `5fb427a` | fix | 设备检测真实音量反馈与错误恢复 | `views/DeviceCheckView.vue` |
| `bb502e2` | feat | 题库深链/快捷键/弹窗可访问性与收藏定位 | `views/{QuestionsView,ReportView}.vue`、`components/{QuestionCard,FeedbackItem}.vue` |
| `0f6484b` | feat | 登录服务状态、密码重置与隐私说明 | `lib/supabase.ts`、`stores/auth.ts`、`views/LoginView.vue`、`tests/authStatus.test.ts` |
| `ae7ff52` | feat | 个人中心真实导出/删除、外壳与官网体验 | `stores/profile.ts`、`lib/exportText.ts`、`api/me.ts`、`views/{ProfileView,LandingView,HistoryView,LoginView}.vue`、`components/{AppShell,PracticeHeatmap,AvatarDialog,FavoriteCollection}.vue`、`tests/{profile,exportText,me}.test.ts` |
| `b77649f` | fix | 全局错误兜底与 API 超时 | `App.vue`、`api/client.ts`、`tests/client.test.ts` |
| `b614eba` | fix | 零准备自动开录/上传重试修复与最终 UI E2E | `views/{PracticeView,LoginView,DeviceCheckView}.vue`、`playwright.config.ts`、`e2e/final-ui.spec.ts` |
| `decc8ce` | fix | 后端分析重试与实时关闭状态修复 | `backend/app/api/v1/{reports,realtime}.py`、`backend/tests/{test_reports,test_realtime_contract}.py` |
| `c558b63` | fix | 实时事件持久化与播放完成收尾 | `backend/app/api/v1/realtime.py`、`backend/tests/test_realtime_contract.py`、`frontend/src/audio/PcmPlayer.ts`、`frontend/src/tests/pcmPlayer.test.ts` |
| 文档提交 | docs | README、发布说明、真实截图、报告/交接/PRD/进度 | `README.md`、`docs/final-release-notes.md`、`docs/screenshots/*`、`docs/{full-project-report,handoff,progress}.md`、`PRD.md` |

每个代码提交均同步追加 `PRD.md` 变更记录（v2.38–v2.51）与 `docs/progress.md` 对应小节。

---

## 4. 测试与实际验证结果

### 4.1 自动化检查（最终状态）

| 命令 | 结果 |
|---|---|
| `cd backend && uv run pytest -q` | **54 passed**（51 基线 + 3 项后端回归） |
| `cd frontend && npm run test` | **74 passed**（14 个测试文件；31 基线 + 43 项新增） |
| `cd frontend && npm run build` | 通过；`dist/index.html` **1,290.53 kB**（gzip 352.49 kB） |
| `cd frontend && npm run test:e2e:local` | **22 passed**（Edge；基线 17 + `final-ui.spec.ts` 5；无付费调用） |
| `python scripts/security_scan.py` | 未发现常见密钥、数据库密码或私钥形状 |
| `git status --short` | 提交后工作区干净；无 `.env`、`dist`、日志、`node_modules_old` 被跟踪 |

### 4.2 真实服务 UI 验收（2026-12-19，本机 Edge 无头浏览器 + 真实本地 API/worker/Redis 7/Supabase）

使用一次性测试账号（验收后已通过 UI 删除），测试音频为自建 TTS 16 kHz WAV，未使用官方考试内容。

| 验收项 | 实际观测 |
|---|---|
| 真实登录与状态 | 登录页不预填邮箱/密码；状态显示“Supabase 可用 · 请登录真实账号”；登录后侧栏“Supabase 已连接”；真实题库返回 **10 套**、无演示回退标识；额度显示 **1/3**（2 次分析后）与实时剩余 9 分钟 |
| 真实设备检测 | Edge WAV 采集设备采样，峰值 **-3 dBFS**，四项状态全“正常”，页面显示“全部通过”与“检测到真实输入 · 峰值 -3 dBFS” |
| 多子题上传与分析（第 1 次） | TOEFL Take an Interview guided，4 子题各项约 9 秒录制/上传（每项 8.3–8.5 s，22 词，WPM 154.9–158.5）；worker 单次 attempt 36.95 s 完成；前端轮询约 49.9 s 进入报告；报告 `scope=task_set`、`dimensions=[]`（空态）、仅 `phoneme_accuracy` 未评估、`raw_score_estimate=null`、1 亮点 + 2 改进、6 条白名单引用、模型 `deepseek-flash`、无演示数值回填 |
| 针对复练（第 2 次） | 从报告点击“开始针对复练”创建新会话并保留 `retry_of_session_id`；worker 单次 attempt 21.96 s 完成；前端约 27.2 s 进入新报告（新报告 ID、与第 1 次不同）；同样 4 子题、2 改进、6 条引用 |
| 历史与复练标识 | 真实历史 2 行：首次与“针对复练”各 1 行，累计完成 2 次、复练 1 次、1 分钟；无演示对比面板 |
| 报告/历史真实录音删除 | 报告页删除首次 4 段录音 → “已删除 4 段录音，访问链接已失效，文本报告继续保留”；历史页删除复练 4 段 → “录音已删除”；数据库 8 条 `recordings.upload_status='deleted'`、`deleted_at` 非空、Storage `recordings` 匹配对象 **0**；重新打开报告/历史点击删除会重新读取状态并提示已删除或没有可删录音 |
| 报告证据与引用 | 展开完整转写：447 字符、4 个跨子题重复句均高亮亮点证据（`strengthMarks=4`）；2 个改进证据与亮点为同一句/同一区间，去重后 `improvementMarks=0`（卡片中仍显示原话与改写示例）；展开教学依据显示 **6 条**引用，来源为 ETS 官方题型页与自建知识文档，版本 `toefl_speaking_2026_v1` |
| 真实文本导出 | 个人中心“导出真实文本”下载 `AISpeak爱说-练习文本导出.txt`，**6,835 字节**、2 份报告（2 处 `【亮点】`）、含题目/原始转写标记/“AI 练习反馈，非官方成绩。”免责声明；**不包含测试账号邮箱** |
| 个人中心热力图 | 真实账号不填充演示历史；同一浏览器真实练习后显示“2026-12-19：学习 2 分钟，完成 2 次（本机记录）”；新浏览器上下文如实显示“本机无记录”；标注“本机活动数据 · 不云同步” |
| 真实账号删除（UI） | 个人中心点击“删除真实账号” → 弹窗要求输入 `DELETE_MY_ACCOUNT`；错误短语时按钮禁用、正确短语启用；`DELETE /api/v1/me` 返回 **202** `{status:'deleted', audit_id:6}`；跳转 `#/login?notice=deleted` 显示“账号与录音已删除，旧登录令牌已失效…”；`admin_audit_logs` 保留 `account_deletion_requested`、`target_id`=该用户、`detail={"status":"deleted"}`、`admin_id` 为 NULL；`auth.users`/`profiles`/`practice_sessions`/`responses`/`recordings`/`reports`/`usage_events` 对该用户均为 **0 行**；Storage 对象 **0**；其他 5 个既有账号未受影响 |
| 页面错误 | 全部真实 UI 脚本 `pageerror=0`；历史/报告/个人中心/题库/设备检测无横向溢出（1440 与 390 宽度 `scrollWidth-clientWidth=0`） |

> 失败/局限记录：① 真实账号删除脚本里旧 token 二次请求误拼成 `GET /me`（缺少 `/api/v1` 前缀），返回 404 而非 401，因此本轮未直接复测旧 token 401；`core/security.py::get_current_user` 对删除审计存在即返回 401 的逻辑与 pytest 合约测试保留，V2.35 的一次性账号真实脚本曾验证旧 token 401。② 真实报告中两个改进项的证据与亮点为同一句子，`lib/evidence.ts` 同区间仅保留亮点高亮，故转写中改进证据标记为 0；卡片内“你的原话（已在转写中高亮）”文本与改写仍正常显示。③ 新浏览器上下文无本地活动时热力图如实为 0，不伪造历史。

### 4.3 真实 MOSS 验收（3 个付费会话额度内，详见 §5.3）

- 会话 1（`831648a1…`）：`session_attached`、7 轮输入转写事件，未收到考官音频；`session.closed` usage **27,792 ms** 成功写入 `usage_events`。
- 会话 2（`8cd39768…`）：12 秒说话 + 6 秒静默循环，收到 6 帧考官 PCM（每帧 9,600 字节 = 100 ms）、6 个 audio context、输出转写 `Mm.`；浏览器收到 `session.closed` usage **audio_duration_ms=27,548**；因当时事件队列/连接问题未入库（已在 `c558b63` 修复，尚未再跑真实会话）。
- 会话 3（`3f5bbf3c…`）：在 6.3 s 强制断开浏览器 WS，前端重连后于 11.7 s 再次 `session_attached` 且 `sameProviderSession=true`；共收到 24 个二进制音频帧（9,600/7,680/3,840 字节）、24 个 audio context、2 次 response、2 次 audio.done、输出转写 18 字符；浏览器发送 **21 次 `playback.chunk.completed`**，`playback.completed` 与 `playback.stopped` 均为 0；`response.interrupted`/`audio.stop` 未出现（未发生用户打断）；35.1 s 收到 `session.closed`，脚本在等待点击结束时超时；该会话 usage 未入库、精确 `audio_duration_ms` 未捕获（以 35.1 s 保守计入）。

**因此，以下项目只标记为“已实测（样本量说明）”，不等于完整验收**：

- 真实 MOSS 握手、实时字幕、考官音频下行、播放 chunk 回执、断线后同 provider session 重连、`session.closed` 到达：**已实测（1–3 个会话；打断与 `playback.stopped` 未复现）**。
- 真实多子题 DeepSeek 报告与针对复练：**已实测（2 次分析，同一 4 子题重复 TTS 答案样本）**。
- 真实录音删除（报告页/历史页）、真实文本导出、个人中心真实数据与账号删除 UI：**已实测（1 个一次性账号，2 份报告，8 段录音，Storage/DB 零残留）**。
- 真实设备检测采样：**已实测（Edge WAV 采集设备，峰值 -3 dBFS；真实物理麦克风仍未验收）**。

**仍未验收、不能宣称通过**：真实 MOSS 用户打断（`response.interrupted`/`audio.stop`/`playback.stopped`）与 `playback.completed` 真实回执；`c558b63` 修复后的真实 MOSS 重连/usage 落库复测（额度 3/3 已用尽）；真实硬件麦克风与 Android/iOS 实机；真实邮件确认；真实备份恢复与 Docker 构建；50 条实时 30 分钟负载；每考试 200 份、两名评分者校准；真实费率/预算/告警；剩余 40 套题库；公开部署与 20–50 人试点；P0 门槛表未勾选项。

---

## 5. 真实调用清单

### 5.1 额度与执行策略

授权额度：DeepSeek `deepseek-flash` ≤4 次分析（每次最多 1 次校验修复）、Embedding `BAAI/bge-m3` ≤10 次、MOSS `moss-live-1.1` ≤3 个会话且每个 ≤60 s、总 `audio_duration_ms` ≤180,000。

调用前估算：DeepSeek 每次分析输入约 1.6k tokens（rubric + 6 条检索片段 + 转写 + 指标），2 次分析 + 最多 2 次修复上限约 4 次调用；Embedding 每次分析 1 次检索查询，2 次分析共 2 次；MOSS 3 个会话脚本上限分别约 30 s/30 s/37 s，累计约 100 s，低于 180 s。全部按最小样本执行，未批量、未跑负载/校准/40 套扩题；无可用真实单价，不填金额估算。

### 5.2 实际调用记录

| # | Provider / 模型 | 调用次数 | 实际用量（provider 返回/落库） | 用途 | 结论 |
|---|---|---|---:|---|---|
| 1 | DeepSeek `deepseek-flash`（首份报告，4 子题） | 1 次分析（**0 次修复**；usage 行 `provider_usage.input_tokens=1586`、`output_tokens=647`） | **2,233 tokens** | 对 4 段真实上传录音的转写做多子题训练反馈 | 成功生成 `scope=task_set` 报告：1 亮点、2 改进、6 条合法引用、无维度分、音素未评估；单 attempt，无 retry/repair |
| 2 | DeepSeek `deepseek-flash`（针对复练报告，4 子题） | 1 次分析（**0 次修复**；`input_tokens=1586`、`output_tokens=530`） | **2,116 tokens** | 对复练会话生成第二份报告 | 成功；新报告 ID，`retry_of_session_id` 保留；历史显示“针对复练”；累计 DeepSeek 2/4 次、4,349 tokens |
| 3 | Embedding `BAAI/bge-m3`（1024 维，OpenAI 兼容 `embeddings.create`） | **2 次**（每次分析 job 调用 `RagService.retrieve` → `embed_query` 1 次，共 2 个成功 job） | 实际调用次数 2/10；**token 用量未落库**（`usage_events` 无 embedding 行，响应 usage 未记录），无法给出精确 token 数 | 为两次分析检索 6 条知识片段（8 文档/16 块，版本/考试/题型过滤） | 检索成功，两次报告均生成 6 条合法 citations；引用来自 ETS 官方题型页与自建知识文档 |
| 4 | MOSS `moss-live-1.1` 会话 1（`831648a1…`） | 1 个会话 | `audio_duration_ms=27,792`（已写入 `usage_events`；web/video 0） | 真实 WebSocket 双工与实时字幕 | 已连接并收到 7 轮输入转写；未收到考官音频；`session.closed` usage 落库 |
| 5 | MOSS `moss-live-1.1` 会话 2（`8cd39768…`） | 1 个会话 | `audio_duration_ms=27,548`（浏览器 `session.closed` 事件值；**当时未落库**，修复见 `c558b63`） | 验证考官音频/PCM/字幕事件 | 收到 6 帧考官 PCM（9,600 字节/100 ms）、6 context、输出 `Mm.`；暴露出 usage 未入库缺陷 |
| 6 | MOSS `moss-live-1.1` 会话 3（`3f5bbf3c…`） | 1 个会话（含 1 次断线后自动重连并复用同 provider session；重连 ticket 曾 429 限流一次后 201） | `session.closed` 到达时间 35.1 s（脚本记录 37 s；精确 `audio_duration_ms` 未捕获/未落库，保守按 **35.1 s** 计） | 验证断线重连、同 provider session 与播放回执 | 重连成功（2 次 attached、sameProviderSession=true）；21 次 chunk 回执；未出现 `playback.completed`/`playback.stopped`/打断；暴露 `markDone` 键错位与 usage 未入库缺陷 |

- **汇总**：DeepSeek **2/4 次**（4,349 tokens，修复 0 次）；Embedding **2/10 次**（token 未落库）；MOSS 上游会话 **3/3 个**（每个 ≤37 s，≤60 s；累计约 27.792 + 27.548 + 35.1 ≈ **90.4 s** ≤180 s）；未超额度。另记录 2 次早期本地尝试在 Redis 5 缺少 `GETDEL` 时于后端消费 ticket 阶段失败，未建立上游 MOSS 会话、无用量（session `dd0b23d8…`、`1423c750…`）；修复 Redis 7 后完成上述 3 个上游会话。
- **没有**在额度外再次调用 DeepSeek/Embedding/MOSS；真实 UI 截图与账号删除验收只使用 GET/本地路由与删除接口，不触发付费模型。
- 测试账号与数据：一次性测试账号由真实 UI 删除；关联业务数据 0 行、Storage 对象 0；既有账号未触碰。`admin_audit_logs` 保留 1 条删除审计（按设计保留）。

---

## 6. 截图清单（`docs/screenshots/`）

| 文件 | 内容 | 来源 |
|---|---|---|
| `landing-desktop.png` | 官网首页（1440×1000，暖色视觉、3D 考官） | 真实 Vite 页面（公开页，无需登录） |
| `landing-mobile.png` | 官网移动端（390×844） | 真实 Vite 页面 |
| `login-real.png` | 登录页（真实服务可用状态、空凭据、隐私入口） | 真实服务 |
| `questions-real.png` | 学习空间 10 套真实题库与真实额度 1/3 | 真实服务（Supabase + API） |
| `question-detail-real.png` | 题目详情弹窗（引导模式选择） | 真实服务 |
| `device-check-real.png` | 设备检测真实采样峰值 -3 dBFS、四项通过 | 真实服务 + Edge WAV 采集设备 |
| `practice-review.png` | 引导模式试录完成回放/重录/确认上传 | 真实服务 |
| `practice-realtime.png` | 实时练习：录音中、实时字幕、虚拟考官状态 | 真实服务 + 真实 MOSS 会话 |
| `report-real.png` | 多子题报告顶部（空维度、音素未评估、指标、亮点原话引用） | 真实服务 + 真实 DeepSeek 报告 |
| `history-real.png` | 练习复盘真实 2 条记录（含“针对复练”） | 真实服务 |
| `profile-real.png` | 个人中心顶部与真实热力图 | 真实服务 |
| `profile-data-real.png` | 隐私与数据：真实导出、管理录音、删除真实账号 | 真实服务 |
| `account-delete-confirm.png` | 删除真实账号二次确认弹窗（输入 `DELETE_MY_ACCOUNT`） | 真实服务 + 真实 UI 删除验收 |
| 已替换/未收录 | 早期 `questions-real.png`（加载态）、`report-real.png`/`profile-real.png`（整页 sticky 侧栏错位）已由真实视口截图覆盖；展开完整转写的报告截图因“截图不含完整转写”约束**不收入仓库**（证据高亮已在真实 UI 验收，见 §4.2） | — |

共 **13 张**截图，全部为 Edge 直接截取的真实界面，无合成/拼贴；无邮箱明文、token、完整转写或音频内容出现在截图中（个人中心仅显示一次性测试账号的掩码邮箱 `f***@aispeak.cn`；`report-real.png` 仅显示报告反馈中的单句原话引用）。

---

## 7. 已知限制与后续建议

1. **MOSS 修复后未复测**：`c558b63` 的事件持久化与 `PcmPlayer.markDone` 修复有单测与 pytest 覆盖，但 MOSS 额度 3/3 已用尽；后续获额度后建议先用 1 个约 35 秒会话验证 usage 落库与 `playback.completed`，再单独验证真实打断（`playback.stopped`）。
2. **证据高亮同区间策略**：真实模型可能对亮点与改进给出同一句证据（本次 2 份报告均如此）；当前 `lib/evidence.ts` 以亮点优先，同区间不重复标改进色。可考虑后续在产品上允许切换/并列标注，但不影响反馈卡片阅读。
3. **真实删除后的状态刷新**：报告/历史重新打开时不会在首屏预读录音状态，删除按钮仍可点击，点击后才读取并提示“已删除/没有可删录音”；行为诚实但可优化为首屏预读禁用。
4. **本地活动数据**：个人中心统计与热力图只保存在当前浏览器并按邮箱隔离；清除站点数据即丢失，不云同步（页面已明确说明）。
5. **模型样本与成本**：真实调用只覆盖 1 个 4 子题重复 TTS 样本（2 次分析），不代表 IELTS/TOEFL 全题型质量；Embedding token 未落库；没有真实单价/预算/告警，不能给出真实成本结论。
6. **其余未验收项**见 §4.3 与 `docs/full-project-report.md` §10。

---

## 8. 用户验收清单

- [ ] 运行 `cd backend && uv run pytest -q` 看到 **54 passed**
- [ ] 运行 `cd frontend && npm run test` 看到 **74 passed**
- [ ] 运行 `cd frontend && npm run build` 通过并生成单文件 `dist/index.html`
- [ ] 运行 `cd frontend && npm run test:e2e:local` 看到 **22 passed**（需本机 API/worker/Redis 7/Supabase 可用；如 Supabase 偶发慢，可重跑单条）
- [ ] 用 Edge 直接打开 `frontend/dist/index.html`（`file://`），确认显示“本地演示”、hash 深链/示例报告/设备检测正常且无横向溢出
- [ ] 查看 `README.md` 与 `docs/screenshots/` 的 6 张主截图及补充截图，确认视觉与文案诚实、无敏感信息
- [ ] 核对 `docs/final-release-notes.md` §5 真实调用清单未超授权额度（DeepSeek 2/4、Embedding 2/10、MOSS 3/3 且每个 ≤60 s）
- [ ] 核对未出现 `LICENSE` 文件、未跟踪 `.env`/`dist`/`node_modules_old`/日志/音频
- [ ] 确认 `git log --oneline` 提交拆分与 `PRD.md` 变更记录（v2.38–v2.51 + 最终验收记录）一致
- [ ] 若认可 License 与仓库可见性，再按 §9 执行 push

---

## 9. Push 前检查清单与仓库建议（尚未执行）

**当前明确未执行**：`git push`、`git remote add`、`gh repo create`、公开部署、删除真实数据、修改系统配置。`git remote -v` 为空。

### 推送前建议步骤（由用户或获授权后执行）

1. 确认 `docs/screenshots/` 中掩码邮箱、测试昵称 `Final Tester` 与截图内容可公开（本次均为一次性测试账号；如不希望出现任何账号昵称/掩码邮箱，可在推送前删除 `profile-real.png`、`profile-data-real.png` 或在本地重新截图）。
2. 确认 License：如无明确许可，暂不创建 `LICENSE`；若决定开源/保留权利，先补充 `LICENSE` 并同步 README/PRD License 章节，再另开提交。
3. 确认仓库可见性：建议先建 **Private** 仓库 `aispeak`（或 `AISpeak`），在完成真实硬件/邮件/备份/Docker/校准等发布门槛后再转 Public；转 Public 会公开全部历史 commit 与截图，转前需确认无敏感信息、无未授权内容。
4. 检查工作区与历史：
   ```bash
   git status --short            # 应为空
   git log --oneline -20         # 检查提交与顺序
   python scripts/security_scan.py
   ```
5. 经用户明确同意后执行：
   ```bash
   git remote add origin git@github.com:<你的账号>/aispeak.git   # 或 https
   git push -u origin main
   ```
6. 推送后核对 GitHub 上文件树不含 `.env`、`node_modules_old/`、`dist/`、测试音频、日志与任何密钥；如误提交立即轮换密钥并清理历史（不要只删文件）。

> 本批次到此停止，等待用户验收与后续授权；未执行 push、未配置 remote、未部署。

---

## 10. License

License **待定**：仓库当前没有 `LICENSE` 文件。在项目所有者明确开源/商用许可前，保留所有权利，请勿默认视为可再分发或商用。题库与知识内容另受各条目 `license` / `provenance` 字段约束，官方考试内容未整份收录。
