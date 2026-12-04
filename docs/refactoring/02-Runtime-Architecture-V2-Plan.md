# 02 · Runtime Architecture V2 Plan

**Project A｜统一、可恢复、可渐进演进的 Go Agent Runtime**

版本：Greenfield 设计收敛 / 2026-12-04｜Document 01 是历史审计证据，不是新实现依据。main 已清除旧代码与模块配置；所有接口、目录、图、测试均为目标设计，不是实际实现。

## 0. 本文的规范边界

本文描述 **目标架构与跨阶段不变量**，不是一次性交付的 Go 接口规范。第 3–7 章的图、类型和契约均为成熟阶段的候选设计；字段、命名、Phase、Store、ContextEngine 等不得直接作为 R0 实施要求。每个阶段启动前批准独立 stage spec；当前唯一详细规格是 [R0](../architecture/stages/R0.md)。决策状态见 [ADR 索引](../architecture/adr/README.md)，实施顺序与门禁见 [04 Roadmap](04-Refactoring-Roadmap.md)。目标设计与阶段事实冲突时记 Gap，不能宣称未实现能力已存在。

## 1. 设计目标和非目标

从空仓库代码基线独立构建**一个完整 Runtime，多个可复现的阶段性能力基线，少量复用核心的专项实验**。最终在同一运行中完成：接收请求→构建模型输入→模型决策→工具调用预检/授权/审批→执行/记录→结果回填→继续模型→结束；中断、恢复、上下文及记忆均有唯一接入点。

不继承历史接口、目录、Go module 配置、测试夹具或实现，不建设旧 API 的兼容层。历史审计仅提示应避免的架构风险；所有行为约束须从新场景与需求独立推导，并以新设计、新实现和新测试确认。Reference Runtime 不追求全功能平台，不先实现多 Agent DSL、分布式 scheduler、插件市场、通用事件总线、任意图执行、向量库或完整 MCP SDK。

### 1.1 核心不变量

1. 同一个 Run 只有一份权威运行事实；R0/R1 由 Driver 私有局部历史及计数承载，R2 才物化为显式 RunState。任何视图、checkpoint payload、事件、memory 或数据库记录都不是第二个在线状态。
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
| 同步 imperative loop + 钩子 | 入门清晰、低成本、局部 IO 直观 | 暂停/跨进程无法基于调用栈恢复，钩子越来越多，权威状态容易分离 | R0/R1 的实际实现；R2 原位演进到 state-driven |
| 显式状态驱动 Driver | reducer 可测试，阶段可持久化，step/decision/结果可解释，适合单请求串行演进 | 状态事件设计/持久化复杂度；需要区分程序控制与外部事实 | **选定**，纯函数 + 同步 driver，持久化按需 |
| 通用事件驱动图/持久工作流 | 动态拓扑、高并发、异步编排/恢复更自然 | graph/runtime、事件路由、幂等、版本化复杂；过早妨碍教学 | 后续上层/对照，不成为当前必要依赖 |

不把 reducer 当新的第二个 loop：Driver 读取 Phase，执行下一种明确的动作，再 commit event；reducer 从不调度，也不派发 I/O。同步调用可以从 R0 演化为这个 Driver，而不是永久并列。

## 3. 目标系统上下文与模块职责（非 R0 拓扑）

~~~mermaid
flowchart LR
  U["调用者 / CLI / 后续 API"] --> H["Host: trusted principal / config"]
  U --> AH["Approval / Cancel / Resume"]
  AH --> H
  H --> RT["Runtime Driver"]
  RT --> Model["Model Adapter / Provider"]
  Model --> P["LLM endpoint"]
  RT --> TE["Tool Executor"]
  TE --> L["Local application tool"]
  TE --> MC["MCP Adapter → server"]
  RT --> CP["RunStore / durable checkpoint"]
  RT --> C["Context Engine"]
  C --> M["Memory store / summarizer"]
  RT --> O["Events / trace / metrics"]
  H --> Auth["Authentication / authorization"]
~~~

~~~mermaid
flowchart TD
  Host["host / cmd/runtime"] --> R["runtime.Driver: orchestration, control"]
  R --> S["runstate: State + Reduce"]
  R --> V["contextview.Engine: Plan/Build"]
  R --> M["model.Model: Generate"]
  R --> X["tool.Executor: preflight + invoke"]
  R --> L["lifecycle: store / recovery policy"]
  R --> E["observe: event projection"]
  X --> Reg["Registry snapshot / policies / auth"]
  Reg --> A["local tools / mcptool"]
  A --> MCP["mcp protocol/transport"]
  V --> Mem["memory.Reader: background data"]
  V --> Sum["summarizer (tagged auxiliary I/O)"]
  R --> W["post-commit memory maintenance"]
  W --> Mem
~~~

运行时在构造时注入不可变依赖/配置。Driver 为每次 run 创建会话，无全局当前状态，共享资源需声明并发安全。Host 是唯一 composition root（不是 week-specific host）。本阶段无 scheduler 服务，仅同步驱动与 resume 命令；未来 Scheduler 调用相同 Driver，绝不自写执行循环。

### 3.1 模块边界

| 模块 | 写入所有权 | 消费/产出 | 不应承担 |
|---|---|---|---|
| runtime | 单 run 控制权、提交协调 | Start/Resume/Cancel；state event、结果、观察 | wire 编码、业务 IO 实现、存储细节 |
| runstate | reducer 定义合法事实；Driver 唯一调用提交 | State、Event、Revision、invariants | context.Context、锁外 IO、model/工具调用 |
| model | 无 RunState | ModelRequest/Response/Usage/Error；provider adaptation | loop、审批、记忆写入 |
| tool | Registry/config 快照；执行器返回 fact | Tool spec、授权、policy、attempt outcome | 更新 RunState、外部认证 |
| mcp | session/request ID、transport 生命周期 | JSON-RPC、discovery、tool result | 模型 CallID、业务权限/重试决定 |
| lifecycle | 持久记录、CAS/fencing、recovery policy | snapshot、receipt、claim、evidence | 独立执行 loop |
| contextview | 无执行状态写入 | ModelInputView、budget、source handles | 主 Generate、覆盖原历史 |
| memory | 业务长期数据及代际版本 | select/retrieve/summarize/update | 权威 RunState、把摘要当命令 |
| observe | 尽力而为观察事件 | trace、metrics、redacted snapshot | 控制状态、保证业务副作用 |

## 4. 成熟阶段核心契约（候选 Go 草案，不冻结早期实现）

所有类型均为方案。命名可在 ADR 评审校正，不以代码片段替代实现。由新课程工程场景独立定义 model.Message、model.ToolCall 和 tool.Spec 等中立协议；组织共享复制和校验函数，禁止长期并行消息协议。历史模型不构成兼容契约。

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

### 5.1 状态转换图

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
    RecoveryRequired --> ToolsPending: verified safe remaining work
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

### 5.2 正常请求序列与模型预算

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

### 5.3 工具调用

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

工具批前校验完整 ID、名称、注册、schema 的运行时最低限、policy、principal，整批否决时无工具效果。业务参数由工具再验证；结构 JSON 校验不等于完整 schema。授权策略按资源和租户，先实现教学场景中的能力级 ACL，再扩展真实 Host 验证。Visible definitions 是 capability presentation，不是授权。审批等待时授权可能过期；resume 重新校验 principal、资源、schema/config/digest、decision 与 request ID；不得默认复用旧执行权。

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

## 8. 阶段架构与能力依赖

阶段编号稳定，内部里程碑是各自可验证的演进增量，不是固定课程周。每个阶段从上一验收 SHA 演进同一 Runtime，只有实际需要才引入包、字段和依赖；不保留并列实现。

| 基线 | 新的工程约束 / 最小能力 | 验收边界与下一问题 |
|---|---|---|
| R0 Minimal | 一个同步 Driver、中立角色/调用 ID 协议、确定性 Model、一个固定只读本地文档读取 Tool、有限调用预算 | user→model→tool→model→final，可直接回答，非法提案零工具调用；无 Registry/MCP、显式状态或恢复 |
| R1 Tool-capable | R1a 多能力发现、Registry/Executor、全批预检、授权、结果分类；R1b MCP 与真实 Model adapter 按需 | 本地/远端同一入口，完整有序组、拒绝零效果；未知远端结果停止，不伪造回填；尚无可恢复 ledger |
| R2 State-driven | R2a 物化 RunState/纯 reducer/单 writer；R2b per-call attempt、部分结果、不确定性与观察投影 | 同一 Driver，非法转移无变化，已知/未知/未开始分离，无持久化 |
| R3 Interruptible | pause/approval/resume，内存状态存取、决策绑定与权限重新检查 | 等待释放执行资源；重复、撤销、拒绝/取消；进程丢失无法恢复 |
| R4a Durable state | 本地事务存储、schema、revision、ACK，稳定边界真实重启 | 不执行不确定外部写；恢复稳定状态、损坏/不兼容拒绝 |
| R4b Effect recovery | 强制单活的持久 intent/receipt/ledger、核验与 replay plan、partial batch | 确认旧进程退出的 kill/restart 多 crash window、已知结果复用、未知 hold、失败事实不等于未执行 |
| R4c Ownership | 可信单活接管、claim/CAS/epoch 与 stale commit；旧 owner 不确定时阻止新派发 | 新旧执行权/外部 fencing 区别；不假称多 worker 已实现。R4a/b/c 全通过才 R4 完整 |
| R5a Context | owned ModelInputView、完整 turn/组、输入预算、可选摘要 | 与历史分离、超限零主模型、来源标识、辅助 I/O 独立 |
| R5b Memory | 独立长期数据、scope/source/TTL、维护及 generation | 污染/失效/跨租户拒绝，维护失败不反转完成；R5a/b 全通过才 R5 完整 |
| R6 concurrent/observable | bounded queue、worker lease/renewal/fencing、并行工具和稳定归并、trace/metrics | 多 run/背压/失效/隔离，低基数指标；按需求细化里程碑 |
| R7 production-oriented | 评价、可靠性、部署与综合安全验证 | fixture 评估、故障/版本回退演练、SLO/威胁模型；不承诺企业级平台 |

安全不是 R7 才引入：R0 固定 allowlist/严格参数/无凭据，R1 权限与协议不可信，R2 不确定事实与状态隔离，R3 再授权，R4 副作用与执行权，R5 provenance/tenant，R6 资源隔离与敏感观测，R7 综合威胁模型及回归。后阶段基线均要求前阶段回归通过。

### 8.1 包与实现边界

R0 仅按照 [R0 spec](../architecture/stages/R0.md) 建根 module、入口、必要 model/runtime/local tool 与测试；不先建未来目录。目标职责图（第 3 章）不是文件树。演进时 runtime 调用下层组件，reducer 无 IO，lifecycle 不驱动 runtime，memory 不 import contextview，provider wire DTO 不渗透中立协议；Host 组合依赖，UI/trace 只观察。早期调用链不需要独立 host 包、通用 tool 接口或 adapter 工厂。

单一 canonical Runtime 由 main 持续演进；阶段独立可重现指冻结 commit SHA 与不可变 tag，不指维护多个 module/分支实现。个人练习单独分支/fork/worktree，禁止自动化操作。见 ADR-004。阶段规格通过测试事实校正，目标不变量的变化须新 ADR。

## 9. 设计与验收治理

- [ADR 索引](../architecture/adr/README.md) 记录当前提案、确认与后续决策点；未确认的成熟阶段接口只用于讨论。
- 每个阶段的行为规格、测试矩阵与事实证据独立发布；R0 不能用 R2 的 RunState、R4 的 ledger、R5 的 ContextEngine 等作为验收要求。
- 唯一主模型调用路径、消息组完整、权限先于效果、停止不等于撤销、未知不作失败事实等不变量按阶段能力验证。R0 的无写 tool 不承诺恢复、持久性或 exactly-once。
- 阶段门禁、工程/课程并行、回退和发布授权均以 [04 Roadmap](04-Refactoring-Roadmap.md) 为准。所有阶段现为 planned，未实现、未测试。
