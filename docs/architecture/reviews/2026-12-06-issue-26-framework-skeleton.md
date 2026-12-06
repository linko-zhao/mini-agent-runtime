# Issue #26 · Go 工程骨架与最小贯通验证记录

日期：2026-12-06｜类型：现有骨架工程验证，不是新阶段 Gate A/B｜Issue：[#26](https://github.com/linko-zhao/mini-agent-runtime/issues/26)

## 基线、授权与结论

| 项目 | 事实 |
| --- | --- |
| 开工 main | `be639e0eed2dccff11122f8fd9c60fc46e2848a4`，包含 Issue #21/#24 的 Design baseline 与 Issue #25 治理基线 |
| R0 Gate A 固定基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 开工实现一致性 | `go.mod`、`cmd`、`internal`、`integration`、`.github/workflows/r0.yml` 相对 R0 固定基线无差异 |
| 本次授权范围 | Issue #26 允许必要的骨架、组装、架构约束和验证改动；已有骨架足够时不做无益重构 |
| 实际结论 | 现有根 module、唯一 CLI/Driver、最小包和集成测试已经满足本 Issue；不修改 Go/CI，不新增包或 Interface |
| 非范围 | R1–R7 能力、课件、发布、标签、个人工作区、归档和自动化 |

本记录是当前骨架的验证与 Gap 证据，不改变 [R0 Gate A](../stages/R0-Acceptance.md) 的历史结论，也不把后续目标设计标成已实现。

## 当前组装、唯一入口与依赖方向

- 根 `go.mod` 定义唯一 module `github.com/linko-zhao/mini-agent-runtime`，最低 Go `1.27.0`，当前只有标准库依赖。
- [`cmd/runtime/main.go`](../../../cmd/runtime/main.go) 是唯一 CLI composition root：组装 `model.Scripted`、`document.Read`、`DefaultLimits`，调用同一个 `runtime.Driver.Run`；没有第二个执行 loop。
- [`internal/runtime/driver.go`](../../../internal/runtime/driver.go) 持有每次 Run 的私有 history、CallID 集合和 attempt 计数，是唯一生产 `Model.Generate` 调用点。同步 CLI 直接调用 Driver；后续 Scheduler、Recovery、Evaluation 必须复用这一公共入口。
- `runtime` 只向下依赖 `model` 与 `document`；`model`、`document` 不 import 其他项目包。中立协议、具体模型和固定只读文档没有反向依赖 Runtime。
- [`integration/architecture_test.go`](../../../integration/architecture_test.go) 用 AST/import 断言上述依赖方向和唯一 `Generate` 调用点；行为与 CLI 测试均通过公共 Driver 或真实构建产物观察，不读取私有运行状态。
- 单一 CLI 下不提取 `internal/host`。只有出现第二个真实入口且组装逻辑重复时才提取；Safety 同理先就近实现，不预建万能包。

## 目标目录与当前目录差异

“规划”仅表示 [Runtime Plan §8.1](../../refactoring/02-Runtime-Architecture-V2-Plan.md) 允许的未来位置，不是创建授权或实现证据。

| 路径 | 当前事实 | 引入条件 / Gap |
| --- | --- | --- |
| `go.mod` | **存在**：根 module，stdlib-only | 后续真实依赖按对应 ADR/stage spec 审查，不建每日 module |
| `cmd/runtime` | **存在**：唯一离线 CLI/Host 组装 | 新入口复用同一 Driver；有真实重复组装后再考虑 Host 提取 |
| `internal/model` | **存在**：中立 Message/Request/Response、Model、Scripted | R1b 保持中立协议，不让 Provider wire DTO 渗透 |
| `internal/document` | **存在**：R0 固定进程内只读实现 | R1a 把能力迁入统一 Tool 路径并删除冗余旧调用，不保留平行 Tool 框架 |
| `internal/runtime` | **存在**：唯一 Driver、协议校验、预算、取消和错误分类 | R2 原位接显式 RunState，不复制 Runtime |
| `integration` | **存在**：R0 行为、CLI 和架构测试 | 后续从同一公共行为/CLI 缝扩展，并保留历史回归 |
| `.github/workflows/r0.yml` | **存在**：格式、普通测试、race、vet、build | 新阶段按真实故障矩阵扩展，不因目录齐全增加空检查 |
| `docs/architecture` | **存在**：ADR、阶段规格、验收和设计审查 | 后续增量记录固定 SHA、真实结果和未验证项 |
| `internal/tool` | **不存在** | R1a 有 Registry/Executor、多工具、整批预检和授权的真实主链路时创建 |
| `internal/model/provider` | **不存在** | R1b 完成 Provider 选型并有真实 Adapter 调用者时创建 |
| `internal/mcp` | **不存在** | R1b 固定 MCP 协议/transport/SDK 后创建；不得先于选型建空接口 |
| `internal/runstate` | **不存在** | R2 在 R1a+b 后物化 State/Event/纯 reducer；R0/R1 保持局部事实 |
| `internal/lifecycle` | **不存在** | R3 pause/approval/resume，随后 R4a/b/c 按 Store、效果恢复和所有权分段引入 |
| `internal/observe` | **不存在** | R2 有已提交事件投影需求时引入；R6 再增加 trace/metrics，不做第二事实源 |
| `internal/contextview` | **不存在** | R5a 有 owned ModelInputView、完整消息组和输入预算实现时创建 |
| `internal/memory` | **不存在** | R5b 在 scope/source/TTL/generation 决策后创建，不提前成为权威历史 |
| `internal/scheduler` | **不存在** | R6 有有界队列/worker/背压需求时创建，worker 仍调用同一 Driver |
| `internal/evaluation` | **不存在** | R7 有固定数据集、评分器和质量门禁时创建；现有 Go tests 不冒充该平台 |
| `deploy` | **不存在** | R7 按真实部署目标加入制品、配置、升级和回退资产 |
| `internal/host`、`internal/safety` | **不存在，且非预定必建目录** | 只有真实调用者与共享语义稳定后才提取；当前创建属于过度设计 |

当前不存在上述规划包是符合阶段的 Gap，不是本 Issue 的阻断缺陷。本次没有创建空目录、无实现 Interface、假成功 stub 或第二套 Runtime。

## 后续模块的测试接入方式

| 模块 | 工程前置 | 最小测试缝与历史约束 |
| --- | --- | --- |
| Tool / R1a | R0；独立 increment/stage spec、授权和必要 ADR | 通过 `Driver.Run` 验证多工具与真实效果；整批非法零 I/O、可见/授权/执行分离；保留唯一 Generate 与 R0 回归 |
| Provider、MCP / R1b | R1a；Provider/MCP 协议、transport、SDK 选型 | Adapter 测试覆盖 wire/usage/错误映射；集成仍从同一 Driver 观察，未知远端结果 fail-closed，不新增第二协议或 loop |
| RunState、Observe / R2 | R1a+b；State/Event、reducer、attempt/Unknown 决策 | reducer 纯转换单测加 Driver 公共行为集成；非法转移无写入，迟到/部分结果隔离；观察投影不控制运行 |
| Lifecycle/HITL / R3 | R2；审批绑定、命令幂等和内存 Store 决策 | 从 Driver 的暂停/恢复公共入口验证重复、撤销、拒绝和取消；等待释放执行资源，撤权零新增效果 |
| Recovery / R4a/b/c | 前一子阶段；事务 Store、intent/receipt、claim/epoch 等各自 ADR | 真重启、损坏 schema、ACK、crash window、Unknown hold、stale owner 测试；不能用单进程模拟冒充恢复证据 |
| Context / R5a | R4c；输入预算和摘要决策 | 通过 Model 收到的 owned view 验证完整 turn/group、来源与超限零主模型；辅助 I/O 独立计量 |
| Memory / R5b | R5a；scope/store/TTL/generation 决策 | 公共运行行为加 Store fixture 验证污染、ABA、跨租户和维护失败；Memory 不反写已提交事实 |
| Scheduler / R6 | R5b 与 R4c 所有权语义；队列、worker、lease 决策 | 从 Host Submit 验证背压、竞争、取消、稳定归并和隔离；所有 worker 复用同一 Driver |
| Evaluation、Deployment / R7 | R6；数据集、SLO、威胁模型和部署目标决策 | 固定 fixture 通过公共 Interface 驱动；真实版本迁移/回退演练，不把 CI 绿灯当生产 SLO |

每个增量仍须重新确认最新 main、前置验收、详细 spec、授权和可写路径。技术前置满足不自动授予实现、发布、标签或自动化权限。

## R0 行为保持矩阵

本次完整普通与 race 套件实际通过，覆盖如下既有公共行为：

| 验收行为 | 公共测试缝与断言 |
| --- | --- |
| 正常读取 | `TestR0X01A_ReadDocument`：Model 2 次、Tool 1 次、history 4 条；替换 fixture 会改变 final |
| 直接 final | `TestR0X01B_DirectFinal`：Model 1 次、Tool 0 次、history 2 条 |
| 非法提案 | `TestR0X02_InvalidProposal`：角色、finish、工具、参数等非法时 Model 1 次、Tool 0 次、history 1 条；重复 ID 的后续场景单独验证 |
| 调用额度不足 | `TestR0X03_CallBudgets/no_next_model`：Model 1 次、Tool 0 次并返回 `ErrBudget`；其余额度组合也覆盖实际 attempt 和完整 history |
| 字节、取消与依赖失败 | `TestR0X04_ByteBudgets`、`TestR0X05_*`：边界值、超限、取消、deadline、Model/Tool 错误分类 |
| 请求间隔离与所有权 | `TestR0X06_MessageAndRunOwnership`：并发 Run、Model 修改输入、调用者修改结果均不污染后续运行；race 套件通过 |
| 唯一主 Generate 与依赖方向 | `TestR0ProductionArchitecture`：生产代码仅 `internal/runtime/driver.go` 一个 Generate 调用点；Model/Document 无项目内反向依赖 |
| 真实 CLI | `TestR0X07_CLI`：离线构建真实二进制；正常、空输入和缺少参数分别验证 stdout/stderr/exit code |

## 真实验证命令、工具链与结果

本机系统工具链为 `go1.25.14 darwin/arm64`，低于根 module 最低版本。本次显式选择并下载 `go1.27.4`，随后设置 `GOPROXY=off`；没有静默切换工具链。平台为 macOS `darwin/arm64`，C 编译器为 `clang`，race 使用 `CGO_ENABLED=1`。

实际执行的核心命令：

```sh
GOTOOLCHAIN=local go version
GOTOOLCHAIN=go1.27.4 go version
export GOTOOLCHAIN=go1.27.4 GOPROXY=off
go env GOOS GOARCH CC GOTOOLCHAIN
go list -m all
format=$("$(go env GOROOT)/bin/gofmt" -l cmd internal integration)
test -z "$format"
go test -count=1 ./integration -run '^TestR0ProductionArchitecture$'
go test -count=1 ./integration -run '^TestR0X07_CLI$'
CGO_ENABLED=1 go test -race -count=1 ./...
go vet ./...
CGO_ENABLED=0 go build -o "$out/runtime" ./cmd/runtime
sandbox-exec -p '(version 1)(allow default)(deny network*)' \
  "$out/runtime" 'Agent 安全规范要求什么？'
go test -count=1 ./...
```

| 检查 | 真实结果 |
| --- | --- |
| R0 固定基线比较 | `git diff --exit-code 78be98ad43752c007767bf1e66d4d8bd3e09ab59 HEAD -- go.mod cmd internal integration .github/workflows/r0.yml` 在开工 HEAD 退出 0 |
| 工具链与 module | 显式选择 `go1.27.4` 退出 0；`go list -m all` 只输出根 module |
| gofmt | `cmd`、`internal`、`integration` 无未格式文件，退出 0 |
| 架构单文件测试 | `integration` 通过，约 0.433s，退出 0 |
| CLI 单文件测试 | `integration` 通过，约 0.591s，退出 0 |
| race 全套 | `integration` 与 `internal/runtime` 通过，其余包无测试文件，退出 0 |
| vet | 无诊断，退出 0 |
| CLI build | `CGO_ENABLED=0` 构建成功，退出 0 |
| 禁网离线 smoke | `sandbox-exec` 明确 `deny network*` 后正常路径退出 0；stdout 为 `安全规范要求：发布前必须由人工审核；工具建议不是执行授权。` |
| 普通全套 | 最后执行 `go test -count=1 ./...`；`integration` 约 0.301s、`internal/runtime` 约 0.263s，其余包无测试文件，全部退出 0 |

CI 文件保持 R0 固定基线：GitHub Actions 在 `ubuntu-24.04` 使用 Go 1.27.4、`GOTOOLCHAIN=local`、`GOPROXY=off`，执行格式、普通测试、race、vet 和 build。本次没有修改或重新触发远端工作流。

## 双轴审查与修正

固定点为开工 SHA `be639e0eed2dccff11122f8fd9c60fc46e2848a4`，Standards 与 Spec 两个独立审查均覆盖完整提交 diff。

| 轴 | 发现 | 修正 |
| --- | --- | --- |
| Standards | P2：STATUS 的可变相对链接未把“已复验”结论绑定到完整结果 SHA | STATUS 改用固定 SHA 的证据链接，并在本记录列出结果提交 |
| Spec | P2：记录把提交 SHA 推迟到未来回复，未在交付物中满足记录要求 | 记录实际验证结果提交；最终回复另给出包含审查修正的 HEAD SHA |

两轴均未发现 Go 行为错误、scope creep 或适用的代码 smell；没有 R1–R7 实现、空包、课件、标签或自动化改动。

## Gap、未验证项与后续依赖

- 当前仍只有 R0 Accepted；真实 Provider、通用 Tool/MCP、显式 State、Lifecycle/Recovery、Context/Memory、Scheduler、Observe、Evaluation 和生产 Deployment 均未实现，也未在本 Issue 验证。
- 新增本地证据仅覆盖 macOS arm64；没有新增 Linux 或 Windows 本地运行。R0 的 Linux 历史证据不变，本次文档提交不宣称新的远端 CI 通过。
- 禁网 smoke 证明本次构建的正常 CLI 路径在拒绝网络时仍成功，不证明未来 Provider/MCP 的离线行为或生产网络安全。
- 未创建或移动阶段标签，未改课件、归档、个人工作区或自动化，未宣称整个 R0 之外阶段通过 Gate A/B。
- 后续能力由 [Issue #23](https://github.com/linko-zhao/mini-agent-runtime/issues/23) 按 R1a → R1b → R2 → R3 → R4a/b/c → R5a/b → R6 → R7 推进；最近的 R1a 仍需独立详细规格、必要 ADR、实施授权和真实验证。

## 改动文件与交付 SHA

- `docs/architecture/reviews/2026-12-06-issue-26-framework-skeleton.md`（本记录，新增）
- `STATUS.md`（增加固定 SHA 的骨架验证证据索引；实现状态仍为仅 R0 Accepted）
- Go、`go.mod`、CI：**无改动**

| 项目 | 完整 SHA |
| --- | --- |
| 验证结果提交 | `7453ec381d8e41d8a3b6259d9a70f953da8a2c22` |

审查修正只固定上述结果 SHA 并记录审查，不改变验证命令、结果或结论。本 Issue 不代替后续工程、课程发布或调度授权。
