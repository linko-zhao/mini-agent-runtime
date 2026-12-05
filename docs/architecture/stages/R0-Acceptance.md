# R0 · Gate A 验收记录

验收日期：2026-12-05（北京时间）。R0 通过 Gate A，以下完整 SHA 作为后续课程的工程基线。

| 项目 | 值 |
| --- | --- |
| 已验收基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 本地验证的源码提交 | `c2eb890e549a39911880942c13b2cfb328b670f2` |
| 开工时远端 main | `b9e879d1bfd5b1c9a91aa9d0d9f37cd6dca1e78d` |
| 平台 | Linux amd64，GCC 14.2.0，glibc 2.41 |
| Go 工具链 | `go1.27.4`，`GOTOOLCHAIN=local`，race 使用 `CGO_ENABLED=1` |
| 根 module | `github.com/linko-zhao/mini-agent-runtime`，`go 1.27.0`，仅标准库 |
| 正常场景 | `R0-X01A`，文档 ID `security-policy`，调用 ID `c1` |

## 本地命令与结果

| 命令 | 结果 |
| --- | --- |
| `go version` 与 `go env` | 退出 0，确认 Go `1.27.4`、`linux/amd64`、`gcc`、`local` |
| `gofmt -l cmd internal integration` | 无输出，退出 0 |
| `go list -m all` | 只返回根 module，退出 0 |
| `go test -count=1 ./...` | 协议单测和集成套件通过，退出 0 |
| `CGO_ENABLED=1 go test -race -count=1 ./...` | 协议单测和集成套件通过，退出 0 |
| `go vet ./...` | 无诊断，退出 0 |
| `CGO_ENABLED=0 go build -o "$out/runtime" ./cmd/runtime` | 构建通过，退出 0 |
| 空环境下运行 CLI 并跟踪网络系统调用 | 正常路径退出 0，跟踪文件为空。空查询退出 1，标准输出为空 |

离线验证运行在空环境下，使用 `strace -f -qq -e trace=network -e signal=none -e inject=socket,connect:error=ENETUNREACH` 跟踪 CLI 正常路径。输入 `Agent 安全规范要求什么？`，标准输出为：

```text
安全规范要求：发布前必须由人工审核；工具建议不是执行授权。
```

空查询的标准错误为 `invalid_input: expected a non-empty UTF-8 input`。

## GitHub Actions

远端 `main` 的已验收基线在 `ubuntu-24.04` 上通过了工具链、格式、普通测试、race、vet 和构建检查。该基线与本地验证提交相比只有文档变更。[R0 工作流运行](https://github.com/linko-zhao/mini-agent-runtime/actions/runs/47476998051)

核验了唯一 Driver 和固定只读工具的源码，与 R0-X01A/B、X02–07 的实际结果一致。两个远端归档引用与开工记录一致，原个人工作区保持隔离。验收未发现阻断项。

## 行为证据

| 场景 | 测试断言 |
| --- | --- |
| R0-X01A、R0-X01B | 正常闭环调用 Model 两次、真实文档读取一次。第二轮消息顺序为 user → assistant proposal `c1` → tool result `c1`。替换 fixture 会改变最终答案。直接 final 调用 Model 一次、Tool 零次。 |
| R0-X02 | 非法角色、结束类型、工具、参数和重复调用 ID 都以 protocol 错误停止，零新增工具调用。 |
| R0-X03、R0-X04 | 模型、工具及字节预算按实际调用计数；耗尽时保留完整历史。请求、响应、结果均覆盖边界值与超限的断言。 |
| R0-X05 | 覆盖预取消、模型内取消、工具内取消、截止时间和依赖错误，验证终止与原因。 |
| R0-X06 | 模型修改收到的请求、调用者修改返回结果均无法污染运行事实；并发 Run 通过 race 测试。 |
| R0-X07 | CLI 返回真实 fixture 内容、空输入退出 1、缺少参数退出 2。 |
| AST/import 审查 | 生产代码只有一个 `Generate` 调用点，位于 Driver。Model 和文档实现无 Runtime 依赖。 |

R0 的模型为确定性脚本，调用的是固定进程内只读文档。真实 Provider、MCP、持久化和显式状态由后续阶段规格覆盖。macOS 与 Windows 未运行验证。阶段标签和课程 Gate B 仍需各自授权。

[R0 规格](R0.md) · [设计与启动授权](R0-T0.md)
