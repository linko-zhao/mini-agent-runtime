# Agent Runtime 累计参考实现

本目录保存历史 Day34 时点的可运行 Go 参考实现。它是 Runtime Architecture V2 的**待重构基线**，不是已验收的 V2 Runtime。根 cmd/internal 属学习者代码；两者使用共同根 go.mod，不导入或混用对方的类型。

## 实现概览

| Package | 当前实际职责 |
| --- | --- |
| internal/agent | Agent Loop、实际执行记录、批次预校验与执行、事件 |
| internal/model、model/openai | 中立消息协议、脚本模型与 HTTP 模型适配 |
| internal/tool | 工具注册、描述、适配、执行策略、可信主体与授权 |
| internal/tool/calculator、knowledge | 本地工具示例和离线 Store |
| internal/mcp、tool/mcptool | 内存 MCP 协议与 Runtime Tool 适配 |
| internal/runstate | 纯阶段状态机、内存 checkpoint、审批及恢复计划；尚未统一接入 Agent Loop |
| internal/assembly | 历史阶段的独立装配与验证宿主 |
| internal/contextview | 输入构建、窗口及压缩；未进入主模型调用路径 |
| internal/memory | 来源标注的摘要存储、读取与条件维护；未进入主执行路径 |
| integration | 当前跨组件测试矩阵 |

实际接口和行为见 [CONTRACTS.md](CONTRACTS.md)，工具契约映射见 [tool design](internal/tool/design.md)。完整审计、目标设计与迁移计划见 [docs/refactoring](../docs/refactoring/README.md)。

## 验证

从仓库根执行：

~~~sh
go run ./examples/cmd/demo
go run ./examples/cmd/knowledge
go run ./examples/cmd/access
go run ./examples/cmd/mcp
go run ./examples/cmd/mcpagent
go run ./examples/cmd/state
go test ./examples/...
go test -race ./examples/...
~~~

Demo 不连接真实 LLM 或真实 MCP 网络服务。普通测试与 race 的环境和真实结果需分别记录；历史测试通过不等于已具备生产恢复、精确一次语义或真实 Provider 集成。

## 已冻结的历史材料

完整旧 README、Day01–34 页面与代码附件、历史验证记录保留在 [归档分支](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)。旧目录与日更流程不再适用于 main。当前不改动 Go 源码和测试；后续重构仅在用户明确授权后依规划实施。
