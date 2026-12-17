# M5 硬化与发布检查清单

## 已完成

- [x] backend Dockerfile、.dockerignore、docker-compose（api/worker/redis 分进程）。
- [x] deploy/security/privacy/pilot/e2e 文档，生产不自动公开部署。
- [x] nosniff、DENY、CSP frame-ancestors、生产 HSTS middleware 与测试。
- [x] 秘密形状扫描脚本、50 并发健康检查脚本、RLS/Storage/上传/限流验收路径。
- [x] 后端 35 项测试与前端 23 项测试/构建通过。
- [x] 可见 Edge 使用独立 WAV 采集设备完成 M2 登录、题库、真实音量、上传、分析、报告与复练；真实额度 1/3 与两次实际 usage 一致。
- [x] 访问日志 ticket/token 脱敏回归测试通过；真实硬件静音被识别为 unscorable，不再被固定音量动画放行。
- [x] 50 并发短时健康检查：2645 次请求全部成功，P95=0.625s。
- [x] `security_scan.py` 未发现常见密钥、数据库密码或私钥形状。
- [x] Playwright 本机 Edge 12 项：离线深链/报告/profile、无 WebGL、1440/1600/1920/375/390、热力图横滚、20 次路由循环、麦克风拒绝与题库降级。
- [x] `backup_restore_preflight.py` 只读 backup 与隔离 restore 预检通过；未导出、创建数据库或恢复数据，不冒充真实备份恢复演练。
- [x] `docker_preflight.py` 静态 Dockerfile/Compose/.dockerignore 与本地变量名/lockfile 检查通过；本机无 Docker，未构建镜像。
- [x] 现有 4 套 draft 已由本地 Windows TTS 生成 16 个提示音频并发布，真实 `/questions` 返回 10 套；生成方式/来源/AI 辅助审题已记录，未生成剩余 40 套。
- [x] 新录音保留期为 30 天，每日过期清理任务与假存储测试通过；专用过期对象集成清理通过，未对现有录音执行清理。

## 待实际执行/发布门槛

- [ ] 50 条实时会话连续 30 分钟；当前只执行 50 并发短时健康检查。
- [ ] 可见浏览器实时插话/播放回执与断网重连；当前只完成实时开始/停止。
- [ ] 普通 Edge 真实硬件麦克风可用性；两次实测均为 -91 dB，WAV 测试设备不能替代真实硬件验收。
- [ ] 每考试 200 份校准样本、两名评分者与真实成本/预算。
- [ ] 真实移动设备、邮件验证、弱网、备份恢复与事故演练。
- [ ] 用户明确授权后的公开部署和 20–50 人试点。
