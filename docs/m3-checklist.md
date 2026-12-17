# M3 实时语音检查清单

## 已完成

- [x] 30 秒单次 ticket，Redis SHA-256 摘要、GETDEL 原子消费，绑定 user_id + session_id。
- [x] 同用户并发 realtime 拒绝，ticket 不可重复使用，active 状态有续期和释放。
- [x] FastAPI `/sessions/{id}/realtime-ticket` 与 `/ws/realtime/{session_id}` 路由分离，REST 使用 `/api/v1`，WS 使用 PRD 根路径。
- [x] MOSS 只在服务端 Authorization 握手，浏览器长期 JWT 不进入 WS URL。
- [x] 真实 PCM 双工、转写事件、provider_session_id、turns 和 `session.closed.data.usage` 持久化。
- [x] 关闭前队列排空且 `task_done` 正确，实际 usage_events 有记录。
- [x] 前端 PCM worklet、48k 播放器、播放回执、stop 清队列、字幕和最多 5 秒关闭等待。
- [x] `RealtimeReconnect` 三次重连上限、主动停止抑制、播放完成/打断回执和重复 stop 去重均有 Vitest；strict 独白在后端转发层禁止 AI 音频/字幕追问。
- [x] `POST /sessions/{id}/cancel` 支持 guided cancelled 与 strict interrupted；真实一次性账号验证重复取消幂等、strict refresh interrupted 和取消后 upload-url 409。
- [x] 实时失败时继续 MediaRecorder 上传并明确降级提示，不伪造实时字幕或考官说话状态。
- [x] Uvicorn access/error 日志对 ticket、token、access_token 查询参数脱敏，新增回归测试。
- [x] 后端 25 项测试与真实 MOSS 联调通过，前端 23 项测试与构建通过。

## 实测证据

- ticket 与并发限制通过；实际 MOSS 收到 15 个转写事件。
- `audio_duration_ms=20203`、`video_duration_ms=0`、`web_search_count=0`。
- `turns=4`、`usage_events=1`，provider_session_id 已保存。
- 测试用户及关联数据已清理。
- 2026-12-17 可见 Edge WAV 采集设备完成实时开始/停止并生成报告，`audio_duration_ms=33617`、provider=`moss` 的 usage 已保存；此次不作为真实硬件或插话验收。

## 待补验收

- [x] 可见浏览器中实际开始和停止 realtime，确认关闭后进入上传分析。
- [ ] 可见浏览器中实际插话，验证真实 MOSS 打断和播放回执；本轮只完成零付费合约/Vitest，未调用 MOSS，不宣称真实插话通过。
- [x] 两用户交叉申请 realtime ticket 和会话资源：`spikes/security_matrix_smoke.py` 实测跨用户 ticket/session 均 404，同用户并发 429，真实 Redis 单次 GETDEL 通过。
- [x] 断网重连最多 3 次及 strict interrupted：离线重连测试、真实取消 API 与 upload-url 拒绝通过；真实 MOSS 断网重连仍待授权执行。
