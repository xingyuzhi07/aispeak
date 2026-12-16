# 真实浏览器人工验收脚本

1. 启动 API、worker、Redis 和前端，打开 `http://localhost:5173/#/login`。使用自己的 Supabase 测试账号登录，确认按钮显示真实服务状态；不要把密码发给 AI。
2. 进入题库，确认只显示 published/current 题目。选择一个 guided 任务，检查筛选、收藏和题目详情。
3. 设备检测：允许麦克风，完成环境检测、5 秒试录回放和扬声器试听。拒绝麦克风一次，确认不能进入正式计时。
4. 开始作答，观察真实倒计时与录音状态；strict 独白无 AI 追问。结束后确认实际 WAV/WebM 上传，分析页只显示真实 submitted/processing/completed/failed。
5. 报告页检查 1 个亮点、最多 3 个改进、连续原话证据、保持原意改写、引用和“AI 练习反馈，非官方成绩”。发音无声学依据时必须为未评估。
6. 点击针对复练，确认新 session 与 retry_of_session_id，旧报告仍可访问。删除录音后确认对象不可访问，文本报告保留。
7. 实时模式：插话打断考官，旧音频应立即停止并发送 playback.stopped；正常播完应有 chunk/completed 回执。断网重连最多 3 次，失败后明确切换录音上传。
8. 第二个账号访问第一个账号的会话、报告和录音，均应失败。匿名直接 Data API 业务读取也应失败。
9. 桌面 1440/1600/1920 与手机 375/390 检查导航、热力图内部横滚、头像弹窗和无整页横向溢出。开启 reduced-motion 检查无自动位移。
10. 双击 `frontend/dist/index.html`，确认 file:// 官网、hash 路由、头像、收藏和本地演示可用；离线状态不显示为真实服务。
11. 复核 `git status` 无 `.env`、依赖、dist、音频或真实用户数据；运行 `python scripts/security_scan.py` 并记录结果。
