# 累计示例契约与自动化约定

## 目录和稳定接口

Module：`github.com/linko-zhao/mini-agent-runtime`，示例包前缀：`github.com/linko-zhao/mini-agent-runtime/examples/internal/`。沿用 Day 01 的职责划分，只增加 examples 前缀以存放参考代码。没有每日独立 Module，不用类型别名连接学习者实现。

- `model.Model.Generate(context.Context, []Message) (*Response, error)`。
- `Message{Role, Content, ToolCalls, ToolCallID}`；`ToolCall{ID, Name, Arguments json.RawMessage}`。
- `Response{Message, FinishReason, Usage}`；保留未知 FinishReason，Usage 缺失为零。
- `model.ToolBinder.WithTools([]ToolDefinition) (Model, error)` 是可选能力，返回新模型，不修改共享适配器。
- `tool.Tool{Name() string; Execute(context.Context, json.RawMessage) (string, error)}`；`DescribedTool` 嵌入 Tool 并提供 `Definition() model.ToolDefinition`。
- `agent.New(model.Model, map[string]tool.Tool, maxSteps int, ...Option) (*Agent, error)`；`Run(context.Context, string) (string, error)`。
- `WithEventSink(EventSink)`、`WithToolTimeout(time.Duration)`；`EventSink.Emit(context.Context, Event)` 同步发布，不包含 Prompt、参数或工具原始输出。

接口形状以 Day 01 建立、Day 02/03 扩展的定义为依据。Day 01 的示例 module `github.com/linko/...` 按该页允许自定义仓库地址的说明归一为当前仓库地址。

## 数据流与错误边界

1. New 复制注册表，验证 map key、Name、Definition 名称一致；排序描述后绑定一次。旧 map 入口无法检测组装之前已覆盖的重复 key；Day 08 的 Registry.Register 在入口拒绝重名，Registry.Tools 提供旧 API 的适配快照。
2. Run 的消息历史、步数均为局部变量。模型调用前检查取消；返回 nil 响应或非 assistant 消息是协议错误。
3. Assistant 消息先入历史；整批预校验非空且批内唯一的 ToolCall ID 和已注册名称，再按顺序调用工具；结果 Role=tool，ToolCallID 引用原始 ID。
4. 未知工具、协议错误、模型失败、超出步数（`errors.Is(err, agent.ErrMaxSteps)`）、取消与超时终止 Run。默认没有自动重试或恢复；Day10 显式只读策略可启用有限重试，不能据此保证跨 Run 的 exactly-once。
5. 工具参数/业务错误以受控 `tool.Error` 回填，未知内部错误统一回填 `execution_failed: tool execution failed`，不泄漏原始错误文本。`tool.Error.Cause` 与 `model.ModelError.Err` 支持 Unwrap。
6. 超时是合作式取消，不启动隔离 goroutine，不强杀工具。零超时表示禁用，负值构造失败；父 Context 仍生效。
7. 每次 Run 发布一个 started 和一个 finished/failed；每次已开始的模型/工具调用发布 completed。Event 使用 Day 06 的 `EventRunStarted` 等常量与 Day 05 的 `Status string`，Step 从 1 开始。共享 Sink 用同一个 `NewSynchronizedSink` 包装器；下游不能重入包装器。
8. Agent 构造后不改注册与模型绑定；并发安全仍要求注入的 Model、Tool、Sink 支持并发。脚本 Mock 有游标，应每个 Run 创建一个，不支持共享并发。

## 与历史片段的对应和迁移

- 旧页面 `internal/...` → 可运行参考 `examples/internal/...`；旧 `cmd/demo` → `examples/cmd/demo`；调用方仅修改 import 前缀，不能混用两套 Message 类型。
- Day 08 中 `internal/tool/calculator.go` 的旧路径 → `examples/internal/tool/calculator/calculator.go`，Tool.Name 仍为 calculator。
- 早期页面对工具错误允许 fail-fast 或回填。本基线统一采用上面的终止/回填策略，调用方用 errors.Is/As 判断，不匹配原始字符串。取消绝不当普通工具结果回填。
- 早期文档中没有完整构造函数及注册算法；本基线补齐 New、可选配置、注册表复制与批次预校验。Day 08 新增 Registry，通过 Tools() 适配当前 New 调用；未来新增 Executor 若必须改签名，列明旧→新接口和所有调用方修改。

## 后续自动化的执行规则

生成前读取 README、本契约、前一天 HTML、相关基础章节，以及当天涉及的 examples 文件。根据固定 56 天路线推进，不能以根 internal 的实现状态选题或补课。

每页遵守适用版本的教学标准（V2 预览见 `docs/learning/teaching-guide.md`，启用门禁见根 AGENTS.md）：先说明具体问题、完整 Agent 数据流与设计取舍，每项练习写明“为什么做 → 操作与观察 → 完成证据”，分别验收搭建思路和实作结果。

每页必须给出“承接前序设计”“本日增量”，明确新增/修改/复用的 examples 文件、接口、数据流、错误策略、验收与次日衔接。新增功能复用现有类型，不能每天重建工程、无说明更名或只留下无法组合的伪代码。确需破坏性调整时先提供完整迁移步骤并同步本文件。

当天新增可运行示例应同步更新 examples、相关测试和本契约，连同当天 HTML 和根 index.html 一起提交；根 internal/cmd 是学习者练习，自动化不修改。测试命令从仓库根执行 `go test ./examples/...`、`go test -race ./examples/...`，只记录真实运行结果。伪代码必须标明，缺少运行环境时注明未验证。GitHub 写入前检查最新 main 和涉及路径，基于最新父提交更新，冲突先回读，禁止覆盖无关文件。

## Day 08 修订版工具契约（后续以此增量扩展）

- `Spec{Name, Description, InputSchema}` 与 `Described.Meta(context.Context) (Spec, error)` 分离元信息和执行；`Invokable` 嵌入 Described 并提供 `Invoke(context.Context, json.RawMessage) (string, error)`。描述不访问业务 Store，也不含凭据。
- `Call` 是既有 `model.ToolCall` 的别名，沿用 ID/Name/Arguments，复用消息协议。
- `NewRegistry()`、`Register(ctx, Invokable)`、`Lookup(name)`、`Specs(visible []string)`。nil 枚举全部，非 nil 空集合枚举零个；注册拒绝空名/重复名/非法 schema，Specs 稳定排序并深拷贝元信息，不执行工具。
- `Registry.Tools()` 将完整注册集合适配为旧 `map[string]Tool`，`Adapt(ctx, Invokable)` 可单独适配。旧 Tool/DescribedTool 保持不变；无需批量改动已有 Calculator 调用方。
- `agent.WithVisibleTools(names...)` 控制此 Agent 绑定给模型的描述集合，不删执行注册。不同 Run 若需不同可见集合，创建各自 Agent 并绑定共享的不可变适配器；不在共享 Agent 上修改可见状态。执行授权由 Day11 的 WithAuthorizer 单独配置。
- `knowledge.SearchKnowledge/GetDocument` 通过注入的 Store.Search/Get 执行；FakeStore 为离线只读数据。运行时传取消/超时，真实 Store 负责后端鉴权；Runtime 的结果预算和执行授权留待后续章节。

此前示例仅覆盖本地旧版 Day 08 的参数校验内容，缺少线上修订版的能力契约。本次补齐上述契约，保留旧接口适配，完整映射见 `examples/internal/tool/design.md`。后续自动化应先核对 main 上的当前页面，不能以落后的本地副本认定已覆盖章节。

## Day 10 增量：兼容执行策略包装

- 新增 WithPolicy(DescribedTool, Policy) (DescribedTool,error)，包装后 Name/Definition 不变，Execute 仍复用 json.RawMessage 与 context；Registry.Tools() 结果可逐项包装后传给 Agent.New。没有公开接口迁移、没有新的 Module。
- Policy.Timeout 限制整个逻辑调用，覆盖所有尝试和等待；父 context/Agent.WithToolTimeout 若更早到期则优先生效。仍要求工具合作取消，不用后台 goroutine 强杀。
- MaxAttempts=0 默认1；大于1必须 ReadOnly=true 且给出 Retryable。只对非受控且分类为暂时性的问题重试；tool.Error、context.Canceled、DeadlineExceeded 不重试。RetryDelay 等待响应取消；每次尝试收到独立参数副本。
- MaxResultBytes=0 不限；正值按 UTF-8 字节数限制成功结果。超出时返回受控 ExecutionError，模型收不到超限原文；不直接截断可能包含结构化 JSON 的结果。
- 同一逻辑调用的 ID/历史消息与工具事件仍由 Agent 管理；内部重试不会额外追加 tool messages，事件耗时覆盖整个逻辑调用。模型下一轮重新请求不是本次重试。
- ReadOnly 是应用装配时的可信断言，不信任模型自报；未来 Day11 授权与能力分类不能被此开关替代。没有跨 Run 去重、持久化幂等或 exactly-once 保证。写入如需重试，须另行设计服务端幂等键与确认协议。
- 新增 policy_test.go 验证默认不重试、资格拒绝、受控错误不重试、显式读取暂时失败恢复、取消/超时、取消等待和结果预算。当前环境缺 Go 工具链，验收命令已尝试但未能执行；尚未验证编译/运行。

## Day 11 增量：执行授权与决策审计

### 稳定接口与装配

- 新增 tool.Principal{ID string}、WithPrincipal(ctx,Principal)、PrincipalFromContext(ctx)。仅承载已认证宿主提供的请求主体，不能信任模型的参数/文本自报身份；不存令牌、密码或 Prompt。
- tool.Authorizer.Authorize(context.Context, Call) error 复用现有 Call（model.ToolCall 别名）。Agent 传入独立 Arguments 副本，授权器不能修改即将执行的参数缓冲区。
- NewCapabilityAuthorizer(map[string]Capability,map[string][]Capability) 复制规则与授权配置；ReadCapability/WriteCapability 是独立能力，没有隐式继承。未配置工具或未知/缺失主体返回 ErrForbidden，取消保留 context 错误。该实现构造后只读，可共享；自定义授权器也必须支持预期的并发 Run。
- 新增 agent.WithAuthorizer(tool.Authorizer)；Agent.New/Run 和既有 Tool/Meta/Invoke 形状不变。省略选项保留旧行为，不代表已经启用授权；显式传 nil 在 New 报错。
- 装配路径仍是 Registry.Tools → Day10 WithPolicy → Agent.New。WithVisibleTools 不删注册，Policy.ReadOnly 不授权；权限来自独立且可信的配置。

### 执行顺序与失败

Run 保存 assistant 后先校验整批调用 ID/名称，再做整批授权；任何拒绝/授权服务错误/取消均停止 Run，不调用本批工具，也不再调用模型。ErrForbidden 经包装保留 errors.Is；自定义授权器错误保留原始错误链，仅返回受信宿主，不进入模型历史。已有工具参数/业务错误回填语义不变。

整批授权只是调用开始前的判断，不构成事务、执行承诺或跨系统锁。允许决策后仍可能被取消或被后端资源级 ACL 拒绝；前面的操作不能自动撤销。当前授权是静态工具级能力快照，不解析资源/租户权限，也不在内部每次重试时重新授权。实时撤权须由宿主/后端执行层另外设计与校验。

### 审计信号与兼容迁移

- Event 新增 EventToolAuthorized/EventToolDenied，增加 PrincipalID；其余字段继续使用 Step、ToolName、ToolCallID、At、Status。允许为 ok；明确拒绝为 denied；授权器故障为 error，取消为 cancelled。
- 决策事件在执行前发出；前项允许、后项拒绝时，会有“允许”记录但本批执行次数仍为0。调用开始/完成仍由原事件表示；Run 保持一个终态。
- 事件不含 Arguments、结果正文、令牌或原始错误；主体使用可信不透明标识。Emit 仍同步且无返回值，不保证审计持久化、交付或抗篡改，也没有“落盘成功后才执行”的事务保证。共享 Sink 沿用同一个 SynchronizedSink 包装器。
- 基线采用命名字段 Event 构造，无需修改；历史外部消费者如按位置构造 Event，须改为命名字段。事件 switch 应接受新类型。未开启授权时不增加决策事件，旧测试行为保持。
- 调用方只需从可信会话生成 WithPrincipal，并给 New 增加 WithAuthorizer；不更换模型、消息、工具适配或 module。

### 验证结果

新增 access_test.go 与 authorization_test.go 覆盖配置快照、默认拒绝、并发读取、可见性与授权分离、整批零执行、错误链、参数副本、取消和显式 nil 配置。官方 Go1.22.2 下 go test ./examples/... 与 go test -race ./examples/... 均通过；knowledge 与 access 两个离线入口实际运行成功。此前 Day10 “未验证”条目保留为当时历史状态，本次累计测试已覆盖这些文件。

授权守卫只覆盖启用了 WithAuthorizer 的 Agent.Run 路径；宿主若直接调用 Execute/Invoke，必须自行施加同等授权。审计事件仅在配置 WithEventSink 时交给消费者；示例授权测试使用收集器验证决策，两个演示入口主要验证执行路径，不声称写入审计存储。

## Day 12 增量：MCP 协议层（固定2025-06-18）

### 复用与新增接口

- 新增 examples/internal/mcp：ProtocolVersion、Transport.Send(context.Context,[]byte)([]byte,error)、NewClient、Initialize、ListTools(ctx,cursor)、CallTool(ctx,name,json.RawMessage)。旧 model.Message/ToolCall、Tool.Execute、Meta/Invoke、Agent.New/Run 不变，无新 module 或依赖。
- Descriptor、ToolsPage、ToolResult 是带 JSON 标签的线协议数据，并非第二套 Runtime Tool/Call/Message。Day13 将 Descriptor 映射到已有 tool.Spec、将客户端调用适配到 Invoke；今天尚未注册远端工具到 Agent。
- DemoServer 仅作单会话内存夹具，读取既有 Invokable.Meta 并调用 Invoke；cmd/mcp 复用 knowledge.GetDocument/FakeStore。它没有生产服务器认证，也不假定客户端身份自动成为服务器权限。

### 生命周期、能力和错误

- Client 串行化单会话请求并支持排队取消；初始化前不能发工具请求。Initialize 校验版本、ServerInfo 和 Capabilities，发无ID的 initialized 通知且不得收到响应，完成后才 ready。
- 只支持固定协议版本；协商结果不同则拒绝，不声称自动兼容最新版本。tools 能力缺失时阻止 list/call；不是工具不存在或用户无权执行的同义词。
- JSON-RPC整型请求ID由Client独立分配，不复用模型ToolCallID；响应检查jsonrpc=2.0、ID匹配及result/error互斥。该子集的方法result必须为object，列表tools与调用content必须为array；不做完整JSON Schema、多模态或所有MCP扩展校验。
- ListTools 返回一页和不透明 nextCursor，不自动翻页；后续调用方需限制分页次数和检查跨页名称冲突。保留InputSchema、Annotations，不能把远端readOnlyHint当作授权/安全重试证明。
- ToolResult 保留所有原始内容块和structuredContent；isError=true是一次有效工具执行结果，Go error为nil。JSON-RPC错误返回可errors.As识别的RPCError，Error()只给代码，原始Message/Data仅供受控诊断；传输/取消错误支持errors.Is。Day13再定义面向模型的安全映射，不能直接泄露内部错误。
- 有效RPC错误不自动失效会话。传输或协议不确定后标记failed，禁止自动重放initialize或tools/call；排队尚未发送时取消不改变其他调用状态。恢复应创建新的连接/会话；不能仅对已经初始化的同一传输重发initialize。
- 固定响应预算1MiB在Transport返回之后检查，仅限制本客户端后续解析，不保证实际网络传输层的内存预算。真实传输仍需自己的帧大小、流处理和资源清理策略。

### 明确不在本日实现的内容

没有生产stdio/Streamable HTTP、服务端主动请求/通知、OAuth/会话头、完整并发多路复用或持久会话恢复。Transport是单请求JSON教学端口；真实工程应使用成熟SDK。MCP结束连接通过传输资源关闭，不存在本课自造的shutdown RPC。Day11本地授权与后端资源权限继续成立，但今天的直接协议演示不声称已走Agent授权链。

### 实际验证

新增client_test覆盖初始化与notification顺序、缺失能力、版本拒绝、消息ID、畸形响应、大小限制、错误层次、分页、原始内容保留、取消与禁止重放。官方Go1.22.2下累计 go test ./examples/...、go test -race ./examples/... 均通过；cmd/mcp演示实际运行成功。旧Day10未验证说明保留为历史记录，本日累计验收继续覆盖其策略代码。

## Day 13 增量：MCP到既有工具契约的适配

### 新增与复用

- 新增 examples/internal/tool/mcptool；Caller仅声明Day12的ListTools/CallTool方法，由已初始化的*mcp.Client实现。宿主负责会话初始化、连接清理与恢复；外部SDK客户端需实现此协议端口，不是直接假定类型兼容。
- New(Caller,prefix,mcp.Descriptor)(tool.Invokable,error)、Discover(ctx,Caller,prefix,maxPages)([]tool.Invokable,error)。返回对象实现原Meta/Invoke；Registry.Tools沿原路径适配旧Execute。没有第二套Runtime Message/ToolCall，也不改Agent.New/Run。
- 元信息在构造时复制InputSchema，Meta每次返回副本，不执行远端调用。原本地knowledge工具及其输出语义不变。

### 名称与发现

本地名为 prefix + "__" + 原远端名。前缀仅接受^[A-Za-z][A-Za-z0-9-]*$，不含下划线，以保持分隔边界唯一；远端名限定^[A-Za-z0-9_-]+$；组合最长64字节。这是面向当前模型工具名称的适配约束，不代表全部MCP名称都限于此；不兼容时明确报ErrDiscovery，不静默清洗名称。宿主可在未来以显式映射扩展，并更新契约。

发现分页必须maxPages>0，原样往返不透明游标；检测重复游标、跨页工具重名、基本Schema与名称错误。任何失败返回nil。Discover不修改Registry，宿主应先收集完整候选，再新建Registry装配；Registry.Register继续拒绝重名，不覆盖原工具。不同服务器使用宿主分配的不同前缀，前缀隔离不能代替服务器认证或目录信任。

### 结果与错误映射

- 成功返回ResultEnvelope的JSON字符串：text为所有文本块的字符串数组（可为空），structuredContent如存在须为对象并保留。不是原Document JSON的直接副本，调用方应按新远端工具的Envelope解析；不改变旧工具输出。
- 非文本块返回受控ExecutionError，Cause为ErrUnsupportedContent；不返回前面部分文本。畸形结果使用ErrInvalidResult。当前Model.Message.Content仍为字符串，真正多模态支持需要后续明确扩展，不能把base64图片当作已理解。
- MCP IsError使用受控摘要和ErrRemoteExecution；RPC/传输错误使用固定remote tool request failed摘要，Cause保留可信诊断。取消/DeadlineExceeded保持errors.Is并终止Run。原始RPC Message/Data、错误结果内容不进入模型错误文本。
- Day10 Policy位于适配Invoke外侧，应用结果预算覆盖最终投影JSON。受控tool.Error不自动重试，远端annotations即使声明readOnlyHint也不会改变此行为；会话failed时不自动重连。模型仍可收到受控失败并结束，或按既有有限步数继续；失败会话继续拒绝网络发送。
- 原模型ToolCallID仍由Agent组装tool消息保留；JSON-RPC整数ID独立分配。适配器不把模型ID或Principal加进工具arguments。

### 授权和演示边界

装配路径为 Initialize → Discover → 新Registry → Registry.Tools → WithPolicy → Agent.New(WithVisibleTools,WithAuthorizer)。本地描述和授权表使用别名，执行时才路由原远端名。发现目录可能已发送initialize/list请求；授权拒绝的零执行专指后续tools/call不发出，不能说整个流程没有协议流量。权限与只读分类由可信宿主配置，不从远端annotations自动生成；真实后端仍检查资源/租户权限。

内存Server在同进程接收context，不能据此推断真实网络会自动传递Principal。主机身份、网络认证和服务器资源授权是不同边界。本日不实现生产HTTP/stdio、OAuth或动态目录刷新。

### 实际验证

新增测试覆盖元信息快照、名称边界、分页预算/循环/重名、原子发现失败、结果投影与拒绝非文本、受控错误及不重试、取消、Registry不覆盖冲突。真实内存JSON-RPC端到端测试验证：描述绑定本地别名、远端请求原名、模型ID与RPC ID分离、结果回到模型历史、拒绝后tools/call计数为0。官方Go1.22.2下累计examples普通/race测试通过，mcpagent演示实际成功。Mock验证协议和搭建路径，不证明真实模型会正确选择工具或生产认证已验证。

## Day14 增量：跨组件集成基线

新增 examples/integration/week02_test.go 和 integration/README.md，只增加测试夹具、断言和设计记录；不新增Runtime公共接口，不更换任何消息、工具、Policy、Authorizer或MCP类型。共享根go.mod，根internal/cmd保持不动。

集成场景使用同批两个已知ID的独立读取：本地get_document与远端knowledge__get_document。保留本地Document JSON、远端ResultEnvelope两种既有输出，通过各自契约验收，不为测试统一格式而静默改旧工具。脚本模型只验证流程和历史，不保证真实回答质量。

7个矩阵场景覆盖正常、未批准远端能力、重复模型CallID、远端结果预算、远端业务失败、远端已执行后协议响应损坏、传输等待超时。计数分别为本地Invoke、tools/call传输尝试、远端Invoke、模型轮次；事件和下一轮消息另行断言，不能只看最终字符串。

失败层次保持原约定：模型调用ID协议错误/授权拒绝/取消超时终止Run；MCP响应损坏会令Client.failed，适配器仍可回填受控ExecutionError，因此Run可能以脚本文本结束。两种协议错误属于不同边界，不用一个“失败”标志抹平。failed客户端的后续探针不得发送请求，现有有限步数与禁止自动重放保持。

授权拒绝矩阵缺少远端能力的宿主规则，而两个描述仍对模型可见，验证默认拒绝。初始化/list属于装配流量，零执行断言只针对业务tools/call。审计允许决策不代表执行承诺。超时夹具在转发前等待，远端Invoke=0仅是该注入点的观测；损坏响应夹具先调用Server，表明协议失败无法回滚调用。本课没有外部写入事务。

官方Go1.22.2下目标矩阵7个子场景与累计 go test ./examples/...、go test -race ./examples/... 均通过。后续Day15起按既定状态机/Checkpoint路线增量设计，复用此矩阵；当前Run局部消息不能提供跨进程恢复，保存状态也不自动解决不确定外部调用或exactly-once。

## Day15 增量：Run状态机与最终内存快照

### 兼容接口与状态所有权

- 新增agent.RunStatus、CallStatus、CallRecord、RunSnapshot、RunResult、CanTransition以及Agent.RunWithState(ctx,input)(RunResult,error)。
- 原Run(ctx,input)(string,error)委托同一执行路径；New、Model、Message、ToolCall、Tool/Meta/Invoke和Event保持不变。只需状态的调用方选择新API，不要替换旧消息类型。
- agent.go中的Step/Messages移入每次调用私有runRecord；executor.go保留executeBatch旧私有签名，委托executeBatchWithState。记录不放进共享Agent字段，不增加另一套执行逻辑。
- 新Run由crypto/rand生成不透明RunID。构造失败时尚未发出RunStarted，返回零值Result和错误；成功启动后正常/错误返回均提供终态快照。ID不代表跨系统幂等承诺，事件接口本日未增加RunID关联。

### 迁移与状态不变量

- created只允许到running；running允许到completed/failed/cancelled；终态不可自循环或重启。unfinished调用不能被当作成功完成，内部非法迁移产生ErrInvalidTransition。
- completed表示Run以文本正常返回，不表示业务目标已达成；工具受控错误可与RunCompleted并存。context取消/超时归为Cancelled，FailureClass分别为cancelled/deadline_exceeded；步数耗尽保持errors.Is(ErrMaxSteps)，FailureClass=max_steps；其他Run错误只存受控run_error类别。
- Snapshot.Step为当前进入的Loop轮次，不是成功模型调用计数；例如预取消可能进入第1轮后停止。实际调用次数仍通过事件/测试探针验证。
- CallRecord用Step+Index定位，Index在同批从0开始，保留原CallID/ToolName；不能用CallID作唯一map键，否则会丢失非法重复ID的诊断记录。
- planned可到running，之后为returned/errored/unconfirmed；批次检查失败或终止后的未开始项为blocked。returned/errored只描述接口返回，均不证明外部事务状态；unconfirmed突出已开始调用在取消后无已接受结果，不授权自动重试。
- Calls.Result是已接受的tool消息（含受控错误摘要）；Context取消后不保存迟到结果。批次中前项已返回、后项取消时，原executeBatch仍不回填部分历史，Snapshot.Messages只保留已接纳的历史，而Calls.Result保留前项已知结果。不能把“未进入下一轮模型”当“没执行”。
- Go错误仍从第二返回值保留原errors.Is/As契约，不把原始错误文本塞入FailureClass。快照包含Prompt/参数/工具正文，不同于脱敏事件，消费/持久化需由宿主自行施加访问和数据策略。

### 副本与范围

Snapshot.Clone复制Messages、嵌套ToolCalls参数与Calls.Result指针；调用方可修改自己的副本，不影响另一个Run或模型原响应。字符串沿Go不可变值语义。旧Run共用状态记录路径，有记录/复制分配开销，不宣称零成本。

新API只返回最终内存副本，无运行中读接口、写盘、版本化存储、恢复或重放入口。不能通过修改Snapshot.Status重新启动Run，也不能把Go对象可序列化理解成可安全恢复。MCP会话/连接状态不包含在快照中，权限和后端副作用仍是独立边界。

### 真实验收

state_test.go覆盖迁移守卫、受控工具错误与Run完成并存、协议/授权/模型/取消/步数终止、部分批次结果保留、快照深拷贝和同一Agent的8个并发Run隔离。官方Go1.22.2下目标测试与累计普通/race测试通过；cmd/state实际运行成功。所有旧7场景集成测试保持通过。真实模型、持久Checkpoint、跨进程恢复及exactly-once不在本日验证范围。

## 易读与 TDD 教学交付

后续页面同时遵守 [每日教学交付规范](../docs/learning/daily-lesson-standard.md) （按版本适用，V2 预览先讲义、再实践）。参考基线继续累计演进；练习面向学习者根 internal/cmd，测试必须指向实际练习目标。页面先给可编译 TODO 骨架、完整测试及分步命令，参考实现最后默认折叠。自动生成不得覆盖学习者代码。新契约需同步说明两套路径与类型的映射，不混用 model.Message；测试、夹具和前置依赖须一并交付并验证红/绿行为。

Day 08 已提供 [图解与 TDD 正式课程](../docs/learning/agent-runtime-day-08.html) 和 [完整附件及验证记录](../docs/learning/exercises/day08/README.md)。本次只改教学交付，不更换稳定接口或修改学习者实现；后续页面按这一结构增量演进。

## Day 09–15 易读 TDD 版增量（2026-11-09）

学习页与 `docs/learning/exercises/manifest.json` 定义了当天目标、完整骨架、测试及参考附件。`prepare.py` 仅在仓库外复制同一个累计模块并映射前置依赖；当天目标使用 TODO，不修改原 internal/cmd。`verify.py` 用原样附件验证可编译红灯与兼容参考绿灯，测试指向练习 internal，不绕到 examples。

- **Day 09/11**：原 executeBatch 中授权段提取为私有 `authorizeBatch(ctx,calls,step) error`，仍在整批 ID/名称检查之后、首个 Execute 之前调用；公开 Agent API、事件、错误语义不变。Day 09 提供兼容插槽，Day 11 单独练习 access.go 与该插槽；旧版本迁移时移动授权段，不能同时保留两份授权循环。
- **Day 10/12/13**：稳定接口与错误策略不变；教学附件补充边界断言，重试等待取消改用可控 context 同步，不依赖 sleep。页面包含完整原样文件和分步命令。
- **Day 14**：新增 `examples/internal/assembly` 的宿主装配入口，不新增 Runtime 协议。`Build(ctx,Config)(*Runtime,error)` 顺序完成 Client 初始化、完整发现、新 Registry、逐项 Policy、可信 Authorizer 与 Agent.New。Config.Visible 保持 nil=全部、非 nil 空集合=零描述；失败不返回部分 Runtime，但不回滚初始化流量。调用者提供尚未初始化的 Transport 并负责真实资源关闭。原 integration/week02_test.go 的七场景继续保留，新增 Build 的完整集成测试。
- **Day 15**：新增 `examples/internal/runstate` 的纯内存状态机。`New(runID,input,maxSteps)(State,error)` 与 `Advance(State,Event)(State,error)` 复用 model.Message/ToolCall/Response；阶段为 Ready、ModelRunning、ToolsPending、ToolsRunning、Completed、Failed、Cancelled。只有 StartModel 增加模型轮次；工具结果严格按 Pending ID/顺序配对；所有切片深拷贝，错误返回零 State 且原输入不变。Event 是转换输入，与 agent.Event 观测信号区分。既有 RunWithState 观测快照继续保留；纯 runstate 尚未接入该执行路径；没有持久化、Checkpoint、重放或恢复承诺。

后续章节继续复用上述状态语义，先明确状态驱动/保存/恢复的边界，不把内存快照当成可靠恢复协议。实际验证范围见 `docs/learning/exercises/README.md` 与 verification.json。

教学依赖固定在 `docs/learning/exercises/baseline`，不覆盖本节保留的 RunWithState 观测实现。纯 runstate 是设计练习模型；与已运行的 RunSnapshot 映射需在后续课程显式设计，不混用状态枚举或声称已经恢复。

## Day16 增量：纯状态机的运行所有者

### 新增与复用
- 新增 `examples/internal/runstate.Run`（只能使用 NewRun 返回的指针，不可复制或使用零值）、`NewRun(ctx context.Context,runID,input string,maxSteps int)(*Run,error)`、`Context() context.Context`、`Snapshot() State`、`Apply(Event)(State,error)`。
- Run 私有保存原 ctx、互斥和当前 State；复用 Day15 New、Advance、克隆与终态规则。State/Event/Phase/消息与旧 public 接口不变。练习目标 internal/runstate/run.go；示例与测试 import 仅作 examples/internal ↔ internal 前缀映射。
- NewRun 依次检查 nil ctx（ErrTransition）、ctx.Err（原错误）、New 的身份与预算。失败返回 nil。空 input 仍合法；不新增 cancel 函数或模块。
- 原 agent.Run/RunWithState 及观测 RunSnapshot 保留，未改造为纯状态驱动。纯 State.Step 只在 StartModel 增加，旧 Snapshot.Step 为进入Loop轮次，不能静默互换。

### 更新、错误与取消
- Apply 串行一次事件，合法则提交新状态；错误返回当前独立副本及原错误，不把 Advance 的错误零值写为当前状态。ErrMaxSteps 不自动 Abort；宿主决定受控 Reason，原依赖错误链由宿主另行保留。
- 已为终态优先拒绝所有事件并返回 ErrTransition，不被后来取消改写。非终态在锁内采样 ctx.Err；观察到取消/截止时间则沿 Advance(Cancel) 提交 Cancelled、Failure="cancelled"，保留 Messages/Pending，拒收当前事件，返回原 ctx.Err（可 errors.Is 区分 DeadlineExceeded）。
- Snapshot 只读，不观察取消并修改状态。显式 Apply(Cancel) 是状态更新，不取消 ctx；真正的取消函数归宿主。取消如果发生在检查之后，当前事件仍可能提交；无严格物理时间先后保证。
- Context 原样返回输入，供锁外模型/工具调用。没有外部 I/O 依赖、网络错误包装或任意 State setter；不把状态放进 context.Value。

### 所有权、并发与范围
- Snapshot 和每次 Apply 返回值都深拷贝当前 State，包含历史嵌套 Arguments 与 Pending；内部状态、原事件和返回副本互不别名。调用方不得在 Apply 期间并发修改 Event 缓冲区。
- Apply/Snapshot 可并发调用；16个 StartModel 竞争仅一个成功、Step=1。锁不是 Snapshot→I/O→Apply 的事务，不提供操作身份去重；宿主负责单驱动顺序及下游并发安全。Run 不可复制，Context 无额外取消能力。
- 互斥等待不支持 context 中断或公平承诺；克隆成本随状态增长。快照含私密输入/参数/正文，不是公开审计事件。
- 已开始工具后取消不回滚外部效果；被拒收的迟到结果不进入历史，Pending保留仅供诊断。没有自动重放、Checkpoint、状态版本/存储、跨进程恢复或对旧 Agent 观测状态的适配。

### 验证与迁移
新增 run.go 即可，旧 New/Advance 调用可继续使用；需要状态所有者的宿主改用 NewRun/Apply/Snapshot/Context。前置 state.go 保留 Day15；不替换旧 Agent.Event 或 RunSnapshot。教学 prepare/verify 支持 Day16，manifest 单列目标、完整测试与 Day15 support，固定 baseline 保持不动。

官方 Go1.22.2 下原样 TODO 骨架可编译，目标因 TODO 失败；相同测试在隔离 internal 参考副本通过含 race，兼容副本累计回归通过。当前 examples 普通/race 全通过。未读取或验证学习者根 internal/cmd；未验证真实 I/O、崩溃恢复或跨进程状态。每条公开行为、非法参数、迟到结果、取消/截止错误、所有权和并发承诺见 Day16 完整测试与验证记录。

## Day17 增量：Checkpoint候选的边界与所有权

### 新增与兼容
- 新增 `CheckpointBoundary`，常量 `CheckpointReady="ready"`、`CheckpointBeforeTools="before_tools"`、`CheckpointTerminal="terminal"`；`Checkpoint{Boundary CheckpointBoundary; State State}`；`ErrCheckpointBoundary`。
- 新增 `(*Run).Checkpoint()(Checkpoint,error)`、`(Checkpoint).Clone() Checkpoint`。复用Day15 State与克隆、Day16 Run互斥；不修改state.go/run.go或旧Agent.Run/RunWithState。
- 练习internal/runstate/checkpoint.go，累计答案examples/internal/runstate/checkpoint.go。仅映射import前缀，不混用model类型，共享根go.mod。

### 捕获契约
- Ready→CheckpointReady；ToolsPending→CheckpointBeforeTools；Completed/Failed/Cancelled→CheckpointTerminal；进行中或其他阶段返回零Checkpoint与可errors.Is识别的ErrCheckpointBoundary。使用NewRun产生的指针，沿Day16不支持零值/复制Run。
- Boundary和State必须来自同一次互斥读取，不分两次快照拼接。成功/失败都不改变Run状态；只读方法不观察ctx、不调用Apply、不增加Step、不清Pending。
- ctx取消但尚未Apply时仍按现有Phase捕获；Day16 Apply继续独立记录取消。终态候选保留原Pending/Failure，仅供观察归档，不允许重启。Ready阶段即使Step==MaxSteps仍可捕获，下次StartModel保持ErrMaxSteps。
- Checkpoint.State完整深拷贝Messages/ToolCalls/Arguments与Pending，历史和Pending也不能互相别名。候选、Clone、Run、原响应之间互不串改。Clone保留所有字段，零值可克隆；不验证/修复调用方制造的候选。
- Apply/Snapshot/Checkpoint可并发，Checkpoint按单次完整状态分类并复制；Clone源缓冲区不能被调用方并发改写。锁不跨后续保存/执行，不提供等待取消、公平或多步骤事务；复制成本随历史增长。

### 范围与迁移
- Snapshot()仍返回任意阶段的观察State；需要稳定候选的调用方另用Checkpoint并处理边界错误，读取cp.State，不静默更换旧签名。旧Agent.RunSnapshot与纯State尚未整合，Step语义保持前序区别。
- Boundary不是ID/版本/幂等键/恢复位置证明。Checkpoint不含ctx、锁、Model、Tool或MCP连接，不是序列化或存储确认。保存、版本冲突、反序列化校验与恢复API尚未实现。
- 宿主仍须单驱动并遵守检查/授权/执行边界；捕获不会阻止继续执行。旧ToolsPending候选可能产生于工具执行之前，之后外部操作仍可能已发生；不能据旧候选授权自动重放。终态Pending也不是未开始的证明。
- State含私密输入、参数和正文，不能直接当公开事件。无外部依赖，存储故障注入不适用于本日方法；Day18再定义写入确认与版本契约。

### 交付与真实验证
新增完整骨架/测试/Day15与16支持文件、参考附件、manifest日期17及prepare/verify范围；固定baseline、根internal/cmd不变。测试覆盖所有边界、失败原子性、所有权、候选历史、取消读取/终态与并发一致性。

官方Go1.22.2下原样骨架可编译，目标因TODO失败；相同测试在隔离internal参考副本通过含race，兼容副本累计回归通过。仓库根go test ./examples/...与go test -race ./examples/...均通过。未读取/验证学习者实现、真实模型/网络后端、持久化、崩溃恢复或exactly-once。

## Day18 增量：版本化Checkpoint存储端口与内存实现

### 新增与兼容
- 新增StoredCheckpoint{Version uint64; Checkpoint Checkpoint}、CheckpointStore接口：Load(context.Context,string)(StoredCheckpoint,error)、Save(context.Context,Checkpoint,uint64)(StoredCheckpoint,error)。
- 新增NewMemoryCheckpointStore()*MemoryCheckpointStore；零值Store也可用，首次使用后不可复制。只保留每个精确RunID的最新记录，没有删除/TTL/历史查询或容量限制。
- 复用Day15–17 State/Run/Checkpoint及深拷贝；旧捕获、Agent.Run/RunWithState不变，不混用Step和Version。不新增module，不改根internal/cmd。

### 保存、读取和错误
- Save(ctx,cp,expected)：不存在时expected=0创建版本1；存在时expected必须等于当前Version。成功产生expected+1，即使正文相同也递增；不存在却expected>0同样冲突。
- Load缺失为ErrCheckpointNotFound；Save版本不符为ErrCheckpointConflict；nilctx、空白Load键、非法候选信封或expected=最大uint64为ErrInvalidCheckpoint，保护版本不回绕。
- 信封校验仅要求RunID非全空白、MaxSteps>0、0<=Step<=MaxSteps，以及Boundary与Ready/ToolsPending/终态匹配；不校验完整历史、签名、身份或不可信序列化输入。候选应来自可信Run.Checkpoint。
- RunID按原字符串作键，非全空白的两端空格不被裁剪。不同键独立版本，新的内存Store实例没有旧记录。
- ctx检查先于参数；互斥后实际读写前再采样ctx.Err。观察到取消/截止时间返回原错误；锁等待不可取消，最后检查后发生取消仍可能提交成功。存储ctx独立于Runctx。
- 本内存实现所有错误返回零StoredCheckpoint，Save错误不修改记录；成功返回完整新记录。远端后端超时可能伴随已提交，不能把内存实现的无写入结论自动推广到远端。接口适配器必须明确确认/查询契约。

### 原子性、所有权与范围
- 比较版本与更新在一个原子操作内；Load返回对应的完整版本和正文。Save输入、Save返回、每次Load返回与内部记录均深拷贝，复用Checkpoint.Clone。
- Store可并发Load/Save，候选输入在Save期间不可被调用方并发改写；不提供执行租约或Run驱动互斥。CAS不校验候选相对旧记录的语义前进，持有最新版本仍可能覆盖为旧内容，宿主负责工作归属与进度协议。
- Save不调用Apply、不自动推进模型/工具；若要求保存成功再执行，宿主必须显式在成功后进入StartTools。错误/冲突不自动换expected重试，更不重跑外部工具。
- Version不是Step、格式版本、幂等键或恢复许可。内存实现不序列化、不落盘、不提供跨进程共享或崩溃恢复。候选含私密输入和正文，不能当公开审计信号。真实后端的ACL/持久性与恢复校验另行设计。

### 交付与真实验证
新增练习internal/runstate/store.go及完整测试；参考examples/internal/runstate/store.go/store_test.go。新增Day15–17支持附件、manifest18、prepare/verify日期支持；固定baseline和旧接口不变，import仅映射internal与examples/internal。

Go1.22.2下原样骨架编译通过、TODO红灯符合预期；同一行为测试对隔离internal兼容参考通过含race，兼容副本累计回归通过。仓库根go test ./examples/...、go test -race ./examples/...实际均通过。未读取/验证学习者实现、真实存储/网络、持久性、崩溃恢复或exactly-once。

## Day19 增量：只读恢复位置判读

### 新增与兼容
- 新增RecoveryPosition常量RecoveryReady="recorded_ready"、RecoveryReviewPending="review_pending"、RecoveryTerminal="terminal"、RecoveryExhausted="budget_exhausted"。
- 新增RecoveryPlan{Position RecoveryPosition; Record StoredCheckpoint}与PlanRecovery(context.Context,CheckpointStore,string)(RecoveryPlan,error)。
- 复用原CheckpointStore（只用Load）、StoredCheckpoint、State/Checkpoint克隆、ErrInvalidCheckpoint；不变更Save、Run、模型/工具或旧Agent接口。练习internal/runstate/recovery.go，参考examples/internal/runstate/recovery.go，仅映射import前缀，共享根go.mod。

### 读取、错误与取消
- 先storeContext检查nilctx与ctx.Err，再检查nil Store接口/空白key；输入非法不Load。原ctx与精确key传入，Load恰好一次，无重试或Save。
- Load返回后先采样ctx.Err；观察到取消/截止时间则丢弃迟到值和同时返回的Store错误，返回原context错误。否则Load错误原样返回，保留errors.Is/As；所有错误均返回零RecoveryPlan。
- Store必须合作取消、支持约定并发并在调用方检查/复制返回值时保持缓冲区稳定。无强杀goroutine；最后取消检查后仍可取消，成功返回不是未来持续有效的许可。

### 局部检查与分类
- Version>0；State.RunID精确匹配key；复用Day18正预算、Step范围与Boundary/Phase校验；Messages非空且首条Role=user。
- Ready要求Pending为空且最后消息无ToolCalls；ToolsPending要求Pending非空。所有非空Pending（含失败/取消保留项）要求最后消息为assistant、调用数量相同，逐项ID/Name/Arguments字节与Pending一致，ID非空唯一、Name非空白。bytes.Equal允许nil与空字节相等，不重做业务JSON校验。
- Completed另要求Pending为空、末消息为无调用assistant、Result等于末消息Content。Failed/Cancelled无Pending时不额外判断末消息。这些是有限一致性检查，不是完整历史重放、真实性/配置校验或格式迁移。
- Ready且Step<MaxSteps→RecoveryReady；Ready预算耗尽→RecoveryExhausted（成功判读，不返回ErrMaxSteps）；ToolsPending→RecoveryReviewPending；三个终态→RecoveryTerminal。保留记录全部内容、版本和Pending；原Advance预算错误不变。
- 成功返回cloneStored后的独立记录，Messages/ToolCalls/Arguments与Pending不共享可变引用；可并发判读且各自修改返回副本，不维护共享当前计划。

### 边界与迁移
旧store.Load保留；需要判读的宿主调用PlanRecovery并读取Position/Record，没有Restore/Resume、State setter或工具执行入口。旧Agent.RunWithState未整合到纯状态链，Step差异不变。
Position只描述一次Load观察，不是执行归属、新鲜度、授权或幂等令牌。Pending不证明未执行，Ready也可能是旧记录；终态保留项不授权重开。Version只作后续核对信息，没有获取租约或自动CAS占用。MemoryStore的非持久限制继续成立。

### 交付与真实验证
新增完整TODO、测试、Day15–18四个支持附件和参考；manifest/prepare/verify扩展至19，固定baseline不变，根internal/cmd不读不改。测试覆盖全部位置、非法记录、缺失/Store错误链、输入、取消/迟到返回、无写入、所有权与并发。
Go1.22.2下原样骨架编译通过，目标因TODO失败；相同测试对隔离internal参考通过含race，兼容副本累计回归通过；当前examples普通/race通过。学习者原实现、真实存储/模型/网络、完整可信恢复与跨进程恢复执行未验证。

## Day20 增量：重放依据与整批决策

### 新增与兼容
- 新增ReplayBasis：BasisUnknown="unknown"、BasisNotStarted="not_started"、BasisResultKnown="result_known"、BasisBackendDedup="backend_dedup"。
- 新增ReplayAction：ActionHold="hold"、ActionInvoke="invoke"、ActionReuse="reuse_result"。
- 新增ReplayEvidence{Call model.ToolCall; Basis ReplayBasis; Result *model.Message; IdempotencyKey string}，ReplayEvidenceSet{RunID string; Version uint64; Calls []ReplayEvidence}。
- 新增ReplayStep{Call model.ToolCall; Action ReplayAction; Result *model.Message; IdempotencyKey string}，ReplayPlan{Record StoredCheckpoint; Steps []ReplayStep; Blocked bool}。
- 新增PlanReplay(context.Context,RecoveryPlan,ReplayEvidenceSet)(ReplayPlan,error)及ErrReplayEvidence。复用Day15–19消息、记录、校验/克隆和原ErrInvalidCheckpoint，不修改旧Agent/Run/工具/存储接口，不新建module。

### 输入、绑定与形状
- 先检查nilctx/ctx.Err；只接受RecoveryReviewPending且记录Phase=ToolsPending并通过Day19有限校验，否则ErrInvalidCheckpoint。证据RunID/Version精确等于Record，Calls条数/顺序/ID/Name/Arguments字节与Pending对应，否则ErrReplayEvidence。
- Unknown及NotStarted要求Result=nil、键为空，分别Hold/Invoke。零或未知Basis非法，不自动当作已确认事实。
- ResultKnown要求Result非nil、Role=tool、ToolCallID匹配、无ToolCalls、键为空；Reuse保留已确认tool消息，包括已接纳的受控业务失败。
- BackendDedup要求Result=nil、键非全空白且同批不重复；Invoke保留键原字符串。键不裁剪，不放入模型Arguments；bytes.Equal比较参数，不做JSON规范化。
- 合法Unknown是完整计划中的阻塞而非函数错误；任一Hold使整批Blocked=true。非法证据/输入返回零ReplayPlan，不泄漏部分计划。

### 纯决策、证据权威与所有权
- 不Load/Save/Apply/Generate/Invoke，不清Pending、不改Version/Step/历史，也不取得租约或恢复Run。宿主先检查error和Blocked，在整批通过前不能执行或部分回填。
- Basis来自可信宿主核验，不信任模型、工具注解或readOnly推导。NotStarted需要肯定未开始证据与另行处理的执行归属；空台账/暂未查到/缺少结果不够。
- BackendDedup意味着宿主在外部核验键的主体/租户/接口作用域、同一载荷绑定、有效期及重复操作行为。枚举与键本身不能创造后端幂等性，本函数只校验声明形状，不验证真实性。
- Record/证据的旧版本可能仍相互匹配，不能推出新鲜度；未阻塞计划也不是授权或归属证明。旧Tool.Execute/Invoke没有通用键参数，本日未实现后端键传输；丢弃键调用旧接口不满足建议前提。
- 返回Record、Steps.Call、Result深拷贝，彼此与输入不共享可变引用。输入在处理期间不得并发修改；16个只读并发决策可各自修改输出。
- context在入口、每项及结束时采样；观察到取消/截止时间保留原错误，所有错误零计划。最后检查后仍可取消。函数无外部依赖，不产生存储/工具故障；证据取得与实际执行需要各自的I/O契约。

### 交付与真实验证
新增练习internal/runstate/replay.go、完整测试，参考examples/internal/runstate/replay.go/replay_test.go；仅映射import前缀。提供Day15–19五个支持文件、manifest20及prepare/verify日期支持；固定baseline及根internal/cmd不修改。
Go1.22.2下最终骨架可编译，目标在TODO处失败；同一行为测试对隔离internal兼容参考通过含race，兼容副本累计回归通过。当前examples普通/race均通过。未验证真实后端/键传输、可信证据来源、持久性、exactly-once、租约或自动恢复执行。

## Day21 增量：第三周只读审查装配

### 新增与兼容
- 新增assembly.ReplayEvidenceSource接口：Evidence(context.Context,runstate.StoredCheckpoint)(runstate.ReplayEvidenceSet,error)。
- 新增Week03Report{Recovery runstate.RecoveryPlan; Replay *runstate.ReplayPlan}、ErrEvidenceSourceRequired及ReviewWeek03(context.Context,runstate.CheckpointStore,ReplayEvidenceSource,string)(Week03Report,error)。
- 复用Day15–20全部runstate类型/规则；旧assembly.Build/Config/Runtime、Agent、消息、工具与Store接口不变。新入口是宿主composition root，不是新Runtime协议。

### 调用顺序、分支与错误
- 委托PlanRecovery完成输入检查和一次Load，保留原错误，不重试。成功后检查ctx.Err。
- 非RecoveryReviewPending直接返回完整Recovery和nil Replay，不调用Source；此时source可nil。Ready/Exhausted/Terminal不产生执行建议，终态Pending保留。
- ReviewPending要求有效非nil Source接口，否则返回ErrEvidenceSourceRequired。将Recovery.Record的Checkpoint深拷贝后交给Source一次，传同一ctx。
- Evidence返回后先检查ctx.Err，观察到取消/截止时间时优先拒收迟到值及来源错误；否则来源错误原样保留errors.Is/As，再委托PlanReplay校验并决策。所有失败返回零Week03Report，无半份报告。
- 合法Unknown产生Blocked Replay而非依赖错误。旧Version/参数错配仍由PlanReplay返回ErrReplayEvidence；不补版本、不Save或重试。
- 不Save、Apply、Generate、Invoke、不构造恢复Run、不改变Version/Step/历史。最后取消检查之后仍可能取消，依赖必须合作取消，不强杀goroutine。

### 所有权与宿主边界
Source收到独立记录副本；来源修改其输入不污染Recovery。Replay由PlanReplay提供独立记录与步骤，Report两字段、Store、Source及各返回值不共享可变缓冲区。可并发审查，前提是注入Store/Source支持并发，且来源在调用方处理返回证据时不并发改写缓冲区。

EvidenceSource是可信宿主端口，应遵守只读核验约定；适配器自身I/O、身份与证据真实性不由ReviewWeek03证明。接口既不授予执行权，也不证明后端去重/持久性；MemoryStore仍无跨进程可靠性。旧Agent观测链未整合到纯状态链。

### 交付、矩阵与真实验证
新增练习internal/assembly/week03.go、完整集成测试；参考examples/internal/assembly/week03.go/week03_test.go，只映射import前缀，不混用model类型。提供Day15–20六个runstate支持文件、manifest21及prepare/verify日期支持，固定baseline与根internal/cmd不改，共享原go.mod。

矩阵8个子场景：Ready、预算耗尽、Completed、Failed+Pending、Cancelled+Pending、Unknown阻塞、结果+后端去重、NotStarted。另覆盖Store/Source错误链、缺失Source、旧证据/非法记录、取消前后边界、副本隔离及16个并发审查。检查Load/Evidence次数、Save=0、Run/Store前后不变。

官方Go1.22.2下最终原样骨架可编译，目标因TODO失败；同一测试对隔离internal兼容参考通过含race，兼容副本累计回归及仓库根go test ./examples/...、go test -race ./examples/...均通过。未读取/验证学习者原实现、真实网络/模型、持久存储、确认服务、后端去重/键传输、执行租约或自动恢复。

## Day22：工具开始前的内存暂停门禁

新增 examples/internal/runstate/pause.go 与 pause_test.go，复用既有 State/Event/Phase/Run/Checkpoint/Store，不增加 Paused、Resume 或新 module，不修改学习者 internal/cmd，也未自动接入旧 Agent.Run。

- NewPauseGate(*Run) (*PauseGate,error)：要求 NewRun 的有效指针；nil 返回 nil/ErrInvalidPause；构造不推进。零值不可用，使用后不可复制。宿主必须将一条 Run 的独占写入权交给唯一门禁，所有推进经过 Gate.Apply；不能直接 Run.Apply 或创建第二门禁绕过。构造无法全局强制这个契约。
- PauseRequest{ID,Reason string; Checkpoint Checkpoint} 是内存快照；非空白 ID/Reason 来自宿主并原样返回，不作全局唯一性或授权声明。它含内部消息，不能整份直接公开审计。
- Pause(id,reason) (PauseRequest,error)：锁内优先观察原 ctx，然后校验空白、已有请求、Checkpoint 与 ToolsPending，再观察 ctx，记录一次请求。错误均零请求：原 ctx 错误、ErrInvalidPause、ErrPaused、ErrPauseBoundary。成功不改变 Run 的 Step/Messages/Pending/Phase，不执行工具、不写 Store、不产生保存版本。重复不会覆盖；没有恢复入口。
- Snapshot() State：独立原运行快照，不观察取消。CurrentInterrupt() (PauseRequest,bool)：当前持有请求的独立副本；无请求零值/false。两次读取不构成联合原子快照；已取消但未 Apply 时仍可能持有请求。
- Apply(Event) (State,error)：未暂停委托原 Run；持有请求且采样 ctx 有效时所有事件（包括显式 Cancel/Abort）均以当前独立 State/ErrPaused 拒绝。原 ctx 取消允许委托 Run.Apply，非终态进入 Cancelled/原 ctx 错误并保留 Pending；委托为终态后清请求。既有终态优先 ErrTransition。先前返回的请求不改变。若要终止暂停，宿主 cancel 原 ctx 后再 Apply，不依靠后台 watcher。
- Pause/Apply/CurrentInterrupt 可并发，返回 Checkpoint、State 与内部数据隔离；调用方不得并发改正在读取的 Event 或同一返回副本。Pause 与 StartTools 竞争只有两种结果：暂停胜出且开始失败，或开始胜出且暂停边界错误。上下文边界采样，不保证物理时间优先；锁等待不可取消，无公平性承诺。
- 宿主只在 Gate.Apply(StartTools) 成功后调用执行器，I/O 在锁外且传原 ctx。门禁不能硬停、撤销、回滚已开始 I/O。只保证门禁内协调，不提供跨进程/分布式 exactly-once。
- PauseRequest.Checkpoint 不包含暂停 ID/Reason/门禁状态；即使单独存它，也没有持久化暂停。Eino StatefulInterrupt 的保存/恢复语义不是本日已经具备的能力。

测试验证六组公开行为：开放/字段与位置/阻止副作用/上下文取消与终态/快照所有权与16个并发请求/Pause与StartTools竞争。受控DeadlineExceeded不依赖sleep。练习目录 docs/learning/exercises/day22，使用同一根 go.mod，reference import 映射 examples/internal → internal，四个支持文件为 state/run/checkpoint/store。原样骨架红灯、同一测试参考绿灯及race、累计结果见 day22/verification.json；真实后端、持久暂停、审批和继续未验证。

## Day23：审批决定与请求关联

新增 examples/internal/runstate/approval.go、approval_test.go；pause.go 私有新增 decision *ApprovalDecision，并在原 Apply 委托结果为终态时与 request 一同清理。其余旧公开签名、Phase/Event/消息/Checkpoint、Day22独占门禁前提不变，没有新 module，不改根 internal/cmd 或旧 Agent。

- DecisionOutcome string：只允许 DecisionApprove="approve" / DecisionReject="reject"，精确枚举，不接受大小写或空格变体。
- ApprovalDecision{RunID,RequestID,Actor string; Outcome DecisionOutcome; Reason string}：纯字符串值；四个字符串均要求非空白，合法值原样保存。RunID/RequestID精确匹配暂停快照的State.RunID与PauseRequest.ID。Actor/Reason为可信宿主输入，本包不证明身份/权限、全局唯一性、时间、新鲜度或真实性。没有存储版本/时间戳，不能当持久回执或执行令牌。
- Decide(ApprovalDecision)(ApprovalDecision,error)：同一门禁锁内，原ctx错误 → 形状ErrInvalidDecision → 无当前暂停ErrNoPause → 目标错配ErrDecisionMismatch → 已记录ErrDecisionRecorded → 再次ctx检查 → 记录首份并原值返回。所有错误零决定；不返回半结果、不自动覆盖。同值重发也ErrDecisionRecorded，不幂等返回；错配先于重复。没有暂停（包括ctx有效的终态）返回ErrNoPause。
- 成功只改变门禁decision，不修改request或Run的Phase/Step/Messages/Pending，不调用模型/工具/Store。approve与reject均保持原ErrPaused门禁；显式Cancel/Abort仍不能绕过。结束仍可由宿主取消原ctx后驱动Apply；本日没有消费决定/继续/恢复接口。
- CurrentDecision()(ApprovalDecision,bool)：有则值副本/true，无则零值/false。不观察取消、不清理、不消费；分次读取不构成联合原子快照。取消后Apply观察终态才清两项；原返回值不变。原ctx错误原样保留Canceled/DeadlineExceeded。
- Pause/Apply/Decide/CurrentDecision共用门禁协调；16个并发有效决定恰好一个成功，first writer wins。锁等待不可取消、无公平性；ctx边界采样，最后检查后仍可取消。Run原写入权仍必须交给唯一门禁，不能直接Run.Apply或另建Gate绕过。
- 本日无外部审批依赖，因此无依赖失败路径；身份/权限服务、存储故障、网络超时由未来宿主适配承担。内存决定随进程退出丢失；仅保存旧Checkpoint不包含暂停ID或决定。没有真实审批服务、持久性、分布式去重、工具副作用或exactly-once保证。

迁移：新增approval.go；在PauseGate增加decision字段，在Apply原terminal分支增加g.decision=nil；所有旧接口不改参。练习副本目标internal/runstate/approval.go，四个支持state/run/checkpoint/pause中仅pause含兼容增量；手工迁移仅追加字段/清理，不覆盖学习者整文件。新建docs/learning/exercises/day23骨架/完整测试/支持/参考，共享根go.mod，import映射examples/internal→internal且不改断言。材料验证见day23/verification.json，学习者原实现未验证。

## Day24：人工决定与继续路径

新增 examples/internal/runstate/resolve.go、resolve_test.go，新增 ResolveDecision(runID,requestID string)(State,error) 与 ErrDecisionRequired。原 state/run/checkpoint/pause/approval 全部复用，不改旧公开签名、消息、Phase/Event或根internal/cmd。Decide仍只记录，Apply仍在持有暂停且ctx有效时拦事件；本日显式消费入口是独立动作。

- 同一门禁锁覆盖目标检查、Run.Apply与消费；宿主仍必须将同一Run的写入权交给唯一Gate，禁止绕过或另建Gate。零值不可用、使用后不可复制，锁等待不可取消，无公平性承诺。
- ResolveDecision先观察原ctx；若已取消，委托Run.Apply(Cancel)，非终态提交Cancelled/原Canceled或DeadlineExceeded，保留Pending并按终态清两项，即使ID非法或无暂停。已有终态仍由Run.Apply优先ErrTransition，不覆盖结果。
- ctx有效时取得独立当前State，再依次检查：ID非空白否则ErrInvalidDecision；无request则ErrNoPause；RunID/RequestID与当前暂停精确不符则ErrDecisionMismatch；无decision则ErrDecisionRequired。合法ID原样比较，不做Trim规范化。前置失败返回当前独立State，不改变元数据/Run，不返回零State。
- 当前DecisionApprove映射StartTools，成功返回ToolsRunning/nil；DecisionReject映射Abort(Reason)，成功返回Failed/nil，Failure原样为决定Reason。Step/Messages/Pending沿旧事件契约保留，不伪造工具消息、不增加模型轮次。只通过原Run.Apply更新，不重写转换。
- 委托成功或委托结果为终态时清request/decision；委托非终态错误保持两项并原样返回。Run.Apply再次观察ctx，可在合法审批分支提交Cancelled/原错误；最后采样后仍可能取消。没有背景监听、硬中断、物理时间优先或副作用回滚。
- 成功消费后CurrentInterrupt/CurrentDecision零值false，旧调用方副本不变。ctx有效的重试ErrNoPause，可能同时返回ToolsRunning；宿主只能在本次ResolveDecision无错误且Phase=ToolsRunning时执行工具。reject虽nil错误但Phase=Failed，不能执行。已开始工具阶段，不再Apply(StartTools)；后续ToolsReturned仍按原Pending顺序/ToolCallID回填并进入下一轮模型。
- 16个并发有效消费恰一成功，其余ErrNoPause；每份State深拷贝，调用方可各自修改。不同新RequestID可挡住旧请求，宿主应在Run生命周期内不复用RequestID并隔离RunID；旧Pause未强制历史去重，本日无台账，相同目标复用时不能区分旧重试。精确匹配不是授权、防重放或全局唯一性证明。
- 方法无外部I/O/Store/审批服务；没有这些依赖的失败路径。工具执行在锁外并传原ctx，真实执行策略与后端幂等另行负责。推进到ToolsRunning与实际I/O之间可崩溃；内存一次消费不等于持久恢复、审计归档、执行归属或exactly-once。

迁移只需新增resolve.go；宿主将审批后的继续分支改为ResolveDecision并同时检查本次error/Phase。原类型、构造和读取/记录方法无需改参。练习副本internal/runstate/resolve.go，五个原样support为state/run/checkpoint/pause/approval，所有文件共享根go.mod；reference import仅examples/internal→internal映射，不改行为断言。原始红绿/race/累计材料记录见docs/learning/exercises/day24/verification.json，学习者原实现、真实身份权限/后端和持久性未验证。

## Day25：中断状态与保存边界

新增examples/internal/runstate/pause_snapshot.go、pause_snapshot_test.go，不修改旧类型、Phase/Event、消息、门禁、决定或消费方法，也不改根internal/cmd。所有示例共享根go.mod；旧接口与构造参数保持。

- PauseSnapshot{SchemaVersion int; Request PauseRequest; Decision *ApprovalDecision}：本日只接受PauseSnapshotSchema=1。Request沿用ID/Reason/Checkpoint，Checkpoint只存一份；Decision可nil，非nil为原approve/reject结构。格式版本不是StoredCheckpoint.Version、Step、新鲜度或执行权。
- Clone() PauseSnapshot：Checkpoint深拷贝、Decision值复制，不校验/保存/授权，零值可用。输出与输入及门禁不共享可变缓冲区。
- Gate.PauseSnapshot()(PauseSnapshot,error)：同一g.mu内先观察原ctx→无request则ErrNoPause→复制请求与决定→有限校验→再观察ctx。错误零候选，原Canceled/DeadlineExceeded保留，内部非法候选ErrInvalidPauseSnapshot。只读，不Apply/消费/清理；取消仍由其它推进入口提交终态。捕获与Decide/Resolve共享协调，可能见nil/完整决定，或消费前旧候选/消费后无请求；返回不是实时/新鲜视图。
- 有限校验：SchemaVersion=1，ID/Reason非空白；复用validateCandidate的RunID/预算/边界规则；限定BeforeTools/ToolsPending，Result/Failure空，Messages首条user、Pending非空、末条assistant；末条ToolCalls与Pending逐项ID/Name/Arguments字节内容一致，ID非空且唯一、Name非空白。Decision若有，精确匹配RunID/RequestID，Actor/Reason非空白且Outcome合法。不是完整历史重放、参数JSON业务验证、来源或权限认证。
- EncodePauseSnapshot(PauseSnapshot)([]byte,error)：先校验、全新Gob流编码，再检查MaxPauseSnapshotBytes=1<<20（1,048,576字节）上限。失败nil/ErrInvalidPauseSnapshot，不保留Gob内部错误链；成功字节归调用方。参数是json.RawMessage，Gob保持字节内容，避免JSON重新编码破坏既有字节身份；不要求参数在本层为合法JSON。空切片可能归一为nil，不保证内存表示或编码字节稳定/规范。
- DecodePauseSnapshot([]byte)(PauseSnapshot,error)：输入非空且不超上限；独立bytes.Reader解一条Gob值、无剩余字节、同样校验。截断/垃圾/尾随/第二条流/旧或未知格式/关联错配统一零候选和ErrInvalidPauseSnapshot。成功不引用输入，每次解码独立；不创建Run/Gate、不执行、不保存、不迁移。Gob未知字段等兼容行为仍按标准库，不声明严格规范格式。
- 捕获/Clone无此大小限制，编码后才检查长度；大小上限不构成解码内存CPU硬隔离。编解码无ctx或中途取消，输入在处理期间不得并发修改，多个读者可各改自己的输出；锁等待不可取消、无公平性、末次ctx检查后仍可取消。
- 编解码面向可信宿主记录，不是任意网络输入的安全解析器；含内部消息/参数/决定，不能直接公开审计。没有真实性/新鲜度、持久确认、CAS、租约、幂等键、外部副作用或exactly-once保证。旧CheckpointStore.Save只接收Checkpoint，不得丢弃请求/决定后宣称完整保存；MemoryStore也不持久。旧记录不能自动合成批准或恢复凭证。

迁移只新增文件；宿主需要候选时用Gate.PauseSnapshot一次捕获，替代分次拼接CurrentInterrupt/CurrentDecision。旧构造、类型与方法不改参；旧Checkpoint映射Request.Checkpoint、PauseRequest/ApprovalDecision原定义复用，新增格式版本；旧字节没有完整字段时拒绝，不自动迁移。未来修改导出结构需显式版本/迁移设计。

练习internal/runstate/pause_snapshot.go，七份support为state/run/checkpoint/store/pause/approval/resolve，store仅复用基础校验，不调用Save。完整骨架/测试/支持/参考及红绿/race/累计证据见docs/learning/exercises/day25；import只映射examples/internal→internal，不改断言。学习者原实现、真实存储/工具/模型、身份权限、持久恢复均未验证。

## Day26：故障与外部执行确认

新增examples/internal/runstate/outcome.go、outcome_test.go，复用State/Run/门禁及Day20 ReplayEvidence/ReplayBasis，不改旧公开签名、消息、Phase/Event或根internal/cmd。输入是可信ToolsRunning观察，不把Day25 ToolsPending暂停候选改成进行中，也不伪造StoredCheckpoint.Version去调用PlanReplay。

- ToolAttempt{RunID string; Step int; Call model.ToolCall}：逻辑调用身份；Step仍为模型轮次，不是网络重试次数。宿主另行绑定租户/权限/后端操作作用域。
- ToolOutcomeEvidence{RunID string; Step int; Evidence ReplayEvidence}：返回RunID/Step及Evidence.Call.ID/Name/Arguments原字节须精确匹配。只接受Unknown/NotStarted/ResultKnown，前两者Result=nil，后者Result非nil且Role=tool/ToolCallID匹配/无ToolCalls；Content可空。全部IdempotencyKey必须空，BackendDedup与未知Basis拒绝。Day20重放策略不变，本日不将去重能力当结果。
- ToolOutcomeSource.Lookup(context.Context,ToolAttempt)(ToolOutcomeEvidence,error)：可信只读宿主端口，传原核验ctx，合作取消、支持所需并发、返回owned buffers；不得重执行业务操作。可修改输入副本，不得返回后继续并发修改输出。身份、权限、真实性/新鲜度/操作关联由来源与宿主负责；台账未查到不是NotStarted证明。
- ToolOutcomeReport{Observed State; Evidence []ToolOutcomeEvidence; AllResultsKnown bool; Results []model.Message}：Observed独立观察，Evidence按Pending顺序完整保留；仅每项ResultKnown时AllResultsKnown=true并提供完整Results，否则Results=nil。Observed/Evidence.Call/Evidence.Result/Results及来源/输入分别独立。报告不是原子检查Apply令牌、执行权、保存确认或实时状态。
- InspectToolOutcomes(ctx,source,observed)(ToolOutcomeReport,error)：nilctx→ErrOutcomeState；已取消ctx原错误优先；非法观察ErrOutcomeState、零查询；有效观察而nilsource→ErrOutcomeSourceRequired。来源须可用接口，typed-nil不属支持前提。
- 观察有限校验：非空白RunID，ToolsRunning，MaxSteps>0且0<Step≤MaxSteps，Result/Failure空，首条user、末条assistant，Pending非空且与末条ToolCalls逐项等长/ID/Name/参数字节一致，ID非空唯一、Name非空白。不重放完整历史或校验业务参数/来源真实性。
- 每项查询前采样ctx，用独立ToolAttempt按顺序Lookup一次；返回后取消优先于值和来源错误，否则原错误链原样返回；再校验身份/形状，失败ErrReplayEvidence。全部处理后再次采样ctx。所有错误零报告，立即停止，无自动重试；已发生的只读查询不会因零报告撤销。
- 查询失败不能伪造Unknown，Unknown不能推导NotStarted，NotStarted不触发Invoke。函数不Apply/Save/Load/Invoke或创建恢复Run；只有仍拥有当前运行的宿主重新核对ctx/Phase/Step/Pending和归属后才能考虑完整ToolsReturned。原执行ctx取消时，新核验ctx不会使Run恢复执行。
- 输入处理期间不得并发修改；来源支持并发时可并发核验同一只读观察，各改返回报告。最后ctx检查后仍可取消；来源须合作，不强杀协程/硬超时。没有持久确认、外部执行日志实现、租约、真实后端幂等或exactly-once保证。

迁移只新增文件；旧类型/构造/记录/消费方法均不改参。复用ReplayEvidence逐项内容，新增RunID/Step封装；宿主在故障分支注入只读来源并调用新入口，后续回填与恢复协调独立处理。练习internal/runstate/outcome.go，九份support为state/run/checkpoint/store/recovery/replay/pause/approval/resolve，store/recovery随累计replay依赖提供，本日不执行其Load/Save。共享根go.mod，reference import仅examples/internal→internal映射，不改断言。原始红绿/race/累计记录见docs/learning/exercises/day26，学习者原实现、真实台账/模型/工具副作用、持久恢复及来源真实性未验证。

## Day27：恢复编排与竞争边界

新增examples/internal/runstate/reconcile.go、reconcile_test.go。新增Gate.ReconcileToolResults(queryCtx context.Context,source ToolOutcomeSource)(State,error)、ErrOutcomeIncomplete与ErrOutcomeConflict。旧类型/消息/Phase/Event、门禁构造、决定/消费/快照/核验/存储接口全不改，不改根internal/cmd，不新建module。

- 作用是同一存活Run内缺失工具消息的协调回填，不是字节加载/进程重建、分布式接管、持久确认或真实工具exactly-once。
- 阶段一不持g.mu：Gate.Snapshot观察→InspectToolOutcomes(queryCtx,source,observed)。原核验错误保持，包括nilctx/非法观察ErrOutcomeState、缺来源ErrOutcomeSourceRequired、ctx错误、来源Is/As错误链、ErrReplayEvidence；返回点读取当前独立State，不提交。合法但非AllResultsKnown→当前State/ErrOutcomeIncomplete，不重试、Invoke或部分回填。
- 阶段二同一g.mu：读取当前Run.State→再次检查queryCtx→完整State与report.Observed按值比较→不符ErrOutcomeConflict或委托原Run.Apply(ToolsReturned,report.Results)。完整比较包括RunID/Phase/Step/MaxSteps/全部消息与参数字节/Pending/Result/Failure和值表示，不只比较CallID或Phase。不能比较后放锁再Apply，不能递归Gate.Apply锁死自己。
- 比较和提交仅由唯一Gate协调，宿主必须交出原Run独占写入权；不得绕过Run.Apply或新建另一Gate。来源需受信只读、合作取消和支持所需并发，沿用Day26输入输出所有权。函数不接收外部构造报告，也不重新实现来源验证规则。
- 成功ToolsReturned→Ready、Pending=nil，按顺序追加完整工具结果，Step不变；后续模型仍由宿主驱动。本次成功后普通再次调用初始Ready→ErrOutcomeState且零查询；两位协调者都已持旧观察时则一成功一ErrOutcomeConflict。所有返回State独立，错误也可能返回其它动作推进后的Ready/Cancelled，不能只看Phase声称本次成功。
- queryCtx只控制只读查询与提交前检查，查询阶段失败不Apply，也不主动提交原Run取消；同一个ctx预取消可能返回ToolsRunning/Canceled。提交时原Run.Apply检查原执行ctx：当前仍匹配且原ctx取消→Cancelled/原Canceled或DeadlineExceeded，保留Pending、不追加结果，按旧门禁终态规则清request/decision。若其它动作已改变当前状态，先返回冲突保留它；queryCtx检查在比较之前。
- 最后queryCtx检查后仍可能取消；若原执行ctx独立且允许，提交仍可能成功，不在提交后用查询取消错误掩盖已提交结果、不回滚。锁等待不可取消、无公平性；Lookup在锁外，阻塞时其它合法门禁操作仍可进入。
- 不自动重查/重试、不调用工具/模型、不Load/Save、不创建恢复Run。当前State不变只说明本地条件匹配，不证明来源真实/新鲜或授权、后端幂等、全局租约。新轮次即使相同调用ID/参数，Step/历史变化也使旧报告冲突。

迁移只新增文件；宿主原Snapshot→Inspect→Apply故障分支可改为Gate.ReconcileToolResults，并同时检查本次error。成功后不再次手动ToolsReturned；原Inspect仍用于独立诊断。共享根go.mod，练习internal/runstate/reconcile.go，十份support为state/run/checkpoint/store/recovery/replay/pause/approval/resolve/outcome，前序依赖原样提供；reference import只examples/internal→internal映射，不改断言。原始红绿/race/累计记录见docs/learning/exercises/day27；学习者原实现、真实来源/工具/模型后端、持久恢复和分布式执行归属未验证。

## Day28：第四周宿主集成

新增examples/internal/assembly/week04.go、week04_test.go。ToolBatchExecutor func(context.Context,[]model.ToolCall)([]model.Message,error)为真实I/O端口，要求原ctx合作取消、原序结果、输入可改副本和owned输出；不是Lookup，也不绕过宿主授权/策略。Week04Host私有持有原Run、唯一Gate和执行回调，零值不可用、不复制。

BuildWeek04(ctx,runID,input,maxSteps,execute)(*Week04Host,error)先NewRun，保留其ctx/输入错误，再检查execute非nil否则ErrWeek04ExecutorRequired，再NewPauseGate。Gate()稳定返回同一指针供宿主推进模型事件与Pause。Continue期间由它独占普通推进，其他写入仅限取消，不并发Continue或推进其它模型轮次；不同Host可在端口支持时独立并发。

Week04Report{Pause PauseSnapshot; Payload []byte; State State; ExecutionErr error; Reconciled bool}保留已完成阶段，不是零报告错误契约。State每次返回前独立快照；Pause/编码字节/State分别拥有数据。Payload只是候选，不是保存确认；ExecutionErr保留执行回调原错误，即使核验成功；Reconciled仅在执行error后Reconcile成功才true，正常成功为false。

Continue(decision,queryCtx,source)(Week04Report,error)：Decide→PauseSnapshot→Encode→Decode→ResolveDecision；任何失败立即返回，已记录决定不回滚。reject→Failed/nil，零执行零查询。批准ToolsRunning后先查原ctx再执行恰一次，传原Run.Context及owned Pending；执行后再观察原ctx，取消优先委托Gate.Apply记录取消，丢弃迟到值/错误，不查询。ExecutionErr保留。无执行error时Gate.Apply(ToolsReturned)；错误形状返回原转换错误，不自动改查询。执行有error且原ctx有效才ReconcileToolResults(queryCtx,source)，同次部分results不使用，核验错误原样返回，成功Reconciled=true。queryCtx/source只在该错误分支必需，正常或拒绝可nil。

旧runstate/Agent/assembly.Build/ReviewWeek03接口不变，不新建module、不改根internal/cmd。模型阶段由宿主用Gate驱动，未自动调用Agent.RunWithState。无Save/Load、自动工具重试、持久加载/恢复或分布式归属；ctx边界采样，不强杀协程/回滚副作用；来源真实性/新鲜度与权限仍由宿主负责。编码过大失败仍保留暂停/已记录决定，不自动重发决定。

迁移：新增本组合文件；宿主用Build配对Run/Gate，模型响应后Pause，再Continue，不在其成功后重复ToolsReturned。十二份runstate支持文件原样提供，练习internal/assembly/week04.go，reference仅examples/internal→internal映射且不改断言。九场景矩阵及构造/编码失败/取消/所有权和8个独立Host见docs/learning/exercises/day28/verification.json；真实后端/模型、权限、持久恢复与学习者原实现未验证。

## Day29：模型输入与完整历史分离

新增 examples/internal/contextview/builder.go、builder_test.go；共享根 go.mod，不改 Agent/Run/Gate/Week04Host、Message、ToolCall、Response、ToolBinder 或 learner internal/cmd。NewBuilder(instruction string)*Builder 保存字面量宿主配置；空串不加 system，空白串原样保留，花括号不插值。Builder 零值有效、nil 指针不支持、创建后不可变。

- View{Messages []model.Message; HistoryMessages int} 是本次模型输入，不是状态、Checkpoint、记忆或保存回执。HistoryMessages 是输入历史消息数（不含新增system），没有 token 估算含义。
- Build(ctx,history)(View,error)：nilctx→ErrContextRequired；预取消/超时→原 context 错误优先；历史必须非空、首条user。顶层仅user/assistant，ToolCallID必须空；user不可有ToolCalls。assistant批次必须紧跟等量tool结果且顺序、ID精确匹配，结果不能有ToolCalls；孤立tool、历史system、未知role、缺结果、错序、空白ID/Name、批内重复ID拒绝，统一零View/ErrInvalidHistory。跨批ID可复用，不重放完整Agent历史或校验来源/权限/JSON业务参数。
- 验证后以新slice前置可选system并深拷贝原消息、ToolCalls及Arguments；不重写角色/ID/内容/字节，不删消息，不把tool正文当instruction。返回前再次ctx采样；错误零View，不改变调用方历史。输入处理期间不得并发修改；多个只读Build可并发，各自输出可改。
- Generate(ctx,next,history)(*model.Response,error)：先Build，失败零模型调用；再检查next非nil否则ErrModelRequired（typed-nil不支持）；调用前再次ctx采样；传原ctx与owned View.Messages，恰调用一次next.Generate。调用后ctx错误优先、丢弃迟到response/error；否则下游error原样返回、response=nil，未重试；nilresponse/nilerr→ErrNilResponse。成功完整保留Response的FinishReason/Usage和Message字段，并深拷贝返回Message.ToolCalls.Arguments；不额外验证assistant角色或判定任务成功，仍由既有宿主负责。
- Generate显式接收已配置/已绑定工具的model.Model，不实现model.Model接口，也不宣称透传可选ToolBinder。宿主在原模型I/O边界选择调用它，工具绑定仍在之前完成。Agent.RunWithState保持原链路；Week04Host.Continue不调用模型。宿主只把真实Response交给原ModelReturned，不把View写回State.Messages或替换Pending/原执行ctx。
- 无Store/Memory/检索/Tokenizer/外部模板服务；取消是边界采样，下游合作处理，无硬中断/回滚。构造和Build无外部依赖，依赖失败测试在Generate的model端口。并发共享Builder需要下游并发安全；并发修改源history不支持。

迁移为新增contextview包；旧签名全不改。宿主可将 next.Generate(originalCtx, history) 替换为 builder.Generate(originalCtx, next, history)，保留原错误检查和响应Apply；只在明确需要该模型输入策略的宿主选择使用，不能直接把Builder传给agent.New。练习映射internal/contextview与internal/model，只有model.go为原样support；不每天重建module。骨架、完整测试及兼容验证见docs/learning/exercises/day29；真实模型效果与学习者原实现未验证。Day30在该视图边界讨论预算与完整片段选择，不提前实现压缩。

## Day30：完整用户轮次的窗口策略

新增 examples/internal/contextview/window.go、window_test.go；共享根go.mod，不修改 Builder/View、Message/ToolCall/Response、Agent/Run/Gate/Week04Host 或根internal/cmd。旧Day29接口、错误与消息数语义全部保留。

- Window{builder *Builder; maxMessages int} 为不可变策略，NewWindow(builder,maxMessages)(*Window,error) 要求builder非nil、maxMessages>0，否则nil/ErrWindowConfig；可接收有效零值Builder。maxMessages计入可选system，单位是消息条数，不是token/字节/Provider限额。Window零值不可用；nil接收者不支持。
- 用户轮次定义为一条user至下一条user之前的全部历史消息；连续user各是独立轮次，Content可空。同一轮可能包含多次assistant工具请求及全部结果。不是模型Step、工具批次或网络重试次数。
- WindowView嵌入原View（Messages为独立模型输入、HistoryMessages为本次输入的原历史总数），新增RetainedMessages/DroppedMessages，只计历史不含system。成功时两者之和=HistoryMessages，Messages长度=RetainedMessages+可选system数；不改旧View语义、不表示token用量或长期记忆。
- Build(ctx,history)(WindowView,error)先nilctx→ErrContextRequired、预取消/超时→原ctx错误，再检查Window配置→ErrWindowConfig；调用原Builder.Build完整验证和复制所有历史，原错误保持。非法旧前缀即便将被丢弃也拒绝，不能靠裁剪隐藏错误。顶层角色、完整工具批次、ID/参数字节等全沿Day29。
- 只保留从某条user开始至结尾的连续后缀；最新用户轮次与可选system必须能完整放入，否则零WindowView/ErrWindowBudget。由新到旧尽量纳入相邻完整轮次，碰到首个放不下的轮次即停止，不跳过它挑更旧的短轮次，不拆轮填满空位，不重排/改角色/生成摘要。恰好等于预算允许；预算可有未用空间。
- 返回前再采样ctx；所有错误零WindowView、原历史不变。输出、输入与不同调用不共享可变消息/ToolCalls/Arguments，来自原Builder的owned副本；输入处理期间不得并发修改。无Store/Tokenizer/模板/检索等外部依赖，不是CPU内存硬隔离：完整历史仍先验证并复制。
- Generate(ctx,next,history)(*model.Response,error)先Window.Build，失败不调用模型；成功剥离视图system，向原Builder.Generate传保留历史，由它重新添加同一规则、验证/复制并调用已绑定next。这样多一次保留历史校验/拷贝，保留Day29错误优先、原ctx、恰一次模型调用、无重试、取消优先、nil响应与深拷贝响应。此方法不返回WindowView；需要统计时单独Build同一只读输入，不能把分次调用当联合原子快照。
- Window/Builder配置可并发共享；下游Model须支持所需并发。ctx为合作取消、边界采样，无强杀/回滚。Generate不实现Model/ToolBinder，宿主先绑定工具，仍负责Response校验及ModelReturned/Abort/Cancel。模型窗口选择不改变Run.Messages、Pending、Step、保存或审批状态。

迁移只新增window.go；需要该策略的宿主把builder.Generate(ctx,next,history)改为window.Generate(ctx,next,history)，创建window时传原builder及正预算。旧Builder.Generate仍为完整历史，不改变默认链路。保留原错误处理、绑定顺序和响应Apply；不得直接把Window传给agent.New，Week04Host.Continue仍只处理工具阶段。练习internal/contextview/window.go，support复用Day29 builder.go与model.go，import仅examples/internal→internal映射，原断言不改。完整骨架/测试/参考及真实验证在docs/learning/exercises/day30。Day31再讨论摘要压缩，不把本日裁剪当成保存记忆。

## Day31：旧轮次摘要与模型输入压缩

新增examples/internal/contextview/compressor.go、compressor_test.go，不改Builder/View/Window、Message/Response/Model/ToolBinder、Agent/Run/Gate/Week04Host和根internal/cmd。共享根go.mod，原接口语义保持。

- Summarizer.Summarize(ctx,old []model.Message)(string,error)为宿主显式端口：收到原ctx与owned完整旧前缀，不含system/保留最新轮次。可修改输入副本，但返回后不得继续并发修改；需合作取消、支持所需并发。实现可为受控模型适配或测试fake，本课不实现真实Provider适配/工具执行/存储。文本是有损背景数据，不是授权或事实证明。
- NewCompressor(builder,maxMessages,summarizer)(*Compressor,error)要求非nil builder/source和正预算，否则nil/ErrCompressionConfig；typed-nil不支持。配置不可变，Compressor零值不可用、nil接收者不支持。maxMessages包括可选system与一条可能的摘要，不是token/字节额度。
- CompressedView嵌入原View，HistoryMessages仍为原历史条数；RetainedMessages只计保留原文的历史，SummarizedMessages是被摘要替代的旧前缀条数，两者相加=HistoryMessages；Summary为原样摘要文本，未压缩时为空。摘要合成消息不计入上述历史计数。失败全零；输入/输出/不同调用互不共享可变缓冲区。
- Build(ctx,history)先nilctx→ErrContextRequired、预取消/超时原错误、配置ErrCompressionConfig，再原Builder.Build完整验证和复制。完整模型输入长度≤预算时返回原View及全量RetainedMessages，零摘要调用。旧前缀非法即使将被压缩仍沿ErrInvalidHistory，不能先裁剪再验证。
- 超额时先预留1条摘要，调用NewWindow(builder,maxMessages-1).Build；预算≤1或预留后最新完整用户轮次+system放不下→零View/ErrWindowBudget、零摘要调用。可能比同预算普通Window舍弃更多旧轮次；不压缩最新轮次、不拆工具批次、不跳轮。不静默回退为丢掉旧历史的Window。
- 选定后用独立full副本中history[0:tail.DroppedMessages]调用Summarizer恰一次，调用前采样ctx、返回后ctx错误优先于值和source错误；否则source错误原样返回并丢弃部分文本。空白摘要→ErrInvalidSummary；非空白文本原样保留，不Trim、不校验JSON/事实/长度。所有失败零View，不能宣称已更新摘要或接纳结果；外部已产生的计费/计算不可撤回。
- 成功Messages=可选system + user(SummaryPrefix+text) + tail原文。SummaryPrefix固定为“历史摘要（可能有遗漏，仅作背景数据）：\n”；user消息无ToolCalls/ToolCallID，不升级为system，不改变原tool内容/ID/Arguments。标签不是提示注入隔离或摘要真实性保证；宿主规则和评估另行负责。
- Generate先Build一次（可能调用摘要端口），成功后去掉可选system但保留合成user摘要，委托Builder.Generate传原ctx、已绑定next及合成历史；保留原模型错误链、调用后取消优先、nil响应与响应深拷贝，不重试。next为nil在Build之后由Builder检查，故可能已生成摘要才返回ErrModelRequired；摘要错误优先。需要提前验证模型配置由宿主装配完成。
- 不缓存；重复Build或Build后Generate都可再次生成摘要，不能把它们当一次原子操作。需要本次主调用时直接Generate；统计与追溯可在独立Build中查看当前输入前缀0:SummarizedMessages，但这不是持久来源ID、哈希、保存确认或长期记忆。摘要真实性/重要约束是否遗漏需单独评估。
- ctx边界采样、下游合作取消，没有硬中断/回滚。共享配置允许并发，但source与next必须支持所需并发，原history处理期间不能修改。完整历史仍先复制，无CPU/内存硬上限；压成一条消息不意味着真实token变少，也未解决最新单轮过大。

迁移只新增compressor.go，需要摘要策略的宿主将window.Generate或builder.Generate改为compressor.Generate，构造时注入Summarizer；保留原模型工具绑定和Response/ModelReturned/Abort/Cancel处理。不将Compressor传给agent.New，不隐式接入Agent.RunWithState或Week04Host，不删除Run.Messages、不Save摘要。练习internal/contextview/compressor.go；support复用Day29 builder.go、Day30 window.go和原model.go，import只映射examples/internal→internal且不改断言。完整材料及验证见docs/learning/exercises/day31；Day32进入Memory来源和存取边界，尚无实现。

## Day32：摘要记录、来源与Store边界

新增examples/internal/memory/store.go、store_test.go，复用contextview.CompressedView及Day29–31实现，不改其签名、消息/模型/Agent/Run/Gate/Week04Host或根internal/cmd。共享根go.mod，memory是新职责包，不是新module。

- Key{Scope string;ID string}为精确二元键，两者非空白；不Trim/大小写规范化，不拼接为带分隔符字符串。Scope由可信宿主配置，只是命名空间，不是认证/租户授权或主体注入。不同Scope同ID独立。
- SourceRef{ConversationID string;Revision uint64;StartMessage int;EndMessage int}为宿主声明的对话修订及0基半开区间[start,end)。ConversationID非空白、Revision>0、0≤start<end。Revision不是Store版本/Run.Step/Checkpoint CAS，字段存在不证明原文存在、真实性、新鲜度或访问权限。
- Entry{Key Key;Summary string;Source SourceRef}只含值字段，Summary非空白但原样保留（不Trim、无事实/长度验证）。Put/Get/转换的值副本可独立修改，不需要复制消息切片或持有完整原文。
- Store.Put(ctx,Entry)error / Get(ctx,Key)(Entry,error)为可替换端口。MemoryStore实现为进程内map[Key]Entry+RWMutex，零值可用、使用后不可复制、nil接收者不支持。Put同键替换，最后提交值胜出，即使来源Revision下降也不拒绝；无CAS/历史/TTL/持久性，新实例为空。
- MemoryStore.Put/Get先nilctx→memory.ErrContextRequired、预取消/过期原ctx错误，再验证key/entry→ErrInvalidEntry；锁内再次采样ctx，再读写。缺键Get零Entry/ErrNotFound，非法key不是未命中；所有Get错误零Entry。锁等待不可取消，无公平性；最后采样后可取消，Put仍可能提交成功。Entry值字段不共享可变缓冲区。
- FromCompressedView(key,conversationID,revision,view)(Entry,error)为纯转换。要求SummarizedMessages>0、RetainedMessages>0、HistoryMessages>SummarizedMessages且HistoryMessages-SummarizedMessages=RetainedMessages；Summary及key/source合法。生成Entry.Source范围[0,SummarizedMessages)，Summary原样。错误零Entry/ErrInvalidEntry，不调用Store/模型/摘要端口；无ctx或外部依赖。只检查元数据，不重新检查View.Messages或重放历史，必须由宿主绑定真实原文修订。
- SaveSummary(ctx,store,key,conversationID,revision,view)(Entry,error)先nilctx/预取消，再FromCompressedView，再检查非nil Store否则ErrStoreRequired（typed-nil不支持），调用前采样ctx，传原ctx/value Entry给Put恰一次。返回后ctx错误优先；否则Put错误原样保留原因链，所有失败零Entry，成功返回转换的Entry。无自动重试/Get/事务/回滚；Put可能已提交后才返回错误或取消，不能据错误宣称没写入。调用方可用独立ctx诊断读取，不恢复已取消Run。
- 本日只保存摘要记录、按精确键读回，不生成检索结果、不把Memory注入模型、不Apply/保存Checkpoint，也不使摘要变为可信事实。读取权限、选择/预算、失效和存储持久性为宿主及后续策略职责。

迁移新增memory/store.go即可，旧contextview接口不改。需要显式保存的宿主使用Compressor.Build一次→SaveSummary；必要时Store.Get核对，并用已构建View去掉可选system后调用Builder.Generate。不能再调用Compressor.Generate期待复用这次view（它会重新Build），也不能把Store插入Compressor内部假称自动持久化。FromCompressedView拒绝未压缩view，宿主应仅在SummarizedMessages>0时保存。Agent.RunWithState和Week04Host仍无隐式Memory调用。练习internal/memory/store.go，support复用builder/window/compressor/model，只映射examples/internal→internal、不改断言。完整材料和真实验证在docs/learning/exercises/day32；Day33再进入读取选择与模型输入边界。

## Day33 · Memory读取选择与模型输入
新增 `examples/internal/memory/recall.go`、`recall_test.go`。复用 Day32 的 Key/SourceRef/Entry/Store 及 Day29 Builder，所有旧签名不变。Recall 按可信宿主精确键读取一次；只将 errors.Is(ErrNotFound) 视为未命中，其余依赖错误原链返回。命中须有合法 Entry、完全一致 Key/SourceRef，且原始 Summary 的 UTF-8 字节数不超过正数 MaxSummaryBytes。无截断、排序、权限、真实性、TTL、CAS 或重试保证。
GenerateWithMemory 先 Builder.Build 验证并深拷贝完整历史，再 Recall；命中在可选 system 后、原始首条 user 前加入 user 背景文字及来源标签。未命中沿用原历史，错误不调用模型。最后由 Builder.Generate 执行一次主模型并复制响应。nil Builder 先报 ErrBuilderRequired；nil Model 在读取后由 Builder 报 ErrModelRequired。原 ctx 取消优先于依赖晚到结果/错误，错误返回零 RecallResult 或 nil Response。
MaxSummaryBytes 仅预算原始摘要，不含标签、来源、历史、schema 或输出，不是 token/完整输入预算；来源相等只是对宿主声明的核对。Scope 不做认证授权。并发要求共享 Store/Model 可并发且调用中外部输入不被改写；typed-nil 依赖不支持。每次 GenerateWithMemory 最多 Get 一次/Generate 一次/Put 零次，独立 Recall 后再调用该函数会再读一次，没有联合快照。
迁移：旧 Builder.Generate(ctx,next,history) 仍有效；选择 Memory 的宿主先绑定 next 的工具、配置 Store/RecallRequest/Builder，再显式改用 GenerateWithMemory(ctx,store,request,builder,next,history)。只把 Response 交回原宿主校验并 ModelReturned；失败由原宿主 Abort/Cancel。禁止把合成背景写回 Run、把压缩 View 充作完整历史，或假设 Agent.RunWithState/Week04Host 已接入。本日不自动组合 Window/Compressor。Day34继续更新/失效策略。

## Day34 · Memory 条件更新与失效

新增 `examples/internal/memory/update.go`、`update_test.go`。复用 Day32 的 Key/SourceRef/Entry/Store/MemoryStore、Day33 的 Recall/GenerateWithMemory；旧签名、Put 无条件替换语义、读取来源校验和根 module 均保持不变。新增可选 `ConditionalStore` 嵌入 Store，MemoryStore 实现之；宿主应按可信 key 先 Get 并保留观察值，再明确选择维护操作。

- `ReplaceIfCurrent(ctx, expected, replacement Entry) (bool,error)`：两条 Entry 均合法，Key（包括 Scope）和 ConversationID 完全相等，replacement.Source.Revision 必须严格大于 expected 的来源修订。来源范围可合法变化。先检查 ctx，再验证输入；不合法返回 false/ErrInvalidEntry。不要求内容为真或来源授权。失效操作 `InvalidateIfCurrent(ctx, expected Entry) (bool,error)` 只要求 expected 合法。
- 两操作在 MemoryStore 同一锁下重新检查 ctx、比较当前记录的全部值字段（包括摘要、来源修订和范围）、原子替换或删除；缺键或不同记录返回 false/nil，无副作用；成功 true/nil。取消优先于输入错误，预取消/锁内取消不写，nil ctx 返回 ErrContextRequired。设置后不做第二次取消检查；最后采样后可能与取消同时完成。零值可用、nil 接收者不支持、使用后不可复制。结果冲突不自动重试、重建或覆盖新记录。
- 完整比较防止过时刷新或失效误覆盖/删除一个不同记录；相同记录被删后原样重建（ABA）仍可能通过。来源修订绝非存储 generation、CAS token、租约或 fencing。旧 Put 仍可无条件写入（也可写旧 revision）；调用者须统一选择维护策略，不做全局单调、永久删除、TTL 或多进程保证。
- Day33 Recall 原语义不变：失效后缺键为 miss，替换后旧 ExpectedSource 返回 ErrRecallEntry，新来源可命中；不会撤回已生成的模型输入，亦不修改 Run/State/Checkpoint/已发生工具副作用。记忆维护是显式宿主操作，不自动接入 Agent.RunWithState、Week04Host 或生命周期画布执行路径。
- 练习目标 internal/memory/update.go，支持复用 Day32/33 及 Day29–31/model，参考和测试同根 module；验证包含替换、精确比较、范围、作用域、非法输入、取消和竞争；隔离原样测试与兼容参考见 day34/verification.json。
