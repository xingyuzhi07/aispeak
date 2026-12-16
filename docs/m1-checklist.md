# M1 基础与内容检查清单

## 已完成

- [x] `docs/architecture.md` 与 `docs/api-contract.md` 已按 PRD 冻结，无新增 P1 功能。
- [x] `0001_init.sql`、`0002_storage.sql`、`0003_feedback.sql` 已依次在 Supabase 执行。
- [x] public 共 14 张 P0 表，全部启用 RLS；共 8 条 public/storage 策略；`match_knowledge_chunks` 已创建。
- [x] `authenticated` 直接读取业务表被 `InsufficientPrivilegeError` 拒绝；生产业务访问继续经 FastAPI + owner 条件。
- [x] `recordings` 私有桶已配置 25 MiB 与音频 MIME 白名单。
- [x] FastAPI 6 项单元测试通过；`/api/v1/health/live`、`/api/v1/health/ready`、`/docs` 实测均返回 200。
- [x] Postgres 与 Redis ready 检查通过，未调用付费模型。

## 待完成

- [x] 真实 Supabase 邮箱注册/登录与 `/me` 读写通过：signup 曾成功创建用户，未确认登录被拒；admin 确认的一次性用户随后登录和 GET/PATCH 均通过，账号已清理。开发期邮件自动确认状态不得直接带入试点。
- [x] 自建题库校验与导入完成：10 套；guided published=6，缺音频 strict draft=4；published/current 过滤与 strict 音频规则通过。
- [x] IELTS/TOEFL rubric 快照无 `TODO_VERIFY`，不伪造官方措辞或 band 映射。
- [x] 至少 8 篇 P0 授权知识文档入库：实际 8 篇 16 块，重复运行写入 0、跳过 8；query 返回 6 条且带来源与分数。
- [x] 知识库批量 Embedding 已单独授权；实际使用 3 次调用（首次 SQL 参数失败、修正后批量入库、一次查询），未超过 9 次授权，未调用额外模型。
- [x] 前端保留本地演示降级，真实 Supabase 会话、服务状态和题库 API 已接入；浏览器确认无会话时显示“Supabase 已连接”与本地演示入口。
