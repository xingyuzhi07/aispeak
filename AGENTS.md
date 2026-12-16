# AISpeak 长期协作规则

## 总指引与范围

- 任何改动前先阅读 `PRD.md` 的相关章节；PRD 是项目唯一总指引。实施手册与 PRD 冲突时以 PRD 为准，并在 `docs/progress.md` 记录差异与处理理由。
- 不擅自增加 P1/P2 功能，不用 mock、动画或本地数据冒充真实后端、真实评分、真实上传或云端同步。发现需求冲突先说明并记录；涉及停止条件时暂停等待用户输入。
- 保留现有前端演示与暖色视觉，不重写无关代码。真实服务未连接时必须明确显示本地演示或服务未连接。

## 固定技术栈与安全

- 前端：Vue 3 + TypeScript + Vite + Pinia + Vue Router；Three.js 用于程序化虚拟考官；`vite-plugin-singlefile` 用于离线单文件构建。
- 后端：Python 3.11 + FastAPI + Pydantic v2 + HTTPX / OpenAI SDK；Supabase Postgres / pgvector / Storage / Auth；Redis + arq；MOSS-Live 1.1；DeepSeek `deepseek-flash`；Embedding 默认 `BAAI/bge-m3`、1024 维。
- 不随意引入新框架或依赖。新增依赖必须符合 PRD 并说明必要性。
- 密钥只放 `backend/.env`、`frontend/.env` 或 Qoder 设置，绝不写入代码、日志、测试、文档或 commit。前端只允许 `VITE_SUPABASE_URL`、`VITE_SUPABASE_PUBLISHABLE_KEY`、`VITE_API_URL`；后端 secret 绝不下发前端。
- 所有业务数据访问必须绑定已验证的 `user_id`，保留 RLS、私有 Storage、上传白名单、限流、额度与成本硬停止。日志不得记录 Authorization、ticket、signed URL、完整音频、完整转写或模型隐式思维链。
- 官方考试 PDF 与未经授权内容不得整份提交或上架；只使用自建、授权或可证明许可的内容，并保存来源与 license。

## 自主执行与成本控制

- 只有用户定义的停止条件才暂停等待：密钥/账号/授权、系统安装或权限、不可逆外部副作用、未定义的商业决策、连续三次失败且需人工处理、上下文耗尽，或继续会触碰安全/版权/费用红线。
- 其他事项自行决策、实现、验证并记录，不为常规确认打断用户。能先做不依赖阻塞项的工作就先完成。
- 调用付费模型或接口只用最小样本，先估算成本并记录实际 model、token/usage；不批量刷调用，不把限时免费当作长期成本依据。

## 每个任务的收尾流程

1. 运行相关测试与构建并确认通过：前端 `npm run test`、`npm run build`；后端按阶段运行 `pytest`、契约或集成测试。
2. 在 `PRD.md` 末尾「变更记录（Changelog）」追加递增版本行，包含日期、类型、摘要、涉及文件和真实验证方式；同时更新 PRD 正文对应章节，不能只写变更记录。
3. 将做了什么、改动文件、运行/验证方式、遗留问题和下一步追加到 `docs/progress.md`。
4. 在项目根目录 `git status` 检查暂存范围，确认没有 `.env`、`node_modules`、`dist`、日志或密钥被跟踪；一个任务一个 commit，使用 Conventional Commits。
5. 提交后运行 `git log --oneline -3` 与 `git show --stat HEAD` 核对，并在汇报中给出短哈希。
6. 未经用户明确指令，不执行 `git push`、`git reset --hard`、`git rebase` 或其他改写历史操作；不使用 `--no-verify` 跳过检查。

## 汇报与续接

- 使用通俗中文说明改了哪些文件、为什么、怎样亲手验证、测试结果、commit 短哈希和下一步；报错先说原因与排查顺序。
- 每阶段开始先读 `docs/progress.md`，确认上一阶段退出条件；按手册 0.3 的顺序推进 M0→M5，不跳过真实 M0 验证。
- 上下文将满或对话结束时，停止开新工作，更新 PRD 变更记录与 `docs/progress.md`，提交当前可验收工作，并留下可直接粘贴的续接说明。下次先读本文件、PRD 和 progress，从断点继续。
