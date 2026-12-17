# M2 离线闭环检查清单

## 已完成

- [x] `POST /sessions` 从 published/current 题目创建服务端规则快照，支持严格模式校验和 Idempotency-Key 重试。
- [x] `POST /responses/{id}/upload-url` 由服务端生成用户/会话/响应路径，签发一次性上传 token。
- [x] 使用官方 Supabase SDK 实际上传 16kHz WAV；token 不打印、不提交。
- [x] `submit` 通过 admin SDK 下载并校验真实对象大小和 SHA-256，更新 response/session 并创建唯一 analysis job。
- [x] 重复创建和重复 submit 均返回同一结果；第二用户访问会话返回 404。
- [x] `0004_recording_upload_state.sql` 支持上传前占位、上传后真实元数据；当前 queued/processing 不冒充分析完成。
- [x] 后端 13 项测试通过；真实两用户、存储、Redis enqueue 联调通过。

## 待完成

- [x] arq worker 条件抢占、重复消息幂等、补偿投递与 dead-letter：真实任务完成，重复报告不重复写入，删除后停止。
- [x] ffprobe 真实格式/时长/音量质检，unscorable 路径：真实 WAV 与无效字节测试通过。
- [x] 独立 ASR 适配器与最终转写：faster-whisper small 已在本地下载并真实转写英文 WAV，文本与测试语音一致；Mock 仅用于单元测试。
- [x] RAG + DeepSeek 最小真实分析：1 次检索、1 次分析及按需修复；真实报告 1 个亮点、3 个改进、6 条引用，输入 1514、输出 701 tokens，evidence 与引用白名单合法。
- [x] 报告、历史、失败重试、复练不覆盖旧报告、录音删除与过期处理：真实报告复练通过，删除录音后文本报告仍可访问。
- [x] 前端设备检测→录音→上传→真实状态轮询→报告→复练，保留本地演示降级：实现与类型检查通过。
- [x] M2 主链路可见 Edge 验收：独立 Chromium WAV 采集设备完成登录→6 套真实题库→实际音量检测→35 秒 WebM 上传→异步分析→真实报告→复练报告；原报告与复练报告均保留，复练 `retry_of_session_id` 正确。
- [x] 浏览器暴露问题已修复：`/practice/new` 避免题目/会话 UUID 混淆；WebM 缺元数据时长时使用解码时间戳；arq 每次尝试使用新执行 ID；复练题型/模式/提示取服务端会话。
- [x] 两次真实报告均为 1 个亮点、3 个改进、6 条引用；DeepSeek 分别输入 1573/输出 658、输入 1565/输出 678 tokens；真实额度侧栏显示剩余 1/3。
- [x] 普通 Edge 真实硬件两次录音均为 -91 dB，按 unscorable 处理；设备页已改为 AnalyserNode 实际音量检测，不再用固定数组冒充音量。真实硬件可用性仍未通过，不能用 WAV 测试设备替代该项硬件验收。
