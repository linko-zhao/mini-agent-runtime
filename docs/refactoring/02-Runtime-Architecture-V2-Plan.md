# 02 · Runtime Architecture V2 Plan

**Project A｜统一、可恢复、可渐进演进的 Go Agent Runtime**

版本：Issue #21 目标架构 + Issue #24 契约蓝图 / 2026-12-06｜Document 01 是历史审计证据，不是新实现依据。本文以 [R0 Gate A](../architecture/stages/R0-Acceptance.md) 的固定基线为对照，其余接口、目录、图和测试为目标设计。

## 0. 本文的规范边界

本文描述 **目标架构、模块边界与跨阶段不变量**，不是一次性交付的 Go 接口规范。第 3 章区分目标系统与 R0 基线源码；第 4–7 章的类型和契约均为成熟阶段候选设计，字段、命名、Phase、Store、ContextEngine 等不得直接作为早期实施要求。[R0 详细规格](../architecture/stages/R0.md) 说明该基线范围；当前详细设计与实现状态只查 [STATUS](../../STATUS.md)。决策见 [ADR 索引](../architecture/adr/README.md)，实施授权与门禁见 [04 Roadmap](04-Refactoring-Roadmap.md)。目标设计与阶段事实冲突时记 Gap，不能宣称未实现能力已存在。

## 1. 设计目标和非目标

从空仓库代码基线独立构建**一个完整 Runtime，多个可复现的阶段性能力基线，少量复用核心的专项实验**。最终在同一运行中完成：接收请求→构建模型输入→模型决策→工具调用预检/授权/审批→执行/记录→结果回填→继续模型→结束；中断、恢复、上下文及记忆均有唯一接入点。

不继承历史接口、目录、Go module 配置、测试夹具或实现，不建设旧 API 的兼容层。历史审计仅提示应避免的架构风险；所有行为约束须从新场景与需求独立推导，并以新设计、新实现和新测试确认。Reference Runtime 不追求全功能平台，不先实现多 Agent DSL、分布式 scheduler、插件市场、通用事件总线、任意图执行、向量库或完整 MCP SDK。

### 1.1 核心不变量

1. 同一个 Run 只有一份权威运行事实；R0 由 Driver 私有局部历史及计数承载，R1 计划沿用，R2 才物化为显式 RunState。任何视图、checkpoint payload、事件、memory 或数据库记录都不是第二个在线状态。
2. 只有 Driver 能提交控制状态。模型、工具、scheduler、用户审批返回结果/命令；不能直接改 RunState。
3. 外部 I/O 与控制事实的接纳分开；R0 同步调用后校验再接纳，R2+ reducer 不做 I/O，具备 revision/owner/attempt 的阶段才检查相应凭据。
4. 每次主模型决策只有一个 Generate 入口；Context 只提供输入视图，Summary 的辅助模型调用单独标识、计费和审计。
5. 工具定义可见 ≠ 授权 ≠ 审批 ≠ 实际执行结果。Default deny；审批不替代认证授权。
6. 丢失结果时绝不虚构成功、失败或未执行。可重放的前提是证据和有效执行权，不承诺任意系统 exactly-once。
7. 历史只追加已接纳消息；派生输入、压缩、Memory 不覆盖历史。只有完整、有序的工具消息组进入后续模型输入。
8. 未验收能力标注规划；不引入无调用者的空接口作为“实现”。

## 2. 真实框架研究与选型

研究焦点是具体机制，而非目录复制。以下源码固定到 2026-12-04 核对的提交；文档为机制参考。HEAD 是研究快照，不称作稳定发行版。

| 参考 | 源码证据与实际机制 | 本项目取舍 |
|---|---|---|
| Eino | [react.go#L284-L480](https://github.com/cloudwego/eino/blob/4a4b7186693d9805539c7f0c36db7d03a3485c6a/flow/agent/react/react.go#L284-L480)：NewAgent 构建有本地 state 的 Graph，model node、tools node、分支回到 model 或 END；Generate 委托 runnable。[tool_node.go](https://github.com/cloudwego/eino/blob/4a4b7186693d9805539c7f0c36db7d03a3485c6a/compose/tool_node.go#L81-L91) 有工具顺序/并发和 middleware 配置 | 学习清晰的模型/工具边界和状态聚合，但不引入 graph compiler、stream topology 或 middleware DSL。先固定一条 loop；后续图工作流作为上层扩展 |
| OpenAI Agents SDK | [run_state.py](https://github.com/openai/openai-agents-python/blob/050b5b2a93da8cd3f320cc9c9fc6fc2eceae42a0/src/agents/run_state.py#L854) RunState 保存可暂停运行快照，approve/reject、to_json/from_json；[HITL 指南](https://openai.github.io/openai-agents-python/human_in_the_loop/) 将 interruptions 暴露给 host 再 resume | 采用明确可序列化的暂停状态和外部控制命令。SDK 的序列化能力不等同于数据库提交、更不证明外部操作未重复；我们额外定义持久化/执行权 |
| LangGraph | [types.py#L976-L1002](https://github.com/langchain-ai/langgraph/blob/6ebd394d4281792d71f4beee720aeb6ef206a9a1/libs/langgraph/langgraph/types.py#L976-L1002) interrupt 借 resumable exception，Command 提供恢复值；恢复可能从节点开始重新执行。 [Graph 设计官方指南](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-langgraph) 使用 checkpointer + thread_id | 学习稳定边界和恢复重执行语义，不假设代码栈能自动恢复；不复用 interrupt 内任意代码重跑机制，使用显式 Next/Outcome 与保守恢复 |
| Temporal | [Go SDK workflow.go](https://github.com/temporalio/sdk-go/blob/0f88bdffaa005297218fe6f8272fcc9d3722b554/workflow/workflow.go#L300) ExecuteActivity 返回 Future；[GetVersion](https://github.com/temporalio/sdk-go/blob/0f88bdffaa005297218fe6f8272fcc9d3722b554/workflow/workflow.go#L643) 处理工作流版本演进。[Workflow determinism](https://docs.temporal.io/workflow-definition)、[Activities](https://docs.temporal.io/activities) 将非确定性外部交互置于 activity 并强调幂等 | 采用纯状态转换、记录结果与重试隔离、schema/config 版本。暂不实现完整事件历史回放/Worker/Temporal server；V2 可接持久化 store 而不是副作用自动重放 |
| MCP Go SDK | [protocol.go#L291-L377](https://github.com/modelcontextprotocol/go-sdk/blob/723d70e80d811b5fc528ab7f9b2cf125f5bf62f9/mcp/protocol.go#L291-L377) 区分 CallToolParams 和 CallToolResult、IsError 字段；[2025-06-18 tools 规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) 作为候选研究协议版本（R1 再确认）；[SDK 错误文档](https://ts.sdk.modelcontextprotocol.io/v2/servers/errors) 区分 tool/protocol error | MCP 属 Adapter，不承担 Runtime 调度、授权或审批。保留教学协议子集，真实 transport 后续通过官方 SDK 接入；协议版本不同不自动兼容 |

决策：同一框架可能载有多种架构模式，不从外部项目推断其作者动机。源码核对的只是上述机制；本项目选择下述最小可行形态。

### 2.1 三种候选

| 方案 | 优点 | 局限 | 选择 |
|---|---|---|---|
| 同步 imperative loop + 钩子 | 入门清晰、低成本、局部 IO 直观 | 暂停/跨进程无法基于调用栈恢复，钩子越来越多，权威状态容易分离 | R0 已实现同步 loop，R1 计划沿用；R2 原位演进到 state-driven |
| 显式状态驱动 Driver | reducer 可测试，阶段可持久化，step/decision/结果可解释，适合单请求串行演进 | 状态事件设计/持久化复杂度；需要区分程序控制与外部事实 | **选定**，纯函数 + 同步 driver，持久化按需 |
| 通用事件驱动图/持久工作流 | 动态拓扑、高并发、异步编排/恢复更自然 | graph/runtime、事件路由、幂等、版本化复杂；过早妨碍教学 | 后续上层/对照，不成为当前必要依赖 |

不把 reducer 当新的第二个 loop：Driver 读取 Phase，执行下一种明确的动作，再 commit event；reducer 从不调度，也不派发 I/O。同步调用可以从 R0 演化为这个 Driver，而不是永久并列。

## 3. 系统上下文、模块职责与 R0 实际映射

### 3.1 目标系统上下文

**图状态：目标规划；除明确列入 R0 实际映射的能力外，均不是当前实现证据。**

~~~mermaid
flowchart LR
  U["调用者 / CLI / 后续 API"] --> H["Host：可信身份、配置、依赖组装"]
  AH["Approval / Cancel / Resume"] --> H
  SCH["Scheduler：Run 队列、worker 与资源上限"] --> D
  H --> D["Runtime Driver：唯一执行核心"]
  H -. "R6 Submit / backpressure" .-> SCH
  D -->|"按原调用顺序接纳并提交工具结果"| RS["RunState：权威运行事实"]
  D --> M["Model / Provider Adapter"]
  M --> LLM["LLM endpoint"]
  D --> T["Tool Registry / Executor"]
  T -->|"执行结果 Outcome"| D
  T --> L["Local application tool"]
  T --> MC["MCP Adapter"]
  MC --> MS["MCP server"]
  D --> LC["Lifecycle / HITL / Recovery"]
  LC --> STORE["RunStore / checkpoint / evidence"]
  D --> C["Context Engine"]
  C --> MEM["Memory store / summarizer"]
  D --> O["Observe：事件、trace、metrics"]
  SAF["Safety：策略与约束，逐阶段落地"] -.-> H
  SAF -.-> T
  SAF -.-> C
  SAF -.-> LC
  E["Evaluation：固定 fixture 与质量门禁"] -. "离线调用公共入口" .-> D
  DEP["Deployment：制品、配置、升级与回退"] -. "组装和运行" .-> H
~~~

目标系统只有一个 Driver。Host 可直接同步调用 Driver；R6 的异步请求由 Host 通过 `Submit` 进入 Scheduler，有界队列在入队处施加 backpressure，worker 再调用同一 Driver。HITL/Recovery 和 Evaluation 也通过该公共 Interface 接入，不复制模型—工具循环。Safety 是分布在 Host、Tool、Context、Lifecycle、Scheduler 的约束集合，不是旁路审批器或第二执行核心；Observe 是只读投影；Deployment 只负责制品和运行环境，不拥有运行事实。

### 3.2 目标模块依赖

**图状态：目标规划；箭头表示允许的依赖方向，不表示目录已创建。**

~~~mermaid
flowchart TD
  Host["cmd/runtime / Host composition root"] --> R["internal/runtime"]
  Host --> Adapters["具体 Provider / Tool / Store adapters"]
  Host --> S["internal/scheduler"]
  S --> R
  S --> LC["internal/lifecycle"]
  S --> O["internal/observe"]
  E["internal/evaluation"] --> R
  E --> O
  R --> RS["internal/runstate"]
  R --> M["internal/model"]
  R --> X["internal/tool"]
  R --> C["internal/contextview"]
  R --> LC
  R --> O
  MP["internal/model/provider"] --> M
  X --> MCP["internal/mcp"]
  LC --> RS
  C --> M
  C -. "R5b read" .-> Mem["internal/memory"]
  R --> W["post-commit memory maintenance"]
  W --> Mem
  O --> RS
  R --> P["安全策略值 / policy（按阶段就近定义）"]
  X --> P
  C --> P
  S --> P
  DEP["deploy / CI / release"] -. "制品与配置，无反向运行依赖" .-> Host
~~~

依赖规则：`runtime` 可依赖下层模块的窄 Interface，下层模块不得反向 import `runtime`；`runstate` 不做 I/O；`model` 和 `mcp` 不感知 Driver；`memory` 不 import `contextview`；`scheduler` 和 `evaluation` 依赖 Driver，Driver 不依赖它们。R5a 的 Context 不依赖 Memory，R5b 才增加 Reader；Driver 在事实提交后调用 Memory maintenance，维护失败不反转已提交事实。Provider wire DTO、MCP RPC ID、Store version、trace ID 不进入中立消息协议或替代 RunState 标识。Host 注入不可变依赖与配置；共享资源必须声明并发安全，不使用全局“当前 Run”。

### 3.3 模块职责、非职责与扩展 Seam

下表是职责分配，不冻结 Go 字段或要求提前建包。“引入阶段”指最早有真实调用者并需要验收的阶段；一个 Adapter 时不预设假想 seam，出现第二种实现或明确外部协议时才沉淀独立 Adapter。

| 模块 / 引入阶段 | 职责与写入所有权 | 非职责 | 依赖方向 | 扩展 Seam |
| --- | --- | --- | --- | --- |
| **Host** / R0 CLI 已有；可信 Host 随 R1/R3 增强 | 唯一 composition root；解析配置、组装依赖、验证调用者身份，调用 Start/Resume/Cancel/Get；R6 可提供 queued Submit | 不实现 Agent loop，不直接执行 Tool，不复制 Driver 历史或另建队列 | 依赖 runtime、R6 Scheduler 及具体 Adapters；runtime/scheduler 不依赖 Host | 新入口复用同一 Driver；同步调用与 queued Submit 分流；principal/config 校验按阶段扩展 |
| **runtime.Driver** / R0；R2 原位演进 | 每 Run 唯一写者；唯一主 `Generate` 调用点；校验、授权协调、预算和终止；R6 按原调用顺序接纳并提交并行工具结果 | 不做 wire 编解码、存储实现、Run 队列调度或业务 Tool 实现 | 依赖 model/tool/runstate/contextview/lifecycle/observe；不被这些模块反向依赖 | R0 `Run`；R3 增加 Resume 等命令；R6 Scheduler 复用同一 Interface |
| **runstate** / R2 | 显式 State/Event、纯 `Reduce`、revision 和合法转移；Driver 提交后的唯一权威事实 | 不持有 live ctx/client，不调度、不做 I/O，不直接接收模型或工具写入 | 只依赖中立值类型；被 runtime/lifecycle/observe 使用 | State/Event schema 由 R2 ADR 冻结；迁移由 R4a 处理 |
| **model / provider** / R0 协议；R1b 真实 Adapter | 中立 Message/Request/Response；Provider Adapter 翻译 wire、usage 和错误；无 RunState 写权 | 不运行 loop、不执行 Tool、不授权、不写 Memory；辅助摘要不得冒充主 Generate | runtime 依赖 model；provider 依赖 model 和厂商 SDK，model 不依赖 provider | `Model.Generate` 是唯一主决策 seam；按真实 Provider 新增 Adapter，不复制协议 |
| **tool** / R1a；R0 仅有具体只读函数 | Registry snapshot、可见定义、整批预检、policy/授权、PreparedBatch；Executor 执行本地/MCP 调用并返回分类后的 Outcome | 不按调用顺序接纳或提交结果，不更新 RunState、不调用模型、不自行审批或隐藏重试；可见性不等于授权 | runtime 依赖 tool；tool 使用本地/MCP Adapter 与策略值，并拥有 Outcome 映射 | `Registry`/`Executor`/具体 Tool Interface 由 R1a 定义；R6 Executor 才扩展受控并行 |
| **mcp** / R1b | MCP session、discovery、协议/transport 生命周期；返回 MCP result、RPC error 与 transport error | 不拥有模型 CallID、业务 principal、Runtime 重试/审批或 tool.Outcome；RPC error 不证明未执行 | tool 依赖 mcp；mcp 不依赖 runtime/model/tool，协议结果由 tool Adapter 翻译 | 固定协议版本后接官方 SDK/transport；原子替换 discovery/config snapshot |
| **lifecycle / HITL / recovery** / R3、R4a/b/c | R3 暂停与审批命令；R4a 持久化；R4b intent/receipt/核验；R4c claim/epoch 与恢复执行权 | 不另起执行 loop，不把 CAS 当外部 exactly-once，不把快照序列化当 durable ACK | runtime 依赖 lifecycle；lifecycle 依赖 runstate/store seam，不依赖 scheduler | 内存 Store → 事务 Store → evidence/claim Adapter；每步独立验收 |
| **contextview** / R5a | 从已接纳历史构建 owned ModelInputView；完整 turn/tool group、来源、预算、可选摘要 | 不覆盖历史、不执行主 Generate、不直接修改 Memory | runtime 依赖 contextview；R5a 只依赖 model 值类型，R5b 才增加 memory.Reader | R5a 固定策略组合；R5b 增加 scoped memory selection；摘要为独立计量辅助 I/O，不设通用插件链 |
| **memory** / R5b | 长期数据的 scope、来源、TTL、generation、查询与 post-commit 维护 | 不作为权威 RunState，不把摘要/检索文本提升为指令，不跨租户授权 | contextview 通过 Reader 读取；Driver 在事实提交后触发 maintenance；memory 不 import contextview/runtime | Store 与维护策略由 R5b ADR 决定；更新失败不反转已完成 Run |
| **scheduler** / R6 | 接收 Host Submit；管理 Run 级调度与资源：有界队列、worker、取消/背压、租约协调和并发上限 | 不派发批内工具调用、不归并或提交工具结果，不复制 Driver loop 或 RunState，不承诺无界并发或分布式调度 | Host 调用 Submit；scheduler 依赖 runtime/lifecycle/observe；runtime 不依赖 scheduler | 从单进程有界实现开始；分布式队列须新 ADR，不是默认目标 |
| **observe** / R2 投影；R6 trace/metrics | 消费已提交事件形成只读事件/快照投影、低基数指标和脱敏 trace | 不控制状态、不保证业务副作用、不作为恢复事实源或通用事件总线 | runtime/scheduler 发出事实；observe 只读 runstate 投影 | Exporter/backend 后置选择；观测失败策略不得改变已提交事实 |
| **evaluation** / R7 | 固定 fixture、质量/安全/恢复评估、回归报告与阈值门禁；通过公共 Interface 驱动 | 不在线调度生产 Run，不读取私有状态代替行为，不以自报指标替代测试证据 | 测试/评估代码依赖 runtime/observe；生产 runtime 不依赖 evaluation | 数据集、评分器和 SLO 由 R7 规格定义；早期 Go tests 是证据但不等于本模块已实现 |
| **safety** / R0–R7 逐阶段 | 身份、allowlist/schema、授权/审批、budget、provenance、资源隔离、脱敏与威胁模型的横切约束 | 不集中于一个万能 Safety loop，不在 R7 才首次出现，不信任模型声明的权限 | 策略值由 Host 注入 runtime/tool/contextview/lifecycle/scheduler；安全模块不反向驱动 | 先就近实现并验收；出现共享策略语义后才提取共享包，变更由对应 ADR 管理 |
| **deployment** / R0 离线 CLI；R7 生产设计 | 构建制品、配置/密钥注入、版本兼容、健康检查、升级/回退和运行环境 | 不拥有 RunState，不以进程重启代替恢复，不把 CI 成功当生产 SLO | 组装 Host 与 Adapters；业务模块不 import deployment | R7 按目标环境选择；回退保留 schema/evidence，不能用 git revert 回滚外部效果 |

### 3.4 R0 实际源码关系与目标 Gap

**图状态：R0 实现；已在 Gate A 验证。此图只描述当前代码，不包含规划模块。**

~~~mermaid
flowchart LR
  U["User"] --> H["cmd/runtime/main.go\nHost / CLI"]
  H --> D["internal/runtime/driver.go\nDriver.Run"]
  D --> M["internal/model/model.go\nModel.Generate"]
  M --> S["internal/model/scripted.go\nScripted"]
  D --> T["internal/document/document.go\n固定 read_document"]
  D --> R["Result：Final / History / attempts"]
~~~

当前实现路径与 [R0 Gate A 基线](../architecture/stages/R0-Acceptance.md) `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 一致。下表用源码和测试解释“现在有什么”，用 Gap 解释“为什么还不能宣称目标能力”。

| 目标模块 | R0 实际事实 | 与目标的 Gap / 计划引入 |
| --- | --- | --- |
| Host | [`cmd/runtime/main.go`](../../cmd/runtime/main.go) 组装 Scripted、固定 reader、limits 并调用 `Driver.Run` | 无 API、可信 principal、Approval/Resume 命令；按 R1/R3 真实需求增强，不提前建 host 包 |
| Driver | [`internal/runtime/driver.go`](../../internal/runtime/driver.go) 是唯一 loop 和生产 `Generate` 调用点，持有私有 history/计数 | 无显式状态机、持久化或 scheduler；R2 原位演进，R6 复用同一核心 |
| Model / Provider | [`internal/model/model.go`](../../internal/model/model.go) 定义中立协议；[`scripted.go`](../../internal/model/scripted.go) 为确定性 Model | 无真实 Provider、usage、streaming 或 wire Adapter；R1b 按选型实现 |
| Tool / MCP | [`internal/document/document.go`](../../internal/document/document.go) 只有固定进程内只读读取，Driver 显式选择 | 无 Registry/Executor、多 Tool、批预检、通用 ACL 或 MCP；R1a/R1b 引入并迁移具体能力，R6 才引入批内并行 |
| RunState | history、已见 CallID、attempt 计数是 Driver 私有局部事实 | 无显式 State/Event/reducer/revision/ledger；R2 才物化 |
| Lifecycle / HITL / Recovery | 仅有同步 Run、context 取消和 typed terminal error | 无 Approval、Checkpoint/Store、Resume、claim、receipt 或恢复；R3/R4a/b/c 分段引入 |
| Context / Memory | 每轮复制完整 history 和固定 ToolDefinition；字节预算在 Driver | 无 Context view、摘要、token 预算或长期 Memory；R5a/R5b 引入 |
| Scheduler | 调用者同步执行一个 Run，无队列或 worker | 无多 Run 调度、lease/renewal、背压；R6 引入 |
| Observe | [`Result`](../../internal/runtime/driver.go) 返回 Final、History、ModelAttempts、ToolAttempts；集成测试观察真实调用 | 无事件投影、trace、metrics/exporter；R2/R6 引入，Result 不升级为第二事实源 |
| Evaluation | [`integration/runtime_test.go`](../../integration/runtime_test.go) 与 [`architecture_test.go`](../../integration/architecture_test.go) 验证 R0 行为和唯一 Generate | 无质量数据集、评分器、SLO 或安全评估模块；R7 建立，不能把单测称作 Evaluation 平台 |
| Safety | 固定 allowlist、严格 JSON/ID/角色校验、字节/次数/时间预算、取消、无网络/凭据 | 无通用认证授权、租户、审批、provenance、威胁模型；按 R1–R7 增量补齐 |
| Deployment | 离线 CLI、根 `go.mod`、CI 普通/race/vet/build 证据 | 无生产制品策略、健康检查、升级/回退或 SLO；R7 验证 |

## 4. 核心类型关系与跨模块契约蓝图

本章区分 **R0 已实现的 Go 契约** 与 **后续阶段候选契约**。候选图和类型用于审查数据归属、控制权和演进方向，不代表已存在包、函数或稳定 API；具体字段在对应 stage spec/ADR 中定稿，未决时点见 §8.2。

### 4.1 R0 已实现类型关系

**图状态：R0 实现；表示当前数据流与值关系，不是目标 Package 依赖图。**

~~~mermaid
flowchart LR
  D["runtime.Driver\n私有 history / seen CallID / attempts"] --> Req["model.Request\nMessages + Tools"]
  Req --> Msg["model.Message\nRole / Content / Call / ToolCallID"]
  Msg --> Call["model.Call\nID / Name / Arguments"]
  Req --> M["model.Model.Generate(ctx, Request)"]
  M --> Resp["model.Response\nFinish + Message"]
  Resp --> D
  D --> Read["document.Read(ctx, id)\n具体只读函数"]
  Read --> D
  D --> Result["runtime.Result\nFinal / History / ModelAttempts / ToolAttempts"]
~~~

| R0 契约 | 实际归属与约束 | 源码证据 |
| --- | --- | --- |
| `model.Message` / `Call` | 中立 user/assistant/tool 消息；assistant 至多一个 Call；tool result 以 ToolCallID 关联；Driver 深复制后接纳 | [`internal/model/model.go`](../../internal/model/model.go)、[`internal/runtime/protocol.go`](../../internal/runtime/protocol.go) |
| `model.Request` / `Response` | Request 携带完整历史和固定 ToolDefinition；Response 以 Finish 区分 final/tool_call/length；Model 无 Tool/Driver 引用 | [`internal/model/model.go`](../../internal/model/model.go) |
| `model.Model.Generate` | 唯一主模型 Interface；生产调用点只在 Driver；Scripted 是当前 Adapter | [`internal/model/model.go`](../../internal/model/model.go)、[`internal/model/scripted.go`](../../internal/model/scripted.go) |
| `runtime.Driver` / `Result` | Driver 私有 history、已见 CallID 与 attempts 是本次 Run 的局部事实；Result 返回完整已接纳 History 和实际计数，不是持久 RunState | [`internal/runtime/driver.go`](../../internal/runtime/driver.go) |
| `document.Read` | 具体只读函数，不是通用 Tool Interface；返回后由 Driver 校验并组装完整 assistant/tool 消息组 | [`internal/document/document.go`](../../internal/document/document.go) |

R0 **没有** `Tool`、`RunState`、`RunStore`、`ContextEngine`、`Memory` 或 `Scheduler` 类型；下列候选关系不得被引用为现有 Go API。

### 4.2 候选目标类型关系

**图状态：目标规划；除 §4.1 已实现的 Model/Message/Call 基础形态外，均为候选。**

~~~mermaid
flowchart TD
  Host["Host\nStart / Resume / Cancel commands"] --> D["Driver\n唯一控制写者"]
  Scheduler["Scheduler\nRun 队列 / worker / 资源上限"] --> D
  D --> CV["ContextEngine.Build\nInputContext → ModelInputView"]
  CV --> Req["Model.Request\nowned Messages + ToolDefinitions"]
  Req --> M["Model.Generate\nResponse / Usage / error"]
  M --> D
  D -->|"按原调用顺序接纳并提交工具结果"| RS["RunState\nHistory / Pending / Calls / Budget / Final"]
  RS --> Msg["Message → Call"]
  RS --> CR["CallRecord → Attempt"]
  D --> Tool["Tool.Executor\nPreparedBatch / Outcome / EvidenceRef"]
  Tool -->|"执行结果；R6 可乱序返回"| D
  D --> LC["Lifecycle\nStoredRun / Lease / RecoveryPlan"]
  LC --> RS
  RS --> Event["accepted Event"] --> Obs["Observe projection"]
  CV -. "R5b scoped read" .-> Reader["Memory.Reader\nscoped query / entries"]
  Reader --> Mem["Memory.Store\nentries / provenance / generation"]
  D --> Maint["post-commit Memory maintenance\ncommitted revision + operation ID"]
  Maint --> Mem
~~~

数据归属规则：

- **Driver** 拥有控制权和提交顺序；R6 工具结果即使乱序返回，也由 Driver 按原调用顺序接纳并提交。Model、Tool、Scheduler 不能直接修改 RunState。
- **RunState** 拥有已接纳 History、Pending/CallRecord/Attempt、Budget 和 Final；`Revision` 是逻辑事实序号，不等于 Store version、lease epoch、Provider/RPC ID 或 trace ID。
- **Lifecycle** 拥有持久记录包装和恢复执行权证据：`StoredRun.Version`、`Lease/OwnerEpoch` 与 State.Revision 各自独立；Store 返回已保存事实，不驱动下一步。
- **Context** 拥有派生 `ModelInputView` 和来源/预算报告；它读取历史快照但不覆盖历史。R5a 不依赖 Memory，R5b 才增加 scoped Reader。
- **Memory** 拥有长期数据及其 scope/source/TTL/generation；Reader 返回输入数据，maintenance 只消费已提交 revision，二者都不是在线 RunState。
- **Tool** 拥有 Registry/config snapshot、PreparedBatch 和 Outcome 分类；Executor 执行工具调用（R6 可受控并行）并返回 Outcome，不归并或提交。真实外部效果由 receipt/evidence 证明，不由返回 error 的有无推断。
- **Scheduler** 只管理 Run 级调度与资源（队列、worker、背压、并发上限及租约协调），不持有工具结果或 RunState；运行事实仍由 Driver 提交。

### 4.3 模块输入、输出、错误与扩展 Seam

| 模块 / 状态 | 输入 | 输出 | 错误与 Unknown 契约 | 写入所有权与扩展 Seam |
| --- | --- | --- | --- | --- |
| **Driver** / R0 实现 | `Run(ctx,input string)`；`New` 注入 Model、具体 reader、limits | `Result,error`：Final、完整 History、实际 attempts | 非法协议/参数和明确 Model/Tool error 以 typed terminal error 返回；无持久 Unknown 恢复 | 当前局部事实唯一写者；R2 原位演进，不新增 loop |
| **Driver** / R1a 候选 | Host 提供的可信 principal、本次 Run 的不可变 Tool/policy 配置快照和 limits；Model 只提供调用提案 | 由同一 Driver 返回运行结果或可判定错误 | 未建立可信身份时不得调用 Tool；批授权拒绝时不派发任何调用 | 将可信 principal 和同一配置快照传给 Tool 批预检；仍以 Driver 私有局部事实驱动，不引入 RunState |
| **Driver** / R2+ 候选演进 | 沿用 R1a 的可信输入；R3+ 增加 Resume/Cancel command | RunView/interruption/typed error | 外部结果不可知时进入 RecoveryRequired，不能虚构 Tool message；stale command 无新增 I/O | R2 原位物化 RunState，Driver 仍是唯一控制状态写者；新增命令不新增 loop |
| **Model** / R0 实现；Provider R1b | ctx、owned Request、同轮 ToolDefinitions | Response；候选 Usage/typed provider error | 非法 role/finish/ID/args 属协议拒绝；length/incomplete 非 final；已发出 Provider 请求结果不明时不默认盲重发 | 不写 RunState；Provider Adapter 只翻译 wire，不获得 Tool 或 Driver |
| **Tool** / R1a 候选；R0 仅具体函数 | R1a：Driver 传入的可信 principal、固定 Registry/policy 配置快照、已验证 args、invocation ctx；R2+ 才增加 CallKey/attempt | PreparedBatch、Outcome、可选 EvidenceRef | Denied/Blocked 无新增 Tool I/O；BusinessFailed 是明确业务事实；已派发后超时/断连/损坏为 Unknown，剩余 sibling 停止 | 对全批校验并授权，全部通过才允许 Invoke；不写 RunState；本地/MCP Adapter 在 Tool seam 接入，重试策略不得隐藏 attempt |
| **RunState / Reduce** / R2 候选 | 当前 State、完整 Event（含 clock/ID 等确定数据） | 新 State 或非法转移 error | 非法 Event 不产生部分修改；迟到/stale 结果按 CallKey/attempt/revision 拒绝或核验，不覆盖新事实 | 纯值转换，无 ctx/I/O；只有 Driver 提交；schema 由 R2/R4a 决策 |
| **Lifecycle / Store / Recovery** / R3–R4 候选 | State/Event、command ID、claim/epoch、外部 evidence | StoredRun、Lease、RecoveryPlan、持久化 ACK/error | commit ACK 丢失先按 command/event ID load 核验；外部 Unknown 保守 hold；CAS 失败不等于外部效果未发生 | 拥有持久包装/lease，不拥有在线控制权；Store/evidence Adapter 按 R4a/b/c 替换 |
| **ContextEngine** / R5a 候选 | 历史快照、可信 policy、ToolDefinitions、budget；R5b scoped memory | owned ModelInputView、来源选择报告、估算/辅助用量 | 硬预算或必要输入失败则零主模型；摘要辅助失败按 ADR 明确处理；miss 不等于 error | 只写派生 view，不改历史/Memory；Summarizer 是独立计量辅助 I/O |
| **Memory** / R5b 候选 | scoped query、已提交 revision/range/digest、maintenance operation ID | entries、generation、maintenance report/error | 无记录是 miss；存储错误不能静默当 miss；维护失败不反转已完成 Run，重做按 operation ID 去重 | 只拥有长期数据；Reader 与 post-commit maintenance 分开，Store 由 R5b ADR 选择 |
| **Scheduler** / R6 候选 | Host Submit、cancel、worker/lease trigger、资源预算 | 入队 ACK/backpressure、RunView 转发、worker/queue 指标 | 队列满返回明确 backpressure；stale worker/lease 不得新派发或提交；取消不表示外部效果已撤销 | 只管理 Run 级调度与资源；复用 Driver Interface，不接纳工具结果或另建 RunState；分布式 Adapter 需新 ADR |

**R1a 可信身份链（候选）：** Host 在信任边界内验证调用者身份并确定 `principal`，连同服务端选定的配置快照交给 Driver。Driver 在本次 Run 内固定两者，不从提案或参数提取身份，再将二者交给 Tool 按快照中的策略逐项授权。模型文本、Tool 参数、MCP annotations、Memory 和可见工具定义都不能授予权限；任何一项未获授权，整批不执行。身份来源的具体实现和 Go 签名由 R1a 规格决定。

跨模块错误值必须可判定并保留 `errors.Is/As` 原因；展示给模型的安全 Tool 错误、返回 Host 的 terminal error、写入 ledger 的外部事实和 Observe 的诊断是不同投影，不能用字符串或单次 `error != nil` 互相替代。

### 4.4 依赖注入、预算与并发所有权

**依赖注入**

1. Host 在构造时注入 Model、Tool、Store、Context、Memory、Clock/ID 等依赖及不可变配置；不使用全局当前 Run、service locator 或由业务 Adapter 暗中创建另一 Driver。
2. 每 Run 固定 model/tool/context/policy config snapshot；principal 来自 Host 认证，模型文本、MCP annotations 和 Memory 不得提升权限。凭据只存在于具体 Adapter 配置，不进入 RunState/Event/快照。
3. `context.Context` 随调用传递并用于取消/deadline，绝不持久化；reducer 所需时间、ID 和随机数据由 Driver 注入 Event，保证纯转换与可重放。
4. 测试与生产跨越相同公共 seam；替换的是 Model/Provider、Store 等 Adapter，不替换 Driver loop。一个实现时不提前建立假想工厂或插件系统。

**预算所有权**

- Driver 在进入 I/O 前预留主模型、辅助摘要、Tool attempt、并发、deadline 和输出/结果字节预算；未实际发起的 I/O 不消耗 attempt，已发生开销即使结果 Unknown 也不能记零。
- Model/Provider 返回实际 usage 或 unknown；Context 的 token/byte 估算只用于准入，不能替代 Provider 结算。辅助摘要独立标识、计量和审计。
- Tool 的每次 retry 都是新 Attempt 并受总额度约束；Scheduler 的队列长度、worker 数和每 Run 并发另有硬上限，不能靠增加 worker 绕过 Run budget。
- R0 已有 model/tool 次数、request/response/result 字节和 timeout；持久预算、跨恢复结算与多 worker 资源预算分别由 R2/R4/R6 验收。

**并发与所有权**

- 每 Run 同一时刻只有一个控制写者；不同 Run 不共享可变 history、CallID 集合或 Result。共享 Model/Tool/Store 必须声明并发安全，R0 已由独立并发 Run 和 race 测试覆盖当前范围。
- R3 等待审批释放 worker/claim；R4c 以 claim/epoch 拒绝 stale commit，但不能据此推断旧 worker 的外部请求已停止。证据不足时 hold，不启动新效果。
- R6 才允许多 Run worker，以及 Tool Executor 在限额内并行执行同批符合条件的工具调用。Executor 返回 Outcome；Driver 按提案中的原调用顺序接纳并提交，不按返回先后归并。迟到结果只能作为带 CallKey/attempt/evidence 的候选事实，不能绕过 Driver 直接写状态。
- Observe、Evaluation 和 Memory maintenance 不持有在线写锁；它们消费已提交快照/事件，失败不得把已接纳事实改成另一结果。

### 4.5 关键 Go 形态示例（候选，不冻结早期实现）

以下片段只展示关键值关系，不是完整结构体清单或占位 Interface。命名可在 ADR 评审校正，不以代码片段替代实现。由新课程工程场景独立定义 model.Message、model.ToolCall 和 tool.Spec 等中立协议；组织共享复制和校验函数，禁止长期并行消息协议。历史模型不构成兼容契约。

~~~go
// runstate: value object; do not persist live ctx or pointers to interfaces.
type RunState struct {
    RunID, ConversationID, TenantID string
    Phase Phase
    Step, MaxSteps int
    Revision uint64       // monotonically advances on accepted events
    SchemaVersion uint32
    ConfigVersion string  // tool/model/context policy binding
    History []model.Message
    Pending []CallKey     // in proposal order, references Calls
    Calls []CallRecord    // logical call + ordered attempts
    Interrupt *Interrupt
    Budget BudgetState
    Final *FinalResult
}
type CallKey struct { Step, Index int; ProviderID string }
type CallRecord struct {
    Key CallKey
    ToolName string
    Args json.RawMessage
    ArgsDigest string
    Status CallStatus
    Attempts []Attempt
    Result *model.Message // sanitized only after verified result
}
type Attempt struct {
    ID string
    Outcome OutcomeKind
    IdempotencyKey, EvidenceRef string
}
// Reduce is deterministic. Clock/ids are supplied as event data.
func Reduce(s RunState, e Event) (RunState, error)
~~~

Revision 是逻辑事件序号，与 Store version、源 transcript revision、schema version、fencing token 分开；不能互换。CallKey 采用步数+批内索引+模型 ID，允许不同轮次模型重复 ID；内部 operation ID 另绑定 tenant/run/config/args。必须复制 byte slice、结果、事件数据，防止 IO 方修改已接纳状态。稳定快照可以序列化；不将 ctx、mutex、client、函数、凭据写入。

~~~go
// model: define a neutral protocol and explicit request.
type Request struct {
    Messages []Message
    Tools []ToolDefinition
    MaxOutputTokens int
}
type Model interface {
    Generate(context.Context, Request) (Response, error)
}
// tool: metadata fetched once during registration, prepared facts per call.
type Tool interface {
    Spec() Spec
    Invoke(context.Context, Invocation) (Outcome, error)
}
type Outcome struct {
    Kind OutcomeKind
    Content string
    EvidenceRef string
}
// runtime: only public orchestration entry, all methods use same driver.
func (r *Runtime) Start(ctx context.Context, req StartRequest) (RunView, error)
func (r *Runtime) Resume(ctx context.Context, cmd ResumeCommand) (RunView, error)
func (r *Runtime) Cancel(ctx context.Context, cmd CancelCommand) (RunView, error)
func (r *Runtime) Get(ctx context.Context, id string) (RunView, error)
~~~

Model Request 令工具定义随模型输入同轮固定；不引入历史 ToolBinder 兼容层，Provider Adapter 只由唯一 Driver 调用。定义 FinishReason、Usage；明确 stop/final、tool_calls、length/incomplete、未知 reason。解析/角色/ID/参数校验不产生 I/O。未知 finish reason fail closed 或显式可配置；不把截断内容当成功最终答案。

Invocation 包含 logical CallKey、attempt ID、经过验证的 args、可信 principal 信息/权限、幂等 key（若工具真正对应后端作用域）。不将模型提供的 claimed principal、annotations、memory text 当权限。Tool return error 表示调用基础设施错误；Outcome 按下面语义保存，不允许简单把 error != nil 等同业务失败。

~~~go
// Lifecycle store owns version + claim; revision remains inside State.
type StoredRun struct { State runstate.State; Version uint64; OwnerEpoch uint64 }
type RunStore interface {
    Load(ctx context.Context, key RunKey) (StoredRun, error)
    Create(ctx context.Context, state runstate.State) (StoredRun, error)
    Claim(ctx context.Context, key RunKey, expectedVersion uint64) (Lease, error)
    Commit(ctx context.Context, lease Lease, version uint64,
        event runstate.Event, next runstate.State) (StoredRun, error)
    Release(ctx context.Context, lease Lease) error
}
type ContextEngine interface {
    Build(ctx context.Context, p InputContext) (ModelInputView, error)
}
~~~

RunKey 含 tenant/runID；Lease 是服务端生成且有 epoch 的实际所有权凭据，不是从请求转发的字符串。Store 需事务验证 claim/epoch/version、原 revision、schema、状态+attempt 记录的原子提交；若持久提交响应丢失，重新 load/核验同 event id，不直接重复 effect。早期内存 Store 可用独占 claim，R4 才要求持久存储/重启。持久实现先单进程 SQLite 或轻量本地数据库（待 ADR 验证事务、并发/依赖与 Windows/Linux CI），不提前引入集群。

ContextEngine 返回 owned messages、同轮 defs、来源/选择报告、预算估计，绝不调用主模型。辅助 Summarizer 在 engine 契约内走独立 tagged 调用、独立预算，失败行为明确；若复用 provider，不能将其当不同 loop。Memory service 由 context engine 查询；写入由专门 post-commit maintenance 触发并记录，失败不反转已完成的 Run。

## 5. 状态与执行生命周期

### 5.1 控制权转移与事实接纳

| 场景 / 状态 | 控制权转移 | I/O 与事实接纳 | 禁止行为 |
| --- | --- | --- | --- |
| **直接 final** / R0 实现 | Host→Driver→Model→Driver→Host | Driver 校验 Finish/role/content，接纳 assistant final 后返回 Result | Model 不写 history；未校验响应不得成为 Final |
| **Tool→Model→final** / R0 实现 | Driver 先校验提案 CallID/name/args 和剩余预算→固定 document.Read→Driver→下一次 Generate | Tool 返回后检查 ctx/error/result bytes/UTF-8，使用已验证提案 ID 构造关联结果；assistant proposal 与 tool result 作为完整组一次接纳，再进入模型 | Tool 不能自行写 history；不接纳半组；不绕过剩余模型预算 |
| **协议/参数预检失败** / R0 实现 | Model→Driver；Driver 不调用 Tool | 非法角色/Finish/CallID/name/args 或重复 ID 在读前以 `ErrProtocol` 返回 | 不执行本次提案；不把可见 definition 当完整运行时校验 |
| **读前预算失败** / R0 实现 | Model→Driver；Driver 不调用 Tool | 模型提案响应超出字节限额，或工具次数／后续模型次数不足，返回 `ErrBudget`；保留已经发起的 Model attempts 和之前已接纳的历史 | 不增加 Tool attempts，不接纳本次提案 |
| **读后预算失败** / R0 实现 | Model→Driver→`document.Read`→Driver→Host；不再调用 Model | 工具结果超出字节限额，或加入候选消息组后下一轮请求超出字节限额，返回 `ErrBudget`；保留实际 Model/Tool attempts，不接纳本次 assistant/tool 消息组 | 不把已发生的读取算成未执行，不接纳半组 |
| **整批授权/策略拒绝** / R1a 候选 | Host→Driver→Tool 传递可信身份和配置；Model→Driver 仅提供提案 | Tool 批预检检查注册、schema、principal/policy/budget；Denied/Blocked 无新增 Tool I/O，结果交由 Driver 接纳 | 整批非法或拒绝不得产生任何 Tool 效果；审批不替代认证授权 |
| **明确 Model/Tool 失败** / R0 实现；候选分类 | Model/Tool→Driver→Host | R0 model/tool error 以 typed terminal error 返回并保留实际 attempts；候选区分协议、基础设施与 BusinessFailed | 不用零 attempts 掩盖已发起 I/O；不把业务失败证明为无任何副作用 |
| **结果 Unknown** / R1 分类；R2/R4 恢复候选 | Model/Tool→Driver；R1 停止同批，R2 才进入 RecoveryRequired | R1 返回可判定的 Unknown 并停止，不伪造回填；R2 记录 attempt/已知 evidence；R4 通过只读 receipt 查询或人工处置后再接纳事实 | 不虚构 success/failure/not-started；不立即重发未知写；不让 Observe 猜测结果 |
| **取消** / R0 实现；R3+ 命令候选 | Host/context→Driver；Driver 不再启动新动作 | R0 在 I/O 前后检查派生 ctx，保留已发生 attempts，未接纳响应可丢弃；候选提交 Cancelled 后保留 pending/unknown evidence | 取消不回滚读取或外部写；不承诺不合作 Adapter 瞬时停止；Cancelled 不复活同 Run |
| **暂停 / 审批** / R3 候选 | Driver→Host：提交 WaitingApproval 后返回 interruption 并释放 worker/claim | 在当前 Store 保存 request ID、revision、proposal digest、policy/config binding；等待期间无 Tool I/O；R3 进程丢失仍不可恢复 | 不在内存等待时占用执行权；不把审批当认证或永久授权 |
| **审批恢复** / R3 候选 | Host Resume→同一 Driver→当前内存 Store | 重新验证 principal、revision、proposal digest、policy/config、approval decision 和预算，取得当前执行权后继续原等待提案；进程丢失不可恢复 | 不接收 stale/conflict decision；不跳过撤权检查；不创建第二恢复 loop |
| **稳定检查点恢复** / R4a 候选 | 新 Host/进程 Resume→同一 Driver→durable Store | 验证 schema/config、load 稳定 Ready/WaitingApproval/Terminal，取得 claim 后按对应状态继续；WaitingApproval 再核验其 decision binding，Ready 不要求审批 decision | 不把 R4a 当外部效果恢复；不执行不确定外部写；不以反序列化成功代替 durable ACK/claim |
| **外部效果恢复与接管** / R4b/R4c 候选 | Host Resume→同一 Driver→Store/evidence；R4c 额外验证 claim/epoch | 先按 operation identity 只读核验 receipt/NotStarted/Unknown，再复用已知结果或保守 hold；R4c 拒绝 stale commit，旧 owner 状态不明时不新派发 | 不盲重发未知写；不把 CAS 当外部 fencing；不让旧 owner 或第二恢复 loop 绕过 Driver |
| **终止返回** / R0 实现；R4 durable 候选 | Driver→Host | R0 校验 final 后返回；durable 阶段先收到状态 ACK 再宣称已恢复/已持久终止 | 不把 Store commit 响应丢失当未提交；不以进程返回证明外部 exactly-once |

R0 读后两种 `ErrBudget` 分支在 [Driver 源码](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L112-L140) 中都位于读取之后、历史接纳之前。在 [`TestR0X04_ByteBudgets` 的 `tool_result` 和 `next_request` 用例](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L220-L264) 的超限分支中，Model 和 Tool 各调用一次，历史只保留用户消息。

控制权的每次转移都以显式输入/输出为界：Model 只建议，Tool 只执行并报告，Store 只保存/读取，Scheduler 只提供执行机会；**只有 Driver 能把这些结果接纳为控制事实**。下图和后续时序均为候选目标，R0 的实际停止/取消语义以 [R0 规格](../architecture/stages/R0.md) 与验收证据为准。

### 5.2 状态转换图

**图状态：目标规划；不是当前实现证据。**

~~~mermaid
stateDiagram-v2
    [*] --> Ready: accepted request
    Ready --> BuildingInput: reserve round / budget
    BuildingInput --> ModelRunning: valid input / persisted intent
    BuildingInput --> Failed: invalid history / input budget
    ModelRunning --> Completed: valid final accepted
    ModelRunning --> ToolsPending: valid call proposal
    ModelRunning --> Failed: definite model/protocol failure
    ModelRunning --> RecoveryRequired: uncertain model attempt
    ToolsPending --> WaitingApproval: policy asks
    WaitingApproval --> ToolsPending: valid approved decision
    WaitingApproval --> Failed: reject / policy denial
    ToolsPending --> ToolsRunning: batch validated + authorization + intent
    ToolsPending --> Failed: invalid/forbidden/budget
    ToolsRunning --> ToolsRunning: accept per-call outcome
    ToolsRunning --> Ready: all results known and ordered commit
    ToolsRunning --> RecoveryRequired: unknown effect / ambiguous commit
    RecoveryRequired --> Completed: verified model final accepted
    RecoveryRequired --> ToolsPending: verified model proposal / safe remaining work
    RecoveryRequired --> ToolsRunning: verify/reuse pending result
    RecoveryRequired --> Ready: all known, atomic history commit
    Ready --> Failed: exhausted budget
    WaitingApproval --> Cancelled: cancel before send
    ToolsRunning --> Cancelled: no further execution; retain uncertainty
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
~~~

所有 nonterminal 可因取消/明确失败停止，图为主边。Cancelled 禁止继续执行，pending evidence 仍可通过只读查询/人工审计得到，不允许复活同 run；若用户明确要求恢复而非取消，操作使用 Pause 或 RecoveryRequired。ModelRunning 的不确定 provider work 与工具业务副作用分开（重发可能重复计费，默认不盲重发）；若 model 调用已返回且未接纳，记录响应证据而非静默跳过。State machine 不需要把短暂构建每个内部函数写成状态；只有可观察、可中断、恢复意义明确的边界进入 Phase。

| 状态 | 驱动下一步 | 持久化事实/边界 |
|---|---|---|
| Ready | 检查预算/创建轮次 | 固定历史 revision、选定 config；可安全重新构建 |
| BuildingInput | build + budget check | 派生 view；辅助用量/来源；未写入原历史 |
| ModelRunning | 主 Model 一次 attempt | model intent/start、已消耗预算；接受 response 与下一状态原子提交 |
| ToolsPending | 规划整批/预检查/审批 | 助手请求与 pending keys、args digest |
| WaitingApproval | driver 返回 RunView 并释放 worker/claim | interruption id、绑定参数与策略版本、决策 |
| ToolsRunning | 逐 call 记录意图、执行、提交 | 已知结果、attempt id、未决状态；崩溃后未决不能视为未执行 |
| RecoveryRequired | 查询结果或要求人工处置 | 副作用未知原因、证据；不调模型继续 |
| Completed/Failed/Cancelled | return final，释放 | 终态、原始事实。快照可读但不再驱动 |

模型 attempt 结果不明时默认不重发。若恢复证据已包含可验证且未接纳的返回响应，Driver 只做校验与接纳：合法 final 进入 Completed，合法工具提案进入 ToolsPending；这一步**不重新调用 Generate**。无法验证响应完整性/归属，或只能证明请求可能已发出时，保持 RecoveryRequired 并记录实际/unknown 用量。

### 5.3 正常请求序列与模型预算

**图状态：目标规划；不是当前实现证据。**

~~~mermaid
sequenceDiagram
  participant H as Host
  participant D as Driver
  participant S as RunStore/State
  participant C as Context Engine
  participant M as Model
  H->>D: Start(principal, input, budget)
  D->>S: Create + Claim
  D->>S: commit BeginRound
  D->>C: Build(history snapshot, same round tool defs)
  C-->>D: owned ModelInputView + estimate/report
  D->>S: commit ModelIntent (attempt id)
  D->>M: Generate(request, deadline)
  M-->>D: response + usage
  D->>D: validate role/finish/calls, calculate actual usage
  D->>S: commit accepted response/final or pending
  D-->>H: if final, snapshot + result
~~~

Driver 用显式 transition 拆分 Start/Advance/Resume，一次 claim 内可同步驱动多个阶段。轮次限额（主模型、辅助摘要分别计数）、总 tool attempts、时间/输出/结果字节、真实输入 token estimate 与 provider usage 分开。剩余预算为零之前停止新 I/O；对已发生的开销记录实际 usage 或 unknown，不用零掩盖。Provider 没有 tokenizer：只提供 message/byte 硬上限及有标注的估算；有 tokenizer 才可给 token 精确预估，provider 计量为结算事实。

### 5.4 工具调用

**图状态：目标规划；仅示意初期串行工具执行，不是当前实现证据。** R6 允许 Executor 受控并行执行，Driver 仍按原调用顺序接纳并提交结果；只有完整有序的消息组才进入下一次主模型调用。

~~~mermaid
sequenceDiagram
  participant D as Driver
  participant X as Executor
  participant A as ACL/Approval
  participant S as Store
  participant T as Tool / MCP
  D->>X: Prepare entire call batch
  X->>A: validate identity, schema/policy, authorization
  A-->>X: deny/approve-required/allowed
  X-->>D: immutable PreparedBatch
  D->>S: commit approval or batch intent
  loop each eligible logical call (ordered initially)
    D->>S: commit attempt intent (before external I/O)
    D->>X: Invoke(call, attempt, context)
    X->>T: local Invoke / MCP tools/call
    T-->>X: transport response or error
    X-->>D: typed outcome + evidence
    D->>S: commit call outcome (per call)
  end
  D->>S: commit full ordered tool message group once
~~~

工具批前校验完整 ID、名称、注册、schema 的运行时最低限、policy、principal，整批否决时无工具效果。业务参数由工具再验证；结构 JSON 校验不等于完整 schema。R1a 先覆盖教学场景的能力级 ACL，但身份仍由 Host 建立并按 §4.3 传递；后续再扩展资源、租户授权和 Host 验证方式。Visible definitions 是 capability presentation，不是授权。审批等待时授权可能过期；resume 重新校验 principal、资源、schema/config/digest、decision 与 request ID；不得默认复用旧执行权。

| Outcome/事实 | 证据 | 驱动动作 |
|---|---|---|
| NotStarted | 队列/本地 preflight 明确未发出 | 可在新授权与预算下执行；恢复时仍核验 |
| Succeeded | 接纳与逻辑操作绑定的结果 | 写入 per-call record，最终回填 |
| BusinessFailed | 明确 tool-level 失败（可安全向模型展示） | 安全错误 tool message；不能因为失败就推断没有任何副作用 |
| Unknown | 已发请求，超时/连接中断/响应损坏/结果预算拒收后无法证明；保存失败 | RecoveryRequired，剩余 sibling 不自动执行；不能回填虚假失败 |
| Denied/Blocked | 授权拒绝、前序异常、预算耗尽 | 无新的 I/O；记录原因 |

明确读取类 retry 资格：只读且明确临时错误、remaining deadline/budget 允许。若 write 可重放，必须后端证明同 key + scope + payload digest + 有效期 + 去重语义，key 不能是 ProviderID 或请求 ID。每个 retry 是独立 Attempt，但同 logical operation；每次开始前保存意图。重试直接设计为 Executor 的可见策略，不允许包装层隐藏尝试或多层同时 retry。结果体过大仍保留业务事实与 receipt，必要时引用外部安全制品/显式保守 hold；字节限非失败证明。

对 MCP：区分 isError、RPC error、transport error，单靠 RPC error 不能证明未执行；Remote annotations 不赋权；MCP RPC id 仅 session 相关。未知写结果不得重连立即重发。重新发现与注册必须原子换 config snapshot，旧 run 按原版本或显式不兼容拒绝。

## 6. 生命周期：Checkpoint、HITL、恢复与 Replay

### 6.1 暂停 / 审批

**图状态：目标规划；不是当前实现证据。**

~~~mermaid
flowchart TD
  P["ToolsPending → batch validate"] --> A{"Permission allowed?"}
  A -- no --> F["Failed, zero effects"]
  A -- yes --> B{"Approval required?"}
  B -- no --> T["Attempt intent → execute"]
  B -- yes --> W["Commit WaitingApproval + request binding"]
  W --> Ret["Return interruption; release lease/worker"]
  Ret --> D["Authenticated decision command"]
  D --> C{"Current version, decision binding, policy valid?"}
  C -- no --> E["Reject stale/invalid command; no I/O"]
  C -- yes --> O{"Approve?"}
  O -- no --> F
  O -- yes --> Re["Commit decision, take/revalidate claim"]
  Re --> T
~~~

Interrupt 内保存 runID、requestID、revision、proposal digest、tool scope、policy/config version、expected action、可选 expiry。Decision 是来自已验证 actor 的命令，首次合法 decision CAS 持久保存；重复同 ID 可幂等读取，冲突拒绝。审批默认按整批，R4 后才考虑 per-call。候选决策采用拒绝则终态失败；未来可 ADR 选择可继续的拒绝结果，但不能悄悄更改行为。

### 6.2 持久化、恢复执行权及核验

**图状态：目标规划；不是当前实现证据。**

~~~mermaid
sequenceDiagram
  participant H as Resume host (new context)
  participant D as same Driver
  participant S as Durable Store
  participant B as Backend / OutcomeSource
  H->>D: Resume(runID, expected revision, identity)
  D->>S: Load/validate schema+config
  D->>S: Claim CAS owner epoch
  S-->>D: ownership + current version
  D->>D: classify stable wait/ready/uncertain/terminal
  alt uncertain call/commit
    D->>B: read-only lookup (operation ID)
    B-->>D: verified receipt / not-started evidence / unknown
    D->>S: compare current revision + commit evidence
  end
  alt safe and authorized
    D->>D: continue same state-driven loop
  else unknown/denied/terminal
    D-->>H: hold / blocked / final (no new effect)
  end
  D->>S: Release
~~~

恢复必须区分四种事：快照（序列化）、可靠保存（durability ACK）、获得执行权（claim+fencing）、业务执行事实（外部 receipt 或去重）。CAS 版本只能阻止同一记录被旧写更新，不阻止旧 worker 已经打出的外部请求。claim 过期后旧 owner 可能仍运行；提交按 epoch 拒绝旧 worker；外部系统若不支持 fencing/idempotency，启动新 worker 先 hold/核验未知事实，不自动 invoke。R4a 先持久化稳定状态与重启；R4b 再记录外部 intent/receipt 与恢复核验（强制单进程单活、真实 kill 并确认旧进程退出后才恢复；不允许竞争接管）；R4c 验证单活接管、旧 owner 提交拒绝，以及无法证明旧 owner 已停时 hold。R6 才引入实际并行 worker lease/renewal/跨进程竞争。不能以进程内 mutex 或 gob roundtrip 宣称 durable recovery。

持久化候选策略：R4a–R4c 逐步引入事务性的快照 + per-call attempt ledger（不是完整 event sourcing）。稳定边界保存+执行前意图；状态/ledger 合同 atomically committed；对两个提交之间的 crash 做 fault injection。Checkpoint 可定义 Ready/WaitingApproval/Terminal 与 active intent；active state 只能用于恢复核验，非自由恢复入口。schema version 与 config revision 在 migration ADR 中处理，未知版本不反序列化执行。

| crash 点 | 已保存事实 | 合法恢复 |
|---|---|---|
| 未写 intent | proposal 可见；没有合法已派发 attempt | 持有 claim 且可信系统证据允许才执行 |
| intent 写成功、调用前 crash | 已有 intent，不知道发送与否 | 默认 Unknown，核验 NotStarted 后再 invoke |
| 后端成功，结果返回前 crash | intent，无 accepted result | 查询 receipt；复用结果或保守 hold |
| 结果已写入 ledger、组尚未回填 | per-call known | 不重做，收集剩余/组装一次 |
| 组已 commit，返回前 crash | 新 revision/history | 恢复从 Ready 或 terminal，不追加重复结果 |
| Store commit 结果丢失 | 可能已 commit | 用 command/event ID + load 检验状态，不重做 effect |
| Approval 已记录、尚未执行 | decision 与 digest | 重新授权/claim 检查，继续同 proposal |

Replay 是对既有事实生成计划，不是重调 LLM 或任意工具，更不是“重新播放用户输入”。PlanRecovery/PlanReplay/InspectToolOutcomes 的验证逻辑可迁移但返回明确 action。逐项复用可靠结果或允许符合后端幂等资格的调用；Unknown 默认冻结当前批；只有全部结果验证且原序匹配，才推进 history。取消是停止继续而不是回滚 external effect。若外部写不可查询且不具幂等能力，需要人工或补偿流程的业务决定，不由 LLM 擅自重试。

## 7. Context / Memory 与历史数据流

**图状态：目标规划；不是当前实现证据。**

~~~mermaid
flowchart TD
  H["Run history — append-only, trusted structure"] --> V["Validate complete turns/tool groups"]
  P["Trusted system instructions + policy"] --> B["Context Engine"]
  T["Registry snapshot / tool definitions"] --> B
  V --> W["Complete turn selection"]
  W --> C{"Budget pressure?"}
  C -- no --> B
  C -- yes --> S["Optional summary of OLD prefix"]
  S --> B
  R["Scoped memory selection + source validation"] --> B
  B --> K["Count all inputs + schema + reserve output"]
  K -->|valid| I["ModelInputView (owned, provenance)"]
  K -->|too large| F["Typed budget failure / no Model call"]
  I --> D["Driver main Model.Generate"]
  D --> A["Accept validated response into history"]
  A -. "after durable source revision" .-> U["Explicit memory maintenance"]
  U --> R
~~~

这里最重要的是短期上下文与长期记忆的事实边界。历史包含经过校验的对话协议；压缩摘要、MCP content、memory、retrieved documents 都是输入数据而不是系统指令。消息协议完整性规则：原始用户轮次优先，保留最新完整轮次与所有已接纳 assistant-call/tool-result groups；未完成的 pending 总是留在 state，不能发送给模型。Context Engine 在需要前置 summary I/O 之前先做不会改变的硬预算检查；选择后再统计 system、工具 schema、背景标识、输入与预留输出，总预算超限则 explicit fail。不能把 maxMessages 或 bytes 宣称为 token。

策略组合固定顺序（不搞通用插件链）：读取可信 system / policy → validate source → select full turns → 必要时 summarize 被移除旧前缀 → select memory（去重、绑定 scope/来源/有效期，按余量裁剪可选 memory）→ 校验/计量最终 view → 主 Generate。Memory miss 是无记录；错误不能等同 miss，可按 ADR 选择可选 memory fail-open 但必须显式标记，默认失败不调用模型。重复构建可能重复摘要调用，R5a cache keyed by transcript revision+policy+model 可选；不将缓存当权威。

Memory store 以租户/会话 scope + entry identity 管理，来源使用 transcript revision/range/digest、可信宿主 ACL、版本/TTL。简单存储在 R5b 引入，更新触发：只从 committed history 生成候选，保存/替换/失效用 store generation CAS，来源 revision 不充当存储 CAS token，普通 Put 需要策略约束。摘要内容不可自动成为永久用户事实；模型不能自行授予 scope，敏感字段需过滤。Memory 更新失败通过维护报告/metric，不篡改 Run 完成结果，重做按维护 operation ID 去重。

## 8. 阶段架构、Package 布局与能力依赖

阶段编号稳定，内部里程碑是各自可验证的演进增量，不是固定课程周。canonical 交付顺序为 **R0 → R1a → R1b → R2 → R3 → R4a → R4b → R4c → R5a → R5b → R6 → R7**。每一步从上一验收 SHA 演进同一 Runtime，须重新确认最新 main、stage spec、ADR 和授权；技术上前置已满足不等于获得实施授权。

| 基线 | 前置能力 | 新的工程约束 / 最小能力 | 验收边界与下一问题 |
| --- | --- | --- | --- |
| R0 Minimal | 无前置 | 一个同步 Driver、中立角色/调用 ID 协议、确定性 Model、一个固定只读本地文档读取 Tool、有限调用预算 | user→model→tool→model→final，可直接回答，非法提案零工具调用；无 Registry/MCP、显式状态或恢复 |
| R1a Tool core | R0 | 多能力发现、Registry/Executor、全批预检、授权、结果分类 | 完整有序组、整批拒绝零效果；尚无远程协议和可恢复 ledger |
| R1b Remote adapters | R1a | MCP 与真实 Model Provider Adapter 按批准选型接入 | 本地/远端同一入口；未知远端结果停止，不伪造回填；尚无可恢复 ledger |
| R2 State-driven | R1a+b | 物化 RunState/纯 reducer/单 writer；per-call attempt、部分结果、不确定性与观察投影 | 同一 Driver，非法转移无变化，已知/未知/未开始分离，无持久化 |
| R3 Interruptible | R2 | pause/approval/resume、内存状态存取、决策绑定与权限重新检查 | 等待释放执行资源；覆盖重复、撤销、拒绝/取消；进程丢失无法恢复 |
| R4a Durable state | R3 | 本地事务存储、schema、revision、ACK，稳定边界真实重启 | 不执行不确定外部写；恢复稳定状态、损坏/不兼容拒绝 |
| R4b Effect recovery | R4a | 强制单活的持久 intent/receipt/ledger、核验与 replay plan、partial batch | 确认旧进程退出的 kill/restart 多 crash window、已知结果复用、未知 hold、失败事实不等于未执行 |
| R4c Ownership | R4b | 可信单活接管、claim/CAS/epoch 与 stale commit；旧 owner 不确定时阻止新派发 | 区分新旧执行权与外部 fencing；不假称多 worker 已实现。R4a/b/c 全通过才 R4 完整 |
| R5a Context | R4c | owned ModelInputView、完整 turn/组、输入预算、可选摘要 | 与历史分离、超限零主模型、来源标识、辅助 I/O 独立 |
| R5b Memory | R5a | 独立长期数据、scope/source/TTL、维护及 generation | 污染/失效/跨租户拒绝，维护失败不反转完成；R5a/b 全通过才 R5 完整 |
| R6 Concurrent / Observable | R5b，且复用 R4c 所有权语义 | Scheduler 管理 Run 队列、worker 及资源，协调 lease/renewal/fencing；Tool Executor 受控并行执行并返回 Outcome；Driver 按原调用顺序接纳并提交；trace/metrics | 验证多 Run 背压、取消、worker 竞争/失效、资源隔离和低基数指标；让原顺序靠后的调用 Outcome 先从 Executor 交到 Driver，验证 Driver 仍按原调用顺序接纳并提交，只向模型回填完整有序组，Scheduler 不参与归并 |
| R7 Production-oriented | R6 及全部历史关键回归 | Evaluation、Safety 综合验证、可靠性、Deployment 与版本治理 | fixture 评估、故障/版本回退演练、SLO/威胁模型；不承诺企业级平台 |

安全不是 R7 才引入：R0 固定 allowlist/严格参数/无凭据，R1 权限与协议不可信，R2 不确定事实与状态隔离，R3 再授权，R4 副作用与执行权，R5 provenance/tenant，R6 资源隔离与敏感观测，R7 综合威胁模型及回归。后阶段基线均要求前阶段回归通过。

### 8.1 目标 Package 布局与实现边界

以下是**目标布局，不是创建任务**。带“规划”的路径只能在对应阶段出现真实调用者和测试后创建；当前不存在即未实现。一个根 `go.mod`、一个 canonical Runtime，不为阶段复制 module，不预建空目录。

~~~text
.
├── go.mod                              # 实现：R0，stdlib-only
├── cmd/runtime/main.go                 # 实现：R0 Host / 离线 CLI composition root
├── internal/
│   ├── model/                          # 实现：R0 中立协议与 Scripted
│   │   └── provider/                   # 规划：R1b，按选定 Provider 创建 Adapter
│   ├── document/                       # 实现：R0 固定只读能力；R1a 迁移后删除冗余实现
│   ├── runtime/                        # 实现：R0 Driver；R2 原位接 RunState
│   ├── tool/                           # 规划：R1a Registry / Executor / local Adapters
│   ├── mcp/                            # 规划：R1b MCP 协议与 transport Adapter
│   ├── runstate/                       # 规划：R2 State / Event / Reduce
│   ├── lifecycle/                      # 规划：R3–R4 Store / HITL / Recovery / claim
│   ├── contextview/                    # 规划：R5a ModelInputView 与输入策略
│   ├── memory/                         # 规划：R5b scoped long-term data
│   ├── scheduler/                      # 规划：R6 bounded queue / workers
│   ├── observe/                        # 规划：R2 投影，R6 trace / metrics
│   └── evaluation/                     # 规划：R7 fixtures / scorers / quality gates
├── integration/                        # 实现：R0 行为、CLI 与架构检查；逐阶段扩展
├── deploy/                             # 规划：R7 制品、配置与升级/回退资产
└── docs/architecture/                  # 实现：ADR、阶段规格与验收证据
~~~

早期不强制 `internal/host`：只有一个 CLI 时由 `cmd/runtime` 完成组装；出现第二个真实入口且组装逻辑开始重复时才提取。Safety 默认就近落在各模块，不预设 `internal/safety` 大杂烩；只有共享策略语义稳定并有多个调用者时才提取。`internal/document` 是 R0 的具体实现而非永久平行 Tool 框架，R1a 应把能力迁入统一 Tool 路径并清理旧调用。

依赖必须保持第 3.2 节方向：runtime 调用下层模块，reducer 无 I/O，lifecycle 不驱动 runtime，memory 不 import contextview，Provider wire DTO 不渗透中立协议；Host 组合依赖，UI/trace 只观察。阶段规格通过测试事实校正，目标不变量的变化须新 ADR。

单一 canonical Runtime 由 main 持续演进；阶段独立可重现指冻结 commit SHA 与不可变 tag，不指维护多个 module/分支实现。个人练习单独分支/fork/worktree，禁止自动化操作。见 ADR-004。

### 8.2 未决技术选型与决策时点

以下事项在本 Issue 中**不选产品、不冻结字段**。对应阶段启动前必须在 ADR/stage spec 中形成决定、替代方案和可验证验收；阻断项未决不得用空 Interface 先行冒充实现。完整决策治理见 [ADR 索引](../architecture/adr/README.md)。

| 阶段 | 未决事项 | 必须回答的阻断问题 |
| --- | --- | --- |
| R1a | Host 可信身份来源、Registry snapshot、schema 校验库、授权/policy 表达、重试与结果分类 | Host 如何建立可信身份；整批非法如何做到零 Tool I/O；可见、授权、审批、执行如何分离 |
| R1b | 真实 Provider、MCP 协议版本、transport、官方 SDK 与依赖版本 | wire/usage/错误如何映射；未知远端结果如何停止；协议版本如何固定 |
| R2 | State/Event 粒度、reducer 契约、CallKey/attempt、partial group 与 Unknown | 如何保持单写者、确定性转换、完整消息组和迟到结果隔离 |
| R3 | Approval binding/expiry/reject、命令幂等、内存 Store/claim | 等待是否释放资源；撤权/过期/stale decision 如何零新增效果 |
| R4a | SQLite 或其他本地事务 Store、ACK、schema/config 迁移 | 真重启和损坏/不兼容数据如何验证；事务与跨平台 CI 是否满足 |
| R4b | operation identity、intent/receipt、后端幂等资格、Unknown 人工处置 | crash window 如何区分未开始/已成功/不可知；谁允许重放 |
| R4c | 单活证据、claim/epoch、stale commit、外部 fencing/hold | CAS 不能停止旧 worker 时如何阻止新派发和旧提交 |
| R5a/b | tokenizer/估算、摘要预算与 cache、Memory Store/scope/TTL/generation | 超限是否零主模型；辅助调用如何计费；污染、ABA、跨租户如何拒绝 |
| R6 | 队列/worker 数量、工具并行上限、lease/renewal、背压、观测 exporter | 如何验证 worker 竞争、取消、工具乱序返回时 Driver 仍按原调用顺序提交，以及资源隔离和敏感数据脱敏 |
| R7 | Evaluation 数据集/评分器/阈值、SLO、威胁模型、部署目标与回退 | 质量门禁是否可复现；升级/回退是否保留状态与外部效果证据 |

### 8.3 目标风险与控制

| 风险 | 失效表现 | 架构控制与验证时点 |
| --- | --- | --- |
| 目标图被误当实施清单 | 空包、无调用者 Interface、R0 提前承担 R2–R7 复杂度 | 目录按阶段创建；stage gate 只验真实主链路；R0 架构测试持续约束唯一 Generate |
| 出现第二 loop 或第二权威状态 | Scheduler/Recovery/Evaluation 各自调度，Store/Observe 覆盖在线事实 | ADR-001；所有入口复用 Driver，R2 单写者 reducer，R6 竞争测试 |
| Provider/MCP 协议泄漏 | 厂商 DTO、RPC ID 或远端 annotations 成为历史/权限 | ADR-002；R1b Adapter 映射与 fail-closed 测试 |
| 外部效果被误判 | timeout/RPC error 被当成未执行，恢复盲重发造成重复写 | R1 分类停止；R4b intent/receipt/crash 注入；R4c ownership/hold |
| Safety 后置或集中旁路 | 早期 Tool 无授权，审批替代认证，统一 Safety 服务绕过 Driver | 每阶段安全门禁；策略注入现有模块；R3 撤权、R5 租户、R7 综合威胁回归 |
| Context/Memory 污染权威历史 | 摘要或检索文本成为指令，pending 半组进入模型 | R5a 完整组/来源/预算；R5b scope/provenance/generation 与污染测试 |
| Observe/Evaluation 反向影响运行 | exporter 故障改变结果，评估读取私有状态或泄漏敏感数据 | 只读投影、低基数/脱敏；R6 故障隔离，R7 公共 Interface 与 fixture 门禁 |
| Deployment 证据超过实际能力 | 把进程重启当恢复，把 git revert 当业务回滚，把 CI 当 SLO | R4 真重启与外部效果证据；R7 版本迁移/回退演练和明确未验证项 |

## 9. 设计与验收治理

- [ADR 索引](../architecture/adr/README.md) 记录当前决定、确认与后续决策点；本设计保持 ADR-001 的单 Driver/单主 Generate/单权威事实与 I/O 接纳分离、ADR-002 的中立协议、ADR-003 的按阶段最小依赖、ADR-004 的单 canonical Runtime 与阶段基线，未作出需要新增 ADR 的技术选型。
- 每个阶段的行为规格、测试矩阵与事实证据独立发布；R0 不能用 R2 的 RunState、R4 的 ledger、R5 的 ContextEngine 等作为验收要求。未确认的成熟阶段 Interface 只用于讨论，详细类型契约由独立设计任务继续收敛。
- 唯一主模型调用路径、消息组完整、权限先于效果、停止不等于撤销、未知不作失败事实等不变量按阶段能力验证。R0 的无写 Tool 不承诺恢复、持久性或 exactly-once。
- 当前实现、详细设计、课程发布和授权状态以根 [STATUS](../../STATUS.md) 为唯一汇总入口；[R0 Gate A](../architecture/stages/R0-Acceptance.md) 是固定历史证据，R1–R7 候选设计不构成实施授权。
- Issue #21 的模块覆盖与 ADR 对照见 [架构设计审查](../architecture/reviews/2026-12-06-issue-21-runtime-architecture.md)；Issue #24 的类型/控制权契约、R0 对照、验证和后续依赖见 [契约蓝图审查](../architecture/reviews/2026-12-06-issue-24-runtime-contracts.md)。阶段门禁、工程/课程并行、回退和发布授权均以 [04 Roadmap](04-Refactoring-Roadmap.md) 为准；本设计不构成独立工程、标签、发布或调度授权。
- 每日工程增量与固定 SHA 证据交接按 [Engineering Pipeline](../architecture/engineering/pipeline.md)；课程对已实现能力的表述以 MAR 验收证据为准，不由共享生产工具判断，见 [Roadmap：MAR 与共享工具链](04-Refactoring-Roadmap.md#mar-与共享工具链)。
