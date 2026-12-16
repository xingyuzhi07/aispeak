# M5 硬化与发布检查清单

## 已完成

- [x] backend Dockerfile、.dockerignore、docker-compose（api/worker/redis 分进程）。
- [x] deploy/security/privacy/pilot/e2e 文档，生产不自动公开部署。
- [x] nosniff、DENY、CSP frame-ancestors、生产 HSTS middleware 与测试。
- [x] 秘密形状扫描脚本、50 并发健康检查脚本、RLS/Storage/上传/限流验收路径。
- [x] 后端 32 项测试与前端 23 项测试/构建通过。
- [x] 50 并发短时健康检查：2645 次请求全部成功，P95=0.625s。
- [x] `security_scan.py` 未发现常见密钥、数据库密码或私钥形状。

## 待实际执行/发布门槛

- [ ] 50 条实时会话连续 30 分钟；当前只执行 50 并发短时健康检查。
- [ ] 可见浏览器 M2/M3 全流程和实时打断/重连。
- [ ] 每考试 200 份校准样本、两名评分者与真实成本/预算。
- [ ] 真实移动设备、邮件验证、弱网、备份恢复与事故演练。
- [ ] 用户明确授权后的公开部署和 20–50 人试点。
