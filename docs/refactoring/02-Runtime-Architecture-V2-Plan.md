# 02 · Runtime Architecture V2 Plan

**Project A｜统一、可恢复、可渐进演进的 Go Agent Runtime**

版本：Greenfield 设计基线 / 2026-12-04｜Document 01 是历史审计证据，不是新实现依据。main 已清除旧代码与模块配置；所有接口、目录、图、测试均为目标设计，不是实际实现。

## 1. 设计目标和非目标

从空仓库代码基线独立构建**一个完整 Runtime，多个可复现的阶段性能力基线，少量复用核心的专项实验**。最终在同一运行中完成：接收请求→构建模型输入→模型决策→工具调用预检/授权/审批→执行/记录→结果回填→继续模型→结束；中断、恢复、上下文及记忆均有唯一接入点。

不继承历史接口、目录、Go module 配置、测试夹具或实现，不建设旧 API 的兼容层。历史审计仅提示应避免的架构风险；所有行为约束须从新场景与需求独立推导，并以新设计、新实现和新测试确认。Reference Runtime 不追求全功能平台，不先实现多 Agent DSL、分布式 scheduler、插件市场、通用事件总线、任意图执行、向量库或完整 MCP SDK。

### 1.1 核心不变量

1. 同一个 Run 只有一个权威 RunState；任何视图、checkpoint payload、事件、memory 或数据库记录都不是第二个在线状态。
2. 只有 Driver 能提交控制状态。模型、工具、scheduler、用户审批返回结果/命令；不能直接改 RunState。
3. 业务副作用在 state transition 之外发生；外部 I/O 不持有状态锁，提交时验证 revision/owner/attempt。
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
| MCP Go SDK | [protocol.go#L291-L377](https://github.com/modelcontextprotocol/go-sdk/blob/723d70e80d811b5fc528ab7f9b2cf125f5bf62f9/mcp/protocol.go#L291-L377) 区分 CallToolParams 和 CallToolResult、IsError 字段；[2025-06-18 tools 规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) 为现 examples 固定协议版本；[SDK 错误文档](https://ts.sdk.modelcontextprotocol.io/v2/servers/errors) 区分 tool/protocol error | MCP 属 Adapter，不承担 Runtime 调度、授权或审批。保留教学协议子集，真实 transport 后续通过官方 SDK 接入；协议版本不同不自动兼容 |

决策：同一框架可能载有多种架构模式，不从外部项目推断其作者动机。源码核对的只是上述机制；本项目选择下述最小可行形态。

### 2.1 三种候选

| 方案 | 优点 | 局限 | 选择 |
|---|---|---|---|
| 同步 imperative loop + 钩子 | 入门清晰、低成本、局部 IO 直观 | 暂停/跨进程无法基于调用栈恢复，钩子越来越多，权威状态容易分离 | R0/R1 的教学阶段保留；主线过渡到 state-driven |
| 显式状态驱动 Driver | reducer 可测试，阶段可持久化，step/decision/结果可解释，适合单请求串行演进 | 状态事件设计/持久化复杂度；需要区分程序控制与外部事实 | **选定**，纯函数 + 同步 driver，持久化按需 |
| 通用事件驱动图/持久工作流 | 动态拓扑、高并发、异步编排/恢复更自然 | graph/runtime、事件路由、幂等、版本化复杂；过早妨碍教学 | 后续上层/对照，不成为当前必要依赖 |

不把 reducer 当新的第二个 loop：Driver 读取 Phase，执行下一种明确的动作，再 commit event；reducer 从不调度，也不派发 I/O。同步调用可以从 R0 演化为这个 Driver，而不是永久并列。

## 3. 系统上下文与模块职责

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

## 4. 核心契约（Go 草案）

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

Interrupt 内保存 runID、requestID、revision、proposal digest、tool scope、policy/config version、expected action、可选 expiry。Decision 是来自已验证 actor 的命令，首次合法 decision CAS 持久保存；重复同 ID 可幂等读取，冲突拒绝。审批默认按整批，R4 后才考虑 per-call。当前决策采用拒绝则终态失败（当前设计候选）；未来可 ADR 选择可继续的拒绝结果，但不能悄悄更改行为。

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

恢复必须区分四种事：快照（序列化）、可靠保存（durability ACK）、获得执行权（claim+fencing）、业务执行事实（外部 receipt 或去重）。CAS 版本只能阻止同一记录被旧写更新，不阻止旧 worker 已经打出的外部请求。claim 过期后旧 owner 可能仍运行；提交按 epoch 拒绝旧 worker；外部系统若不支持 fencing/idempotency，启动新 worker 先 hold/核验未知事实，不自动 invoke。先单进程本地持久化 + 重启验收；多 worker lease/renewal/失效的跨进程竞争作为 R6 阶段。不能以进程内 mutex 或 gob roundtrip 宣称 durable recovery。

持久化策略：R4 引入事务性的快照 + per-call attempt ledger（不是完整 event sourcing）。稳定边界保存+执行前意图；状态/ledger 合同 atomically committed；对两个提交之间的 crash 做 fault injection。Checkpoint 可定义 Ready/WaitingApproval/Terminal 与 active intent；active state 只能用于恢复核验，非自由恢复入口。schema version 与 config revision 在 migration ADR 中处理，未知版本不反序列化执行。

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

策略组合固定顺序（不搞通用插件链）：读取可信 system / policy → validate source → select full turns → 必要时 summarize 被移除旧前缀 → select memory（去重、绑定 scope/来源/有效期，按余量裁剪可选 memory）→ 校验/计量最终 view → 主 Generate。Memory miss 是无记录；错误不能等同 miss，可按 ADR 选择可选 memory fail-open 但必须显式标记，默认失败不调用模型。重复构建可能重复摘要调用，R5 cache keyed by transcript revision+policy+model 可选；不将缓存当权威。

Memory store 以租户/会话 scope + entry identity 管理，来源使用 transcript revision/range/digest、可信宿主 ACL、版本/TTL。简单存储在 R5 迁入，更新触发：只从 committed history 生成候选，保存/替换/失效用 store generation CAS，来源 revision 不充当存储 CAS token，普通 Put 需要策略约束。摘要内容不可自动成为永久用户事实；模型不能自行授予 scope，敏感字段需过滤。Memory 更新失败通过维护报告/metric，不篡改 Run 完成结果，重做按维护 operation ID 去重。

## 8. 建议目录与依赖规则

以下是未来的**单一标准 Runtime 仓库结构**，不是现在的文件树；待 R0 实施时才新建根 go.mod 和必要包。目录随能力演进，不为未来能力预建空包。

~~~text
mini-agent-runtime/
  cmd/
    runtime/main.go         # canonical offline runtime entry (R0 onward)
    protocol/main.go        # optional thin MCP experiment (R1+)
  internal/
    runtime/                # one Driver, configuration, orchestration
    runstate/               # State, event, reducer, invariants (R2+)
    model/                  # neutral message protocol, model request/response
      openai/               # provider adapter (R1 as needed)
    tool/                   # registry, executor, authorization, typed outcome
      calculator/
      knowledge/
      mcptool/              # protocol translation
    mcp/                    # protocol, session and transport
    lifecycle/              # storage, recovery, checkpoint (R3/R4)
      memory/               # process-local RunStore (NOT long-term memory)
      durable/              # R4, after ADR and actual restart gate
    contextview/            # input pipeline (R5)
    memory/                 # long-term data / source / generation (R5)
    observe/                # events, tracing and metrics as stages require
    host/                   # one composition root
    testkit/                # newly authored scripted model, fake peer, faults
  integration/              # newly authored end-to-end/fault/restart tests
  docs/
    architecture/           # future actual architecture, contracts, evolution, ADR
    course-v2/              # future independent lessons and experiments
    refactoring/            # design proposals and historical audit
  go.mod                    # only at R0; fresh module/dependency decisions
~~~

~~~mermaid
flowchart TD
  CMD["cmd / integration"] --> Host
  Host["host"] --> R["runtime"]
  Host --> Adapters["provider & business adapters"]
  R --> State["runstate"]
  R --> Tool["tool"]
  R --> Context["contextview"]
  R --> Life["lifecycle"]
  R --> Obs["observe"]
  R --> Model["model"]
  State --> Model
  Tool --> Model
  Context --> Model
  Context --> Mem["memory"]
  Life --> State
  Obs --> State
  Adapters --> Tool
  Adapters --> Model
  Adapters --> MCP["mcp"]
  Store["lifecycle/memory or durable"] --> Life
~~~

只允许 runtime 依赖下层组件，反向不允许；lifecycle 依赖 state, state 不依赖 lifecycle；memory 不反向 import contextview；来源与 summary 通过明确数据契约传递。MCP 测试对端从零编写在 testkit（允许依赖 tool），协议 mcp 不 import tool。Tool Executor 依赖 ToolCall/Spec 中立协议，不 import runtime。UI/trace 只投影信息。Provider wire DTO 收敛；共享 model clone/validate 但不把所有业务逻辑搬入 model。

### 8.1 从零构建原则与分阶段职责

不存在旧实现迁移任务，也不将历史 Package 与函数名映射为必须复用的目标。每个新模块由能力阶段中的真实问题驱动。

| 新职责 | 首次出现 | 独立设计与验证 |
|---|---|---|
| Model 与消息协议、Driver | R0 | 新定义 Request/Response、脚本模型、结束条件及预算；无 ToolBinder 或旧 Agent facade |
| Registry、Executor、授权、MCP | R1 | 批预检零效果、typed outcome、模型 CallID 与协议 ID 分离；新 fixtures |
| Canonical State / reducer / attempt ledger | R2 | 由最小 Driver 自然演进；一个 writer、可验证的 transition、部分结果 |
| Interrupt / Approval | R3 | 将等待和决策纳入同一 State，resume 重新核权；无独立 Gate 宿主 |
| Durable RunStore / Recovery | R4 | 事务状态、intent、receipt、claim、真实重启与 unknown hold；独立设计，不迁移旧 snapshot |
| Context engine / Memory | R5 | 一处 Build、独立主模型调用、预算与来源/租户边界；不复用旧 Generate wrappers |
| 观察、并发、部署与评估 | R6/R7 | 有具体工程需求、已验收前置能力时才增加 |

**标准实现与个人实践分离：** main 只承载一套 canonical Go Runtime；学习者可从固定阶段 tag 创建自己的分支、fork 或独立 worktree 进行实现。新课程提供独立隔离练习包，不把 learner 私有代码、多个完整 Runtime 或每日模块放回 main。AI 日更和工程自动化不得操作个人实践分支；确需共享练习模板时使用带来源的 fixture、测试与约束，而不是提交第二套 Runtime。

归档中的旧代码仅供历史回顾，禁止直接拷贝、恢复兼容层、Cherry-pick 原实现或从旧课件生成新 API。新测试由需求和失败场景推导，不照搬旧测试断言以锁定历史行为。确有必要借鉴旧机制，先以独立 ADR 说明通用问题与新选择，不能把旧代码作为实现起点。

## 9. 渐进式架构演进（课程共用标识）

以下 R0–R7 是**能力基线而非同时存在的目录/运行实例**；R0/R1 由同一新核心逐步实现/复现，不要求主分支长期保存早期版本。

| 基线 | 工程问题、新模块/变化 | 阶段末运行与验证 | 尚未解决/下一阶段原因 |
|---|---|---|---|
| R0 Minimal | stateless API 不是 agent，建立 Message/Mock/单 loop | 单模型两种输出、终止预算、协议错误 | 无工具，无法产生外部动作 |
| R1 Tool-capable | 统一 spec/registry/model adapter、executor、ACL、MCP | 同一入口本地+MCP，拒绝零效果，结果有序 | 内嵌控制栈不能可靠定位恢复 |
| R2 State-driven | 纯 reducer、单 writer、per-call state/attempt | 同一 demo 正常/部分失败/unknown hold，Snapshot 只投影 | 仍进程内，状态不可跨进程 |
| R3 Interruptible | interruption/decision 进入权威 state；可返回/继续，内存 store | auth→pause→approve/reject, stale command, cancel | 进程丢失则无恢复 |
| R4 Recoverable | durable snapshot + intent/receipt/CAS, 单 owner 重启、evidence | 真实重启恢复，未知不重发、已知复用、claim/conflict | 未计上下文与记忆、无多 worker |
| R5 Context-aware | ContextEngine/Memory/预算与 main Model 接入 | 长历史、工具组、摘要、准确来源、读取/维护、更换策略 | 单 worker/串行，无生产扩展 |
| R6 Concurrent/Observable | bounded scheduler、worker ownership/fencing、并发工具策略、trace/metric | 多 run/取消/隔离/限流、稳定排序、trace + queue metrics | 尚缺真实上线评估与部署 |
| R7 Production-oriented | security threat model、evaluation、reliability、deployment | 故障恢复演练、评估集、滚动发布、SLO/资源控制 | 教学缩小版，不承诺企业级平台 |

R0–R5 是本次 Project A 后续正式实施门禁范围；R6–R7 只设计扩展位置，若未来课程涉及实际能力必须先独立实现验收相应基线。项目 A 可以先完成 R0–R5，然后按课程需要继续演进。

可复现实现：历史审计与整理快照由归档分支固定，绝不把旧提交标为新 R0/R1。批准后从空代码基线首次实现 R0；逐阶段验收再建立 runtime-v2-r0…r7 的不可变 tag（实际创建需授权）。每个 tag 记录完整 Git SHA、Go 版本、依赖、测试、demo、fixture 与能力缺口；新课件只引用实际存在且通过验收的阶段 SHA。main 只保留最新一套 Runtime；每个阶段可从 tag 重现，不按日复制整个工程。后续 schema 演进需 ADR。

## 10. 全新构建实施阶段与回退

采用“最小可运行→工具能力→显式状态→中断→持久恢复→上下文与记忆→验收”的顺序。每阶段先明确要解决的问题、设计契约与故障场景，再实现最小可运行代码并独立验收。Document 04 提供任务清单。没有旧 API 迁移、旧依赖兼容或旧测试恢复任务。

| 阶段 | 前置/新增 | 验收/风险 | 回退 |
|---|---|---|---|
| A0 设计冻结 | 空代码基线、目标 ADR、独立 Go 工具链与目录选择 | 所有能力标记 planned；先定义新行为与测试，不运行已删除工程 | 保持纯文档，归档分支不动 |
| A1 R0/R1 | 新 go.mod、最小 Driver、Model、Tool、Registry/Executor、MCP | R0 最小离线闭环与停止/错误；R1 local/MCP、preflight、授权/typed outcomes | 每能力独立小提交；R0/R1 tag 可重现 |
| A2 R2 | 从新 Driver 的实际局限推导 reducer、per-call 状态、唯一 writer | 单模型调用入口、partial/unknown/cancel、transition/clone | 回到已验收 R1；不保留并行 loop |
| A3 R3 | 新 State 中增加 interrupt/decision、内存 store/claim 与 resume | WaitingApproval 释放执行权；重复/撤权/拒绝/取消 | 只关闭新能力；不假称跨进程恢复 |
| A4 R4 | durable store、atomic intent/receipt、ownership、evidence | 真实 kill/restart、stale worker、version/unknown/commit-ACK 丢失 | schema version 和未决效果先核验；不盲重试 |
| A5 R5 | 新建 Context Engine、Memory、预算；唯一模型输出/接受路径 | 完整消息组、budget、来源、维护不改变权威 state | 用已验证的简单输入策略降级，保留 history |
| A6 R0–R5 总验收 | 唯一 host/driver、集成场景、新架构文档和固定 tags | 全 E2E、race、vet、依赖门禁与源码证据一致 | 回到经过验证的阶段；不得移动归档或历史 tag |

Rollback 对新 Runtime 仍须区别代码版本与真实运行状态。存在未决外部效果时停止调度、保留 ledger、先核验，不能盲恢复到不支持其 schema 的版本。禁止 force push，实施使用小提交/PR、审查后合并。

## 11. 验收矩阵与架构回退门禁

| Gate | 可重复验证 | 失败说明 |
|---|---|---|
| G1 单执行路径 | static Go AST/import rule：唯一 Driver 调主 Model.Generate；adapter/tests 允许明确入口；全部 cmd route 同 Driver（MCP 专项例外） | 不允许 week runtime/独立 context Generate 主调用 |
| G2 权威 state | reduce transition table/property test；非法 event 不变；Snapshot deep copy；history append-only；bounded rounds | 不以两个 state 同步“修复” |
| G3 工具安全 | matrix normal, unknown tool/duplicate ID/forbidden later call→0 IO, read retry/no write retry, timeout/malformed/oversize; partial ledger | 返回安全错误与 unknown hold 分开 |
| G4 lifecycle | real process restart fixture, pause/approve/reject, stale/duplicate, state/config mismatches, dropped ACK, claim CAS, known/unknown receipt | 锁/序列化不替代重启；写效果次数断言 |
| G5 context/memory | complete tool group, latest turn, summary once, miss/failure, bytes/token reservation, memory tenant/source mismatch, expiry/ABA generation, post-commit | main history unchanged; 不把来源文本当系统命令 |
| G6 integrated demo | one offline scenario read local & MCP, approval for write, simulated backend receipt, interruption/resume, context/memory and final, failure toggle | 测试明确 fake 范围；no real Provider required |
| G7 correctness | go test -count=1 ./...; go test -race -count=1 ./...; go vet ./...; ADR 选定的 Go 工具链与 C compiler; verified tags/demos | 当前没有 Go 工程；R0 起配置实际测试和 CI |
| G8 docs & scope | source symbol/SHA snapshots match architecture, dependency graph; git diff restricted paths; learner 独立分支与历史归档不动 | 未实现 capability explicitly planned |

需要补充实验/验收：1) 两个工具第一个成功、第二个响应损坏，重启后第一个绝不再次执行；2) 已审批后权限撤销，resume 不产生任何新的 effect；3) 并行版本竞争，仅新 owner 提交，旧 owner 不能派发已知重复 effect；4) Context budget 超限，不调用主模型；5) Memory 版本变更且 scope 错误，不能注入。他们须以同一个 Driver 而非 hand-driven simulation 验证。

## 12. 后续扩展边界（仅规划）

- **Scheduler**：持有 queue/lease，调 Runtime.Start/Resume，不控制 reducer；处理背压、优先级公平与幂等提交。
- **Concurrency**：每 Run single writer，多个 run 并行；工具 workers 产生 tagged result，Driver 按 key 归并，输出按模型 call order。默认串行，仅已证明可并行、无相依冲突的工具批启用并发；限额和取消合作。
- **Isolation**：Host 绑定 tenant/principal、resource budget，工具权限和网络/文件沙箱由实际执行环境 enforce；ctx 不是沙箱。
- **Tracing/Metrics**：runID/step/callKey/attempt 贯穿，span 及 redaction；metrics 无高基数 ID label；日志不承担事实存储。
- **Evaluation**：固定 transcript/fixture、任务级成功、工具正确性/安全违例、成本延迟、policy regression；不以模型输出文本完全相等为唯一指标。
- **Reliability/Deployment**：明确定义 failure domain、SLO、重试/断路、worker draining、snapshot schema 版本、release gates；先单机再多 worker。工作流/多 Agent 仅在真实场景证明需要时建立上层编排。

## 13. 需确认的 ADR 决策

建议用户先确认 ADR-A01 单 Driver + pure reduce；A02 per-call ledger 和 Unknown 默认 hold；A03 durable store 选型（先 SQLite 或同等事务本地）；A04 interrupt/approval 绑定及拒绝策略；A05 Context 构建顺序、预算单位和 Memory 更新边界；A06 新建目录、工具链与阶段 tag。确认前本提案不执行任何代码变更。
