# #34 · L02 隔离试产交接

仅供 Learning Toolkit Markdown-only 单课输入，不是课程正文、Content Ready 记录或发布授权。

- `baseSha`：`b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee`。选题以同一快照的 Learning Plan、知识地图和 `course_map.py next` 为准。
- `sourceSha`：`78be98ad43752c007767bf1e66d4d8bd3e09ab59`（R0 Gate A）。该提交中的验收文档仍记「最终 Gate A 待完成」；最终验收记录从 `baseSha` 固定引用，记录所验收的源码 SHA。两提交的 `go.mod`、`cmd`、`internal`、`integration` 逐字节一致。本次复跑仅覆盖指定集成测试，不重新验收整个阶段。
- L02「消息角色、CallID 与完整工具组」，运行机制型，R0 / K1。单元前置 L01 v1.0（已发布），知识前置 K0。目标是能手推第二轮消息并辨别错 ID、半组；不重复讲 L01 的整体比较，不扩讲 L04 的预算算法。
- 制作仅限 L02 新 Markdown。既有 L02 HTML 候选与审查只供核实历史范围，不迁移正文、图或回放。保留正式 L01、manifest、入口、STATUS 和 Runtime；不构建 HTML，不启动调度。

## 可核查工程证据

| 原件 | 本课用途 |
| --- | --- |
| `internal/model/model.go:25–57` | `Call.ID` 与 `Message.ToolCallID` 是不同字段。用 `Request` / `Response` 说明 `Model.Generate` 的输入输出边界。 |
| `internal/runtime/driver.go:60–101,104–141` | 在一次 `Run` 内创建历史；复制已接纳消息供模型读取，调用 Generate；预检后调用固定读取函数；读取及结果检查成功后一起接纳 proposal 和 result，然后进入下一轮。`ToolAttempts` 在调用前递增，历史接纳在后，二者不等价。 |
| `internal/runtime/protocol.go:48–92` | assistant 输入不允许填写任何非空 `ToolCallID`，即使与 `Call.ID` 相同；proposal 与 final 的字段约束互斥。`cloneMessage` 同时复制调用及其原始参数。 |
| `integration/runtime_test.go:40–98,120–143,167–185` | `R0-X01A`：真实固定文档，两次 Model、一次读取，第二轮的已接纳历史为 user → assistant(c1) → tool(c1)。`R0-X02` 错 ID 变体是模型自行填结果 ID，在读取前拒绝，1／0，只有 user 被接纳。重复 ID 变体在第二轮拒绝新提议，2／1，首次接纳的完整组仍保留。 |
| `docs/architecture/stages/R0-Acceptance.md`、`docs/architecture/engineering/examples/r0-accepted.json` | 固定验收事实、实验适用范围、唯一 Driver 和历史所有权。不宣称持久化、可恢复或 R1 多工具能力。 |
| `docs/course-v2/toolkit-profile/r0-l02-go.txt` | 本次 Darwin arm64 / Go 1.27.4 的固定源码集成测试原始输出。在固定 R0 归档根、禁止网络的进程执行 `GOTOOLCHAIN=go1.27.4 GOPROXY=off GOSUMDB=sum.golang.org GOFLAGS=-buildvcs=false go test -count=1 -v ./integration -run 'TestR0X(01A|02)'`。仅三个目标顶层测试通过，不外推到完整 Gate A。 |

先令读者预测第二轮请求、调用次数及累计接纳历史，再给真实测试对照。将未执行的半组或读取后未接纳情形明确标为推演，不能当作新的实测场景。理解验收含一个新的无代码迁移问题，答案置于正文末尾。正文不嵌入完整实现，源码链接固定到 `sourceSha` 的路径与行号。
