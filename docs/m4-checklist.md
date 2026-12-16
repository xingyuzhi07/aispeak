# M4 质量、成本与埋点检查清单

## 已完成

- [x] 免费额度：每月 3 次完整分析、2 次各 5 分钟实时体验，超限返回 429。
- [x] user 维度 60 秒窗口限流，覆盖会话、上传和 realtime ticket。
- [x] `analytics_events` 启用 RLS 并撤销 anon/authenticated 直接权限；只保存白名单属性，不存原始音频、完整转写或邮箱。
- [x] practice_started/practice_submitted/report_completed/report_viewed/retry_started/recording_deleted/feedback_rated 已接入。
- [x] 检索金标 10 条：Recall@5=100%（10/10），MRR=0.9500。
- [x] 成本脚本按 usage_events 汇总；当前测试用户级联删除后无 retained usage，明确不伪造金额或毛利。
- [x] 校准脚本仅在有人工仲裁分与模型分时计算 MAE、容差一致率、Spearman 和 bias；空样本明确拒绝宣称闸门通过。
- [x] 后端 31 项测试与前端 23 项测试/构建通过。

## 质量边界

- 未达到 PRD §6.7 的每考试 200 份匿名授权样本、两名合格评分者与人工间基线，不能宣称官方估分或评分上线闸门通过。
- 单价和真实账单未审核前，不估算金额；后续由成本报告读取 cost/currency，而非写死“免费”。

## 待完成（M5）

- [ ] 50 并发健康检查与容量记录，部署、隐私、安全、浏览器和最终验收。
