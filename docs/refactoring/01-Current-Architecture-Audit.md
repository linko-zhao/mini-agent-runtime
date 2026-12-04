# 01 · Current Architecture Audit

> **历史审计说明（Greenfield 决策后）**：以下原文记录旧 Day34 工程的实际事实与风险。main 已移除所有旧 Go 代码、模块及课件；原实现与审计时点保存在归档分支。本文不作为新 Runtime 的接口、实现、测试或课程设计依据；现行方案见 [02 新架构](02-Runtime-Architecture-V2-Plan.md)、[03 新课程](03-Learning-System-V2-Plan.md)、[04 从零实施路线](04-Refactoring-Roadmap.md)。

**Mini Agent Runtime｜当前架构审计**

审计日期：2026-12-04（北京时间）｜状态：已完成只读源码审计，待设计审查  
仓库：[linko-zhao/mini-agent-runtime](https://github.com/linko-zhao/mini-agent-runtime)  
审计基线：[e3feaadaa0d013dc5e2785ab384a87a526ff6c8e](https://github.com/linko-zhao/mini-agent-runtime/tree/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e)

> 结论：这不是一个需要全部重写的项目。现有 Model、工具、MCP 及状态管理知识点具有真实的局部价值；真正的问题是阶段性实验没有被收敛为一个持续演进的运行时。优先统一状态所有权和执行入口，再接入生命周期与上下文能力。

## 1. 审计范围、方法与证据等级

- 获取远端 main HEAD，使用只读浅克隆固定提交；核对工作树，未执行 commit、push、issue 更新或根目录学习者代码变更。
- 审查 examples 全部目录、53 个非测试 Go 文件、34 个测试文件的符号和依赖，阅读实际核心实现、入口、关键测试场景、README 与 CONTRACTS。测试函数定义共 168 个（不是子用例总数）。
- 用 go list 检查实际生产 Package 依赖；运行 examples 所有普通测试与六个离线 Demo；尝试 race 两次。
- 课程文件只检查正式命名、版本索引与首页链接，确认发布进度；不读取旧 HTML 讲义、CSS、模板作为新课程设计依据。源码说明仅用于架构审计。
- 本文使用 **已确认**（实际源码、测试或远端记录）、**推断**（根据证据推导的工程风险）、**未验证**（缺环境或范围外）区分结论。示例中的 Fake 不代表生产能力。

### 1.1 仓库基线

| 项目 | 实际状态 |
|---|---|
| 分支 / SHA | main / e3feaadaa0d013dc5e2785ab384a87a526ff6c8e |
| Go 模块 | 根 go.mod，module github.com/linko-zhao/mini-agent-runtime，go 1.22.2 |
| examples | 53 个生产 Go 文件、34 个测试文件；6 个 cmd |
| 独立生产 Package | cmd 6，internal 12（含 model/openai、tool 子包）；另有 integration |
| 学习者代码 | 根 internal/、cmd/ 不属于本次改造目标 |
| 正式进度 | Day01–Day34 连续，索引 34 项，所有 preferred 链接在首页出现且 canonical 文件存在 |
| 历史新版 | Day15/29 的 -v2 页面不算新日；Day34 为 native-v2 |
| 下一历史未发布日 | Day35；仅是历史轨道的事实，不是新课程的迁移编号 |

### 1.2 Issue 与最近三批变更

远端 closed issues 列表实际只有 #2、#3；#1 是仍开放的总 Epic，#10 是仍开放的 examples 架构专项。用户提到的“三个已处理 Issue”不能解释为三个已关闭 Issue；可核对到三批实际相关提交。没有关闭任何 Issue。

| 记录 | 实际状态与变更 | 对 V2 重构的约束 |
|---|---|---|
| [#1](https://github.com/linko-zhao/mini-agent-runtime/issues/1) | open；原教学迁移 Epic，历史 V2 批次仍在其计划中 | 该计划与本次 greenfield 方向不同。后续经用户确认更新/冻结旧计划；本次不修改 Issue，不继续批次 |
| [7b13155](https://github.com/linko-zhao/mini-agent-runtime/commit/7b131553c8493d731ccdc00aa0b0a4f0bdb0a8a7) | 设计系统正式化；只涉及教学文档、历史样板及其资源，无 examples 代码 | 历史资源保持原样；不得复制布局、模板或 CSS 作为新课件基础 |
| [#2](https://github.com/linko-zhao/mini-agent-runtime/issues/2) / [e63fc39](https://github.com/linko-zhao/mini-agent-runtime/commit/e63fc3987e1db04854a24b24414fe1d696057d12) | closed；索引、发布一致性和验证门禁、首页，不涉及 examples | 保留旧版本 URL 和日序；新体系另建独立索引，不复用旧课件设计 |
| [#3](https://github.com/linko-zhao/mini-agent-runtime/issues/3) / [e3feaad](https://github.com/linko-zhao/mini-agent-runtime/commit/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e) | closed；Day34 手动首发、测试与附件；examples 新增 memory/update.go、update_test.go | 原任务只暂停；保留这一最新内存更新的行为，不能误宣称已接进 Runtime |
| [#10](https://github.com/linko-zhao/mini-agent-runtime/issues/10) | open；架构连接性研究，有明确“不直接改源码”边界 | 当前规划满足其审计方向，但不得自行关闭或实施 |

## 2. 当前实际架构：不是一套统一的控制流

下图只表示源码实际调用，虚线为阶段性实验而非已连接生产链路。

~~~mermaid
flowchart TD
  Host["cmd/demo · knowledge · access · mcpagent · state"] --> Agent["agent.Agent.Run / RunWithState"]
  Build["assembly.Build (Week02)"] --> Agent
  Agent --> RR["agent.runRecord"]
  Agent --> Model["model.Model.Generate"]
  Model --> Mock["model.Mock"]
  Model --> OAI["model/openai.Adapter"]
  Agent --> Batch["executeBatchWithState"]
  Batch --> Auth["authorizeBatch"]
  Batch --> Policy["tool.policyTool.Execute"]
  Policy --> Local["Calculator / legacyAdapter / Knowledge"]
  Policy --> Remote["mcptool.remoteTool.Invoke"]
  Remote --> MCP["mcp.Client.CallTool"]
  MCP --> Fake["Transport.Send / DemoServer"]
  MCPDemo["cmd/mcp"] --> MCP
  Review["assembly.ReviewWeek03"] --> Plan["PlanRecovery → PlanReplay"]
  Host4["assembly.Week04Host"] --> Gate["runstate.PauseGate"]
  Gate --> State["runstate.Run → Advance"]
  State --> CP["Checkpoint candidate"]
  Plan --> Store["CheckpointStore (memory)"]
  Gate --> Outcome["InspectToolOutcomes / Reconcile"]
  Host4 --> Inject["Injected ToolBatchExecutor"]
  Context["contextview.Builder / Window / Compressor"] --> Model
  Memory["memory.GenerateWithMemory"] --> Context
  Memory --> MemStore["MemoryStore"]
  Agent -. "没有连接" .-> State
  Agent -. "没有构建入口" .-> Context
  Agent -. "没有注入及更新" .-> Memory
~~~

**重要区别：** ctx/RunID 并不意味着持久化；同一个 Go module 并不意味着同一条控制流；局部函数能够单独进行 I/O，不代表 Runtime 已经负责编排它们。

### 2.1 实际可执行入口

| 入口 | 真实路径 | 作用 / 限制 |
|---|---|---|
| cmd/demo | Agent.Run → calculator.Execute → Model.Generate | 真实本地模型脚本/工具往返，非真实 LLM |
| cmd/knowledge | Registry, Policy, Authorizer → Agent.Run | 两种本地知识工具，多轮 Mock |
| cmd/access | Agent.Run → 批前授权拒绝 | 隐藏写工具仍可能被模型请求，写入计数零 |
| cmd/mcp | Client.Initialize/ListTools/CallTool | 纯协议专项，不经过 Agent，内存 transport |
| cmd/mcpagent | Discover → Registry → Agent → MCP Adapter | 真实 Go 调用、模拟 MCP 对端 |
| cmd/state | Agent.RunWithState | 观察成功/业务失败的单工具状态，非 runstate.Run |

没有发现 cmd 使用 runstate.Run、PauseGate、CheckpointStore、Context Builder 或 Memory 的一体化运行入口。Week03/04 装配只在测试等宿主驱动场景使用。

## 3. 完整请求执行链：MCP 读取示例

证据：[cmd/mcpagent/main.go](https://github.com/linko-zhao/mini-agent-runtime/blob/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e/examples/cmd/mcpagent/main.go)、[agent/agent.go](https://github.com/linko-zhao/mini-agent-runtime/blob/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e/examples/internal/agent/agent.go)、[agent/executor.go](https://github.com/linko-zhao/mini-agent-runtime/blob/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e/examples/internal/agent/executor.go)

~~~mermaid
sequenceDiagram
  participant H as Host
  participant A as Agent
  participant R as runRecord
  participant M as Mock Model
  participant T as Tool/Policy
  participant C as MCP Client
  participant S as DemoServer
  H->>C: Initialize, ListTools
  H->>A: New (registry snapshot, policy, auth)
  H->>A: Run(ctx, input)
  A->>R: newRunRecord; Running; step=1
  A->>M: Generate(user history)
  M-->>A: assistant tool call id=model-read-1
  A->>R: append assistant; plan calls
  A->>A: validate all IDs and registrations; authorize all
  A->>R: startCall
  A->>T: Execute(ctx, args)
  T->>C: Invoke → CallTool(name, args)
  C->>S: JSON-RPC tools/call (rpc id separate)
  S-->>C: text content
  C-->>T: ToolResult
  T-->>A: JSON string envelope
  A->>R: completeCall; append ordered tool result
  A->>M: Generate(user, assistant-call, tool-result)
  M-->>A: final assistant content
  A->>R: append final; finish; deep copy
  A-->>H: output + snapshot (Run wrapper returns output)
~~~

### 3.1 按控制流逐步审查

1. Host 先完成 MCP session 初始化、分页发现，建立 Registry；Registry 注册时复制元信息，拒绝同名覆盖。Registry.Tools 转成旧接口快照，外层策略包裹后传 Agent.New。
2. Agent.New 复制 map，校验键与名称，按名排序定义；WithVisibleTools 只决定模型可见集合。若模型支持 ToolBinder，则绑定一次并保存返回的 Model；Mock 未必实现 binder。
3. Run 委托 RunWithState。后者通过 newRunRecord 创建独立 RunID、初始 user history，并由 for 循环控制轮次。model.Generate 直接接收 record.data.Messages。
4. 只接受 assistant 角色。助手响应先追加，再批量预规划；无 ToolCalls 即返回输出。当前停止依据是工具调用数组，而非完整 FinishReason/Usage 语义。
5. executeBatchWithState 先校验整批 ID/名称，再 authorizeBatch；传给 Authorizer 的参数深拷贝。任何预检查失败都在所有工具 I/O 之前停止。
6. 逐个执行；上下文和超时合作式传递，policy 内可对显式 ReadOnly 且 Retryable 的错误重试。每个逻辑 call 只在 runRecord 有一条观察记录，策略内部尝试不单独写状态。
7. MCP adapter 调用 client。Client 串行化 session；协议 ID 与模型 CallID 各自独立；Transport/协议失效标为 failed，不自动重放；isError 与协议错误在 client 层分开。adapter 将成功 text/structured content 投影为字符串。
8. 受控业务错误或普通未知内部错误被转换成模型可读安全文本；cancel/deadline 则中止，之前返回结果仍在 call records 中，整批 messages 未提交。当工具批完整成功返回，按原顺序统一追加 tool messages，即下一轮模型看到的完整历史。
9. defer finish 将残余 planned 标 blocked、running 标 unconfirmed；终态完成/失败/取消；深拷贝只读 Snapshot，终止事件同步通知。没有持久化、恢复入口或审批等待。

### 3.2 错误路径及证据

| 输入 / 故障 | 实际处理 | 影响 |
|---|---|---|
| 重复 CallID、未注册工具 | 整批 preflight 拒绝 | 零执行；记录保留已接纳 assistant proposal |
| 授权拒绝 | 整批拒绝，原因链保留 | 不将 visibility 等同 permission |
| tool.Error | 产生安全 tool message | run 仍可能 completed，单 call 为 errored |
| timeout/cancel | context error，call unconfirmed，后续 blocked | 已执行外部效果不能由本地取消推断撤回 |
| 后半工具失败导致批未完成 | call record 保存已接受的前半工具结果 | messages 不能作为全部执行事实 |
| MCP 响应损坏（可能已执行） | client failed，adapter 受控 execution_failed，当前循环可继续回填 | **重要推断风险：** 模型可能再提出同一写操作。未知 outcome 未进入专门 recovery hold |
| Model 失败/maxSteps | 失败/取消；最大步数停止 | 现 loop 没有可恢复的失败位置或 usage 预算 |

实际执行 TestWeek02EndToEndMatrix 七场景：mixed-success、unapproved-remote、duplicate-model-ID、remote-result-budget、remote-business-failure、corrupt-response-after-execution、remote-timeout。它们证明旧链路的行为，不证明新生命周期集成。

## 4. Package 依赖及职责

go list 得到生产包依赖，以下省略 Go 标准库；integration 只有测试源码。

~~~mermaid
flowchart LR
  Cmd["cmd/*"] --> Agent["agent"]
  Cmd --> MCP["mcp"]
  Cmd --> K["tool/knowledge"]
  Cmd --> Calc["tool/calculator"]
  Cmd --> MT["tool/mcptool"]
  Cmd --> M["model"]
  Asm["assembly"] --> Agent
  Asm --> RS["runstate"]
  Asm --> MCP
  Asm --> MT
  Asm --> Tool["tool"]
  Asm --> M
  Agent --> Tool
  Agent --> M
  RS --> M
  CV["contextview"] --> M
  Mem["memory"] --> CV
  Mem --> M
  OA["model/openai"] --> M
  MCP --> Tool
  MT --> MCP
  MT --> Tool
  K --> Tool
  Calc --> Tool
  Calc --> M
  Tool --> M
~~~

| Package | 实际职责 / 源码 |
|---|---|
| agent | 循环、工具 IO、授权预检、预算、运行记录和事件；agent.go, executor.go, state.go, authorization_preflight.go, options.go, event.go |
| model | Message/Response/ToolCall/Model/ToolBinder；Mock 为单 Run 脚本，不保证共享并发 |
| model/openai | non-streaming Chat Completions HTTP；请求/响应 wire 转换、大小限制、错误码 |
| tool | Legacy Tool/DescribedTool + Meta/Invoke、新旧适配、Registry、policy、Principal/Authorizer |
| tool/calculator | 旧 Tool，本地参数与整数边界验证 |
| tool/knowledge | Meta/Invoke、知识 Store、FakeStore（构造后只读） |
| tool/mcptool | Discover、命名空间、schema 快照、remote result projection |
| mcp | 协议子集、串行化 Client、Transport；DemoServer 属测试对端却位于生产包，形成 mcp→tool 依赖 |
| runstate | 纯 Advance、Run.Apply、Checkpoint/CAS 内存 store、Recovery/Replay plan、PauseGate/Approval/codec/Resolve/Outcome/Reconcile |
| contextview | 原历史验证与输入投影、完整 user-turn 窗口、摘要 |
| memory | source-labelled entry、Store/MemoryStore、Recall/GenerateWithMemory、ConditionalStore |
| assembly | Week02 组装实际 Agent，Week03 只读恢复计划，Week04 注入执行 port 的独立宿主 |
| integration | Week02 全链路矩阵；未看到涵盖统一生命周期与 Context/Memory 的 integration 场景 |

无生产循环 import；“割裂”不是 package cycle，而是模块没有通过同一个 Driver 承担职责。

## 5. 状态所有权：两套状态 + 一套 Gate 附属状态

| 状态/对象 | 谁写入 | 表达什么 | 谁消费 |
|---|---|---|---|
| agent.runRecord.data | Agent loop/executor | 权威实际执行中的 RunSnapshot 与 per-call 观察 | 实际 RunWithState |
| agent.RunSnapshot | Clone 输出 | 终态观察，包含 RunID/Step/Messages/Calls | cmd/state、测试；非恢复输入 |
| runstate.State | runstate.Run.Apply 调用纯 Advance | Ready/ModelRunning/ToolsPending/ToolsRunning/终态，pending 整批 | Week03/04 与 runstate tests |
| PauseGate.request/decision | Pause/Decide/Resolve | gate 同步附属状态，不改变 State.Phase 直到 Resolve | Week04宿主 |
| StoredCheckpoint.Version | MemoryCheckpointStore.Save(expected) | 每 Run CAS 版本；不是 Step、lease 或 schema | PlanRecovery |
| PauseSnapshot | Gate 捕获 + gob codec | 版本化候选 payload，不是存储回执、恢复对象 | Week04 |
| ToolOutcomeReport | 外部只读证据后构建 | 已知/未知证据；全部已知时可修复同一个活 Run | Reconcile |
| Context View / Summary | Builder/Window/Compressor | 模型输入副本，不是历史或执行证据 | 显式宿主方法 |
| Memory Entry | Store/ConditionalStore | 业务记忆、source revision/range，不是 checkpoint | Recall 或显式更新者 |
| EventSink Event | Agent emit | 同步观察；无 RunID、持久化、跨进程投递保证 | 观察者 |

两套运行状态模型已确认。agent.RunStatus 粗粒度、call record 细粒度；runstate.Phase 细粒度、但没有 per-call 执行日志。前者是当前真正执行依据，后者具备显式状态演进语义。**不能靠两个结构体互相同步来治愈。** 新模型必须综合二者优势，让 Driver 只写一个 RunState。

### 5.1 runstate 的真实控制边界

~~~mermaid
stateDiagram-v2
  [*] --> Ready
  Ready --> ModelRunning: StartModel
  ModelRunning --> Completed: assistant without calls
  ModelRunning --> ToolsPending: accepted calls
  ToolsPending --> ToolsRunning: StartTools / ResolveDecision approve
  ToolsRunning --> Ready: complete ordered results
  ToolsPending --> Failed: ResolveDecision reject
  Ready --> Failed: Abort
  ModelRunning --> Failed: Abort
  ToolsRunning --> Failed: Abort
  Ready --> Cancelled: Cancel
  ToolsPending --> Cancelled: Cancel
~~~

Pause 不引入 Phase；由 gate 持有 request/decision，期间 Apply 拒绝 ordinary event。Run.Apply 用 mutex 串行化事件，但保护不了“Snapshot→I/O→Apply”的全过程；Gate 要求调用方转交独占写权，不可绕过。Advance 无 I/O；外部调用必须在 host。

Checkpoint 仅 Ready、ToolsPending、terminal；先捕获再由 Store 保存，MemoryCheckpointStore 只保证进程内 CAS。PlanRecovery 读取、分类，不 restore Run、不获取执行权；PlanReplay 基于可信 host assertions 选择 Hold/Invoke/Reuse，任一 Hold 阻整批。Week03 将两者组合，没有实际 replay。

Week04Host.Build 独立 NewRun 和 Gate；host 自己推进 model events，Continue 记录决策 → Encode/Decode → ResolveDecision → 注入 ToolBatchExecutor → ToolsReturned 或查询结果；全已知才对比旧状态并提交。同一活 Run，不支持另起进程、重新取得所有权或真正暂停后脱离原 ctx。没有复用 agent.Executor 的实际装配证据。

## 6. 能力成熟度矩阵

实=在实际 Agent 主链路；局=有源码和局部/装配测试；未=没有对应完整实现。局不等于生产支持。

| 能力 | 成熟度 | 关键源码 | 未覆盖的系统性质 |
|---|---|---|---|
| 基本 loop、Model→Tool→Model、max rounds | 实 | agent.RunWithState | Provider finish/usage 语义、总预算 |
| Model HTTP adapter | 实际可接入的 port，局部模拟测试 | openai.Adapter.Generate/encodeRequest/decodeResponse | 真 LLM、流式、模型能力 |
| Tool registry、schema、visibility | 实 | tool.Registry、Agent.New | 动态更新/显式每轮 schema snapshot |
| Tool permission / timeout / controlled errors | 实 | authorizeBatch、WithPolicy | 默认 fail-closed、按资源鉴权、未知结果的分级 |
| MCP 本地统一调用 | 实（协议替身） | mcptool、mcp.Client、DemoServer | 真实 stdio/HTTP、鉴权、完整 SDK |
| Run observation, call records | 实 | agent.state.go | 尚非恢复事实 |
| 显式状态机、单 Run 事件序列 | 局 | runstate.Advance/Run.Apply | 主 loop 接线、单写者控制 |
| Checkpoint / CAS | 局 | checkpoint.go/store.go | durable store、重启恢复 |
| Recovery/Replay plan | 局 | recovery.go/replay.go/Week03 | 不执行恢复，无 lease/fencing |
| Pause/approval/codec | 局 | pause*.go/approval/resolve/Week04 | 审批身份、恢复新 ctx/持久化 |
| Outcome reconciliation | 局 | outcome.go/reconcile.go | 仅所有结果已知、同一活 Run |
| Context Builder/Window/Compression | 局 | contextview.* | 无主链路；消息数不是 token 预算 |
| Memory store/recall/update | 局 | memory.* | 无主链路、无真实检索/持久性；源 revision 不是 CAS generation |
| Observability | 实（有限） | EventSink/同步 wrapper | 无 RunID/trace/span/metrics/可靠投递 |
| 并发/调度/隔离/评估/部署 | 未 | 若干 mutex 并发测试 | 各自需要未来正式能力，不以锁或接口占位认定完成 |

### Context 与 Memory 的关键接线缺口

Builder.Build 先验证完整调用组并深拷贝，支持可信 instruction；Window 取完整用户轮次；Compressor 对旧前缀摘要，保持历史不变。Builder.Generate、Window.Generate、Compressor.Generate 都是可独立调用的宿主方法。Memory.GenerateWithMemory 又增加显式 Generate 入口，调用 Recall 后拼接带来源的 user 背景，再走 Builder。没有在 agent.go 的实际 model.Generate 前接入。更复杂的策略组合、预算计量与 memory 写入都由宿主自行决定。

Memory.SaveSummary 是明确一次 Put，与执行状态无关；MemoryStore 全值 CAS 比较可以防止迟到更新覆盖不同值，但同一值删除后原样重建仍有 ABA，普通 Put 绕过条件更新。新架构应保留来源严谨性和只在授权宿主使用的边界。

## 7. 技术债务与优先级

| ID | 已确认问题 / 推断风险 | 影响 | 优先级 |
|---|---|---|---|
| D01 | 两套实际/演练状态，runstate 未为 loop 所用 | 无法统一 checkpoint、call record、恢复 | P0 |
| D02 | IO 和状态/授权/历史推进都在 Agent；Week04 用另一个宿主 | 任何新功能可能诞生第三种执行路径 | P0 |
| D03 | Checkpoint 只在内存，replay 只生成计划；gate 原 ctx | 不可跨进程恢复、无独占执行权 | P0 |
| D04 | MCP transport 错误、结果太大、业务错最终多落入 execution_failed | 误判未知副作用为确定业务失败，尤其写工具 | P0 |
| D05 | Context/Memory 多个独立 Generate；主 loop 输入原 history | 策略不能组合、无法统一预算和信任边界 | P0 |
| D06 | Tool/DescribedTool 和 Invokable 并行，Registry 再导出 map；Policy 封装重试 | 重复元信息与策略入口；尝试不可见 | P1 |
| D07 | 模型 FinishReason/Usage 可得但 loop 未充分使用；错误 helpers newHTTPError/wrapTransportError 与 adapter 的 httpError 重叠，type.go 另有 wire DTO | 停止语义不完整，协议重复 | P1 |
| D08 | runstate 与 agent 各自 cloneMessage；Builder 也复制 | 字段演进时容易漏复制，data ownership 契约分散 | P1 |
| D09 | MCP DemoServer 位于 mcp production package | 协议层反向含业务工具依赖；未来适配可能更复杂 | P2 |
| D10 | 同步观察事件缺 RunID；Sink 可能阻塞/重入；Mock 若错误共享并发有风险 | 观测与执行耦合；并发课需重审 | P1 |
| D11 | 周次命名长期装配，Week02/E2E有两处矩阵 | 学习样例与长期依赖混淆；迁移测试需收敛而非删除覆盖 | P1 |
| D12 | go 1.22.2 目标，当前审计用 Go 1.27.4；本机无 gcc | 仍须在固定 CI 工具链跑 race | P0 门禁 |

合理的教学隔离：单独的 MCP 协议 Demo、纯状态转移单测、虚拟 Store、独立算法实验。可保留。架构缺口：这些曾学习的能力没有被运行时统一装配，不能持续增加 host/loop 作为主架构。

未验证/推断：未运行真实 Provider/MCP 网络对端；未用故障注入证明所有生产风险；外部授权仍属真实系统责任；未知工具错误是否会导致某个具体模型重试取决于模型，当前源码仅证明可能继续运行。未读取旧教学画布内容，不评估其准确性；新画布须随新源码重新构建。

## 8. 实际测试基线

Windows amd64，Go 1.27.4；源模块要求 Go 1.22.2；以工作区内独立 Go cache 执行。

| 命令 | 结果 | 证据 |
|---|---|---|
| go test -count=1 ./examples/... | PASS，exit 0 | 12 个有测试包通过；6 cmd+model 无测试文件 |
| go test -race -count=1 ./examples/... | 未运行 race，exit 2 | CGO_ENABLED=0 |
| CGO_ENABLED=1 go test -race -count=1 ./examples/... | 构建失败，exit 1；未运行 race | cgo: C compiler "gcc" not found |
| go list ./examples/... | PASS | 生产依赖如上图 |
| go run ./examples/cmd/demo | PASS | 计算结果为 2 |
| go run ./examples/cmd/knowledge | PASS | 2 个可见工具；模型/Runtime 分工 |
| go run ./examples/cmd/access | PASS | 授权拒绝；写入次数 0 |
| go run ./examples/cmd/mcp | PASS | 固定协议 2025-06-18；1 tool；文档 JSON |
| go run ./examples/cmd/mcpagent | PASS | knowledge__get_document；model-read-1；远端正文；MCP 工具往返完成 |
| go run ./examples/cmd/state | PASS | doc-1 completed/returned，missing completed/errored；各 4 messages |

有测试的包：integration、agent、assembly、contextview、mcp、memory、model/openai、runstate、tool、calculator、knowledge、mcptool。普通测试覆盖 checkpoint CAS、pause/resolve 并发、结果对比提交、完整历史窗口、summary、memory 条件替换等。审计运行不涉及 learner tests。

历史 Issue #3 完成记录声称在 Go 1.22.2 环境 examples 普通及 race 测试通过；它是以往证据，不替代本轮结果。Project A 实施第一步须用具备 C 编译器的 Linux/amd64 CI 复跑固定版本 race、正常测试及 Demo，记录 SHA、命令、环境和退出码。

## 9. 决策输入

推荐把现有的安全边界当作行为回归依据，不把旧 API 当作永久架构约束。一次性重写会丢失细致的授权、结果关联、深拷贝、取消、重试保护，建议渐进迁移：

1. 将唯一实际循环改为 state-driven driver。
2. 把旧观察 call records 并入权威状态，不镜像两个状态。
3. 先集成每工具结果与外部结果未知语义，再把 checkpoint、审批与 recovery 接到 driver。
4. 在唯一模型调用点组装 Context、预算和 memory。
5. 在同一完整 Demo 做全链路正常/异常验证，保留独立专项实验作为使用同一核心的薄入口。

目标架构与迁移详见 Document 02；课程独立设计详见 Document 03；实施依赖和门禁详见 Document 04。
