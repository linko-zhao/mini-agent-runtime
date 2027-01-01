# MAR 三案隔离推演与源码保真

本页是独立的合成诊断样例。尝试次数和接纳历史用于手工推演，课程正式状态与工程验收须按各自原件核定。

## 推演工作台

问题：尝试已经发生时，消息何时进入接纳历史？选择场景后，先预测模型和工具的尝试次数，再单步或播放。可在后台暂停，也可复位重新推演。

[下载三案数据](./scenarios.json)

## 静态推演

- MAR-B-DIRECT 推演。模型立即返回最终回答。先记模型尝试，再接纳最终回答。
- MAR-B-TOOL 推演。模型提议读取文档，读取成功。工具尝试已计数，接纳提议和结果后再发第二次模型请求。
- MAR-B-READ-FAIL 推演。读取操作报错。观察尝试计数与接纳历史的差异，再核结果。

可用固定提交下的 [Driver 源码第 60 至 140 行](https://github.com/linko-zhao/mini-agent-runtime/blob/c72c94ee1ebf4b19af817471736e9bac6634649b/internal/runtime/driver.go#L60-L140) 复核边界。

### 参考答案

- MAR-B-DIRECT：模型 1 次，工具 0 次。用户消息 → 最终回答。
- MAR-B-TOOL：模型 2 次，工具 1 次。用户消息 → 工具提议 → 工具结果 → 最终回答。
- MAR-B-READ-FAIL：模型 1 次，工具 1 次。读取尝试已计数，结束历史只含用户消息。

## 源码保真

原件下载保留原始字节。预览显示采用约定的解析文本，源码复制按 MAR 原件契约核对。

- [one-lf.txt](./sources/one-lf.txt)
- [two-lf.txt](./sources/two-lf.txt)
- [no-lf.txt](./sources/no-lf.txt)
- [crlf.txt](./sources/crlf.txt)
- [unicode.txt](./sources/unicode.txt)
- [spaces.txt](./sources/spaces.txt)
- [interior.txt](./sources/interior.txt)

## 检查提示表

| 场景 | 预期观察 | 现场记录 | 首步门禁 | 终态证据 | 末列核对 |
| --- | --- | --- | --- | --- | --- |
| 三案隔离推演 | 控件保持身份 | 记录滚动及键盘状态 | 首帧前仍锁定答案 | 终态焦点到复位 | 可滚到末列 |
