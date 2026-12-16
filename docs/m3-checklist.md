# M3 实时语音检查清单

## 已完成

- [x] 30 秒单次 ticket，Redis SHA-256 摘要、GETDEL 原子消费，绑定 user_id + session_id。
- [x] 同用户并发 realtime 拒绝，ticket 不可重复使用，active 状态有续期和释放。
- [x] FastAPI `/sessions/{id}/realtime-ticket` 与 `/ws/realtime/{session_id}` 路由分离，REST 使用 `/api/v1`，WS 使用 PRD 根路径。
- [x] MOSS 只在服务端 Authorization 握手，浏览器长期 JWT 不进入 WS URL。
- [x] 真实 PCM 双工、转写事件、provider_session_id、turns 和 `session.closed.data.usage` 持久化。
- [x] 关闭前队列排空且 `task_done` 正确，实际 usage_events 有记录。
- [x] 前端 PCM worklet、48k 播放器、播放回执、stop 清队列、字幕和最多 5 秒关闭等待。
- [x] 实时失败时继续 MediaRecorder 上传并明确降级提示，不伪造实时字幕或考官说话状态。
- [x] 后端 25 项测试与真实 MOSS 联调通过，前端 23 项测试与构建通过。

## 实测证据

- ticket 与并发限制通过；实际 MOSS 收到 15 个转写事件。
- `audio_duration_ms=20203`、`video_duration_ms=0`、`web_search_count=0`。
- `turns=4`、`usage_events=1`，provider_session_id 已保存。
- 测试用户及关联数据已清理。

## 待补验收

- [ ] 可见浏览器中实际点击开始/插话/停止，验证打断和播放回执；后台 Browser 点击未触发，不宣称该人工验收通过。
- [ ] 两用户交叉申请 realtime ticket 和会话资源（当前单用户并发、归属查询与 API 404 已覆盖）。
- [ ] 断网重连最多 3 次及 strict interrupted 行为。
