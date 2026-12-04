# 03 · Learning System V2 Plan

**Project B｜Agent Runtime Architecture Engineering**

版本：Greenfield 课程设计提案 / 2026-12-04  
依赖：Document 02 的 R0–R7 架构演进；正式课件须等待相应真实基线验收。

> 课程不再以“今天把某个接口写出来、测试通过”为目标，而以学习者能从工程问题推导设计、解释完整运行机制、分析故障并迁移知识为核心。Go 代码是验证心智模型的一种实验，不是教材正文的替代品。

## 1. 学习者与设计目标

Linko 已有 Go/C++、后端/微服务、分布式系统和常用中间件经验；不需要从 HTTP、goroutine、接口语法等重新入门。最值得建立的是模型行为与软件控制之间的边界、一次 Agent Run 如何跨越不同子系统、何时会因为真实工程约束演进架构。

学习障碍：连续密集抽象理论难以阅读和保持；短术语卡片同样不能建立机制理解。本课程采用**可分段但连续的叙事、一个跨越全课程的真实工程场景、逐步运行图、可操作实验、口述复盘与故障推演**。不要求固定阅读时长；核心解释不能被缩成接口签名或列表。允许把一天拆成两次阅读；不强制每日写代码。

完成课程后的能力：

| 能力 | 可观察的学习结果 |
|---|---|
| 原理 | 不看源码解释 LLM 如何建议工具，Runtime 怎样执行、回填、再次决策 |
| 架构 | 画出系统上下文、组件职责、依赖、状态所有权和控制流，说明为什么采用显式 driver |
| 分析 | 根据一个 trace、checkpoint 和工具 receipt 推断发生过什么及可能未知事实 |
| 设计 | 在需求变化下比较同步 loop、state-driven、graph/workflow、持久化、策略组合等方案 |
| 实践 | 用 Go 实现或改造一个最小能力，写故障/属性/集成验证证明正确性 |
| 迁移 | 阅读 Eino 等真实项目，找相同问题和不同取舍；把安全、恢复、并发与观测迁移实际服务 |

非目标：背完 API；照着逐文件复刻框架；训练/微调模型；在 56 次学习中实现完整企业 Agent 平台。

## 2. 独立知识体系：由问题和依赖决定，而非旧课件日序

课程定义稳定知识 ID，支持跨课复习及迁移。以下地图来自领域问题与 R0–R7 设计，不复用历史页面章节、模板、卡片、CSS、知识组织或逐篇日序。

~~~mermaid
flowchart TD
  K0["K0 Agent 与 LLM 边界"] --> K1["K1 Loop / termination / message protocol"]
  K1 --> K2["K2 Model adapter / usage"]
  K1 --> K3["K3 Tool definition / registry / executor / security"]
  K3 --> K4["K4 MCP protocol / adapter"]
  K1 --> K5["K5 State / ownership / workflow"]
  K3 --> K5
  K5 --> K6["K6 Interrupt / HITL / approval"]
  K5 --> K7["K7 Checkpoint / recovery / replay / evidence"]
  K6 --> K7
  K1 --> K8["K8 Context / budget / window / compression"]
  K8 --> K9["K9 Memory / retrieval / provenance / update"]
  K7 --> K10["K10 Scheduling / concurrency / isolation"]
  K9 --> K10
  K5 --> K11["K11 Observability"]
  K10 --> K11
  K11 --> K12["K12 Evaluation / reliability"]
  K3 --> K13["K13 Security / deployment"]
  K7 --> K13
  K12 --> K13
  K13 --> K14["K14 Integrated design"]
~~~

| 知识域 | 关键工程问题 | 验收理解 |
|---|---|---|
| K0/K1 LLM & Loop | 模型返回建议，不执行工具；如何控制输出、轮次和结束 | 能画两轮模型及工具历史，解释 stop/length |
| K2 Provider | wire DTO 与 neutral protocol 为什么独立 | 比较模型能力、错误、usage/streaming 和可替换性 |
| K3 Tools | 能力发现、schema、执行权限、策略、结果不确定 | 用恶意提案/超时场景推导规则 |
| K4 MCP | 协议能力与本地可执行工具边界 | 初始化、分页、工具 ID 与 RPC id、isError |
| K5 State/control | imperative stack 何以难恢复；谁有权推进 | 纯 reducer 单状态、per-call ledger、工作流对比 |
| K6 HITL | 人工等待不应阻塞 worker；决策绑定什么 | pause/reject/resume/stale approval |
| K7 Recovery | 快照≠保存≠执行权≠外部事实 | crash window、幂等、receipt、CAS/claim |
| K8 Context | 历史不是输入；token、bytes、count 区别 | 完整工具组、最新轮、摘要代价和信任 |
| K9 Memory | 长期数据的来源、授权、选取、失效 | scope/revision/generation 的边界 |
| K10 Scheduling/Concurrency | 多 run 的队列/租约，工具并行的归并 | 背压、公平、取消、隔离、fencing |
| K11 Observability | 从事件观察因果，不把日志当事实 | trace、metrics、敏感数据与高基数 |
| K12 Evaluation/Reliability | 任务质量、系统可靠性、回归风险 | fixture、成功指标、重试放大、SLO |
| K13 Security/Deployment | untrusted context、tool auth、sandbox、运维版本 | 威胁模型、版本兼容、状态迁移、drain |
| K14 综合 | 把所有模块组合为可维护 Agent service | 独立设计/故障演习/取舍陈述 |

## 3. 核心学习场景：一个持续演进的 Agent 服务

全课程使用“内部文档助理与发布工作流”作为讲解锚点。不是现有仓库中的业务代码重命名，而是以具体输入输出定义案例；实现时使用现有知识工具的可复用行为。

场景：用户要求找《Agent 安全规范》，汇总差异；若满足条件，可在人工审核后发布修订摘要。运行要求：

- 只读搜索和文档读取通过本地工具；另有 MCP 远端知识服务。
- 写操作 publish 需要权限与审批；远端写结果可能丢失；以操作 ID 读取 receipt。
- 对话较长，保留最近用户轮次与完整工具组，旧文本可摘要；有带来源/租户的历史记忆。
- 后续多个请求进入队列，受限的 worker 并发执行，证据/trace 支持排错。

演进从“模型仅返回回答”到“模型建议读取→Runtime 执行→再次模型”；然后加入 write/approval、重启、预算、memory、多请求和部署。每次新增约束都应使旧方案的某个失败可复现。讲义用同一示例请求解释历史如何演化；使用固定 Mock 保证可重复，另外注明真实 Provider/网络的差异，不混用。

## 4. 学习结构：可弹性的 56 个单元，而非必须连续 56 个自然日

保留 56 作为规划的教材规模上限与节奏参考，有利持续学习，但定义为 **56 个唯一 V2-Lxx 单元**，不是旧课时一一映射。按 8 个能力阶段，每阶段 6 个新知识/机制单元 + 1 个整合，既可按日发布，也能按实际复杂度拆分阅读；复盘可跨天。阶段并非必须机械按周，关键是先修和掌握验收。

3 层结构：

1. **能力路线**：R0–R7，每次演进解决一种系统工程约束。
2. **每天一个工程问题**：明确该问题所属知识 ID、基线、真实可运行事实、下一依赖。避免“一节课一个文件/接口”。
3. **每阶段整合**：复现累积架构、故障、跨模块设计和口述。代码增量不是强制任务。

迁移不重置进度，见第 9 章。下面的 56 单元是提案；没有创建新的正式课件和编号发布记录，先待用户审查。每单元默认以前单元和所列域为依赖，阶段复盘验收后进入下一阶段；已有掌握证据可替代。每行包含基线、目标、验证/实践和知识联动。

### Stage 0｜R0 Minimal：从模型调用到受控 Agent

| 单元 | 核心问题 / 目标（知识域） | 验证场景与后续关联 |
|---|---|---|
| L01 | LLM / agent / runtime 分工；模型不是执行者（K0） | 区分 user→provider、host→runtime；口述无工具请求 |
| L02 | Message 与角色协议，历史为什么是结构而非拼接字符串（K1） | 对照三种历史；预测模型请求与安全边界 |
| L03 | Agent Loop：模型输出、结束判断、迭代（K1） | 手推 2 次响应；比较单次调用、loop、工作流 |
| L04 | Model request/response/adapter：wire 与中立类型（K2） | HTTP fixture，解析 role 与 finish reason |
| L05 | 停止、超时、轮次和用量（K1/K2） | stop/length/max step/取消 4 路，计量已发生调用 |
| L06 | 确定性 Mock、契约验证 vs 真实模型（K2） | 改脚本响应，验证 nil/非法 role/错误链 |
| L07 | R0 综合：正常/失败路径、解释控制权（K0–K2） | 不看代码口述全链，设计“多轮还没结束”新约束 |

### Stage 1｜R1 Tool-capable：执行外部动作

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L08 | Tool calling：模型 proposal、CallID 与 result association（K3） | assistant→tool→assistant，给结果错 ID |
| L09 | Registry、definition/schema、可见性 vs 执行范围（K3） | 两工具/同名/隐藏工具；明确 schema 不授权 |
| L10 | Executor 全批预检；业务失败 vs protocol error（K3） | 两工具，第二个未知或重复，证明零 effects |
| L11 | 权限、安全错误、timeout/retry/结果字节（K3） | 隐藏写提案、deny、只读 retry、超时；计数实际 I/O |
| L12 | MCP Client session：initialize、list、call、协议错误（K4） | RPC id 与模型 ID、分页失败、连接丢失 |
| L13 | MCP Tool Adapter：命名空间、metadata、权限（K3/K4） | 同一 Executor 执行 local+remote；isError vs transport |
| L14 | R1 综合：借 Eino ToolsNode 对照执行与安全（K2–K4） | 拉完整 transcript、多故障矩阵、设计新远程工具 |

### Stage 2｜R2 State-driven：状态、控制与执行证据

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L15 | 为什么实际 loop 的局部变量难表达恢复位置（K5） | 对照 imperative 与 phase graph；标出 I/O 边界 |
| L16 | 权威 RunState、纯 event reducer、不变量（K5） | 选择 event，观测合法/非法 transition、无 I/O |
| L17 | Driver 与显式动作，唯一执行入口（K1/K5） | 同一代码从 Ready 到 ModelRunning/ToolsPending |
| L18 | Caller/CallKey/Attempt/Result；部分工具结果（K3/K5） | 第一个返回，第二个丢失，第三个 blocked |
| L19 | 并发观察、单写者、快照深拷贝、revision（K5） | 改快照/传迟到结果，证明权威 state 不变 |
| L20 | 终态与错误/未知状态的传播（K3/K5） | cancelled≠rollback，unknown hold，失败分类 |
| L21 | R2 综合：State-driven vs graph/imperative（K1–K5） | 把旧循环手工推导成 transitions；画异常流程 |

### Stage 3｜R3 Interruptible：人工决策与控制

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L22 | Interrupt / pause / cancellation 为什么不同（K6） | 暂停后释放 driver，取消后终态不可复活 |
| L23 | Approval 与 authorization 分离、请求绑定（K3/K6） | 相同请求不同 actor；approval 不等于 permission |
| L24 | Decision first-writer、resume 命令和重新鉴权（K6） | approve/reject/重复/过期；权限撤销零写入 |
| L25 | 可序列化状态与版本；序列化不等于保存（K5/K6/K7） | encode/decode、schema mismatch、修改快照 |
| L26 | In-memory store、CAS 与 owner 的区别（K7） | 两 resume 请求竞争；拒绝 stale version |
| L27 | HITL 真实框架阅读：OpenAI SDK 与 LangGraph（K6） | 固定源码符号，比较暂停点与节点重执行 |
| L28 | R3 综合：完整“审批并发布”请求（K3–K7） | 三决策路径、过期权限、人工口述；无 durable 夸称 |

### Stage 4｜R4 Recoverable：持久化与外部副作用

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L29 | Checkpoint 边界、schema、revision 与存储 ACK（K7） | Ready 与 active intent 不同；丢 ACK 后 load |
| L30 | 重启恢复与独占执行权；claim/epoch/fencing（K7） | 两个 owner epoch、拒绝 stale commit；单进程实 restart |
| L31 | Write intent 与外部副作用的 crash windows（K3/K7） | call-before-save 和 save-before-call；不知道≠没执行 |
| L32 | 幂等操作 ID、receipt/query、replay plan（K7） | known reuse/not-started/inflight unknown/有效 dedup |
| L33 | Partial batch recovery：原序回填、结果对比提交（K5/K7） | 第一工具结果仍在，第二未知；恢复不重做第一 |
| L34 | Temporal 对照：确定性 workflow 与 activity（K7） | 手推重放，不重放 LLM；版本变化推演 |
| L35 | R4 综合：kill/restart end-to-end（K3–K7） | 运行中断，后端效果次数，stale owner /未知暂停 |

### Stage 5｜R5 Context-aware：输入视图与长期记忆

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L36 | Run History vs ModelInputView，唯一 Build（K8） | 对比 2 个 view，同一历史不变，system 信任 |
| L37 | Window：完整用户轮次、工具消息组（K8/K3） | 操纵预算，禁止半个工具组及最新轮被截断 |
| L38 | Compression：旧前缀、信息丢失、摘要 IO（K8） | 长历史摘要，检查来源/成本，非法摘要路径 |
| L39 | Context budget：count/bytes/token/usage 区别（K2/K8） | 总输入含 tool schema、背景与预留输出；超限零模型 |
| L40 | Memory：store、来源、retrieval、信任与 scope（K9） | hit/miss/source mismatch/cross-tenant 拒绝 |
| L41 | Memory update/invalidate：revision vs generation、ABA（K9） | 旧写者迟到/删除重建，维护不反转 Run |
| L42 | R5 综合：恢复后构建长历史、完成全请求（K5–K9） | context + local/MCP + approval + restart + memory；设计策略选择 |

### Stage 6｜R6 Concurrent / Observable：资源、调度、失效隔离

以下需等待对应 R6 实现验收才能作为实际 Go 教学；未通过前只允许清楚标记的设计练习，不可生产伪实现。

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L43 | Run Scheduler/queue vs step Driver（K10） | 三个请求和两 worker；说明为何 scheduler 不持执行状态 |
| L44 | Bounded concurrency、fairness、backpressure（K10） | burst、priority、queue capacity，吞吐/等待权衡 |
| L45 | 并发工具、依赖、stable result order（K3/K10） | 结果逆序完成，按 call key 归并；有副作用冲突串行 |
| L46 | 取消、deadline、租约过期、resource ownership（K7/K10） | zombie worker、超时未撤回、fencing 与 unknown |
| L47 | Trace/event: run-step-call-attempt 因果（K11） | 跟踪正常+恢复路径，redaction，不将 log 当权威 |
| L48 | Metrics、限流与 resource/tenant isolation（K10/K11/K13） | 错误率、队列/成本、限流；禁止高基数 runID |
| L49 | R6 综合：高负载 + 远端故障（K7/K10/K11） | 查看 trace 和队列图、推演 backpressure 与隔离取舍 |

### Stage 7｜R7 Production-oriented：质量、可靠性与系统设计

同样以真实实现/明确设计的状态区分为前提，不提前宣称已上线能力。

| 单元 | 核心问题 / 目标 | 验证场景与后续关联 |
|---|---|---|
| L50 | Evaluation：任务正确性 vs deterministic tests（K12） | 固定输入、tool action assertions、成功率/成本指标 |
| L51 | LLM/工具评估安全、prompt injection 与 policy（K12/K13） | 恶意文档、Memory 污染、写请求/权限越级 |
| L52 | Reliability：retry amplification、circuit breaker、降级（K7/K12） | Provider 429/5xx、远端超时、总预算、恢复限速 |
| L53 | Deployment：服务拓扑、worker drain、config/schema version（K13） | 兼容与不兼容 snapshot，滚动发布与回退计划 |
| L54 | 资源隔离、secret 管理、可信 Host 与审计（K13） | 两租户，token泄露、sandbox threat model |
| L55 | 方案比较：Agent vs DAG/workflow，何时多 Agent（K5/K14） | 同任务三实现设计（Eino/LangGraph/Temporal），不要先加复杂度 |
| L56 | 综合设计答辩（K0–K14） | 无提示独立设计可恢复 Agent service，故障演练、ADR/验收 |

## 5. 每日教学单元：学习体验先于页面章节

不规定固定六章、页长、卡片数、图数量。设计一个有连续主线的阅读体验，由内容的认知任务决定布局。统一的是每个单元必须提供的学习证据，而非章节顺序。

**通用内容契约（结构化元数据，不是六章标题）：**

- unit ID、knowledge ID、prerequisite、stage/SHA、capability status（tested / simulation / proposed）、承接的工程问题、可解释目标、实际事实来源与后续依赖。
- 一段场景引导：具体 Run 输入、参与者、已有约束，揭示一个待解决问题。先让读者预测，而不是先给接口。
- 连贯讲解：机制是什么、为什么需要、内部步骤、为何选择、替代方案、如何协同、失败边界、实际应用。每段围绕一个明确问题，段与段有因果关系，术语首次出现有定义和例子。以自然写作保留完整解释。
- 一张或若干适用的图：图必须解释控制流/状态/数据及具体变化；纯装饰性图不占正文。
- 至少一个可自主判断的检查：先不展示答案，让学习者用自己的话解释、预测或画流程；提供可展开的反馈与反例。
- 按内容需要的交互实验/参考源码/实际框架对照/工程实践，标明适用性；没有必要的能力就不硬造模拟或编程任务。

### 5.1 单元类型与可变结构

| 类型 | 主阅读路径 | 交互/验收侧重 |
|---|---|---|
| 原理型 | 问题→心智模型→对比→例子→边界 | 预测、解释术语关系，短代码辅助 |
| 运行机制型 | 给输入和初态→逐步运行→状态/消息变化→异常分支 | 时间轴 step forward/back，状态表与因果 |
| 架构设计型 | 旧方案遇到约束→建立不变量→备选方案→选择→代价 | 切换 policy、对照架构图，口述设计理由 |
| 工程实践型 | 给需求和契约→自行设计→最小实现→验证 | Go TODO+测试+参考，讲明断言为何 |
| 故障研究型 | 事故现象→构建假设→查 state/receipt→排除误判→修复 | 调故障点、观察证据，禁止神奇自动恢复 |
| 综合型 | 完整场景→分模块贯穿→故障/新需求→答辩 | 不强制新代码；从记忆画图并说明取舍 |

例如 L31 的标题不必是 Checkpoint 概念。先让读者看到“发布写请求已到后端、客户端超时，重启时只剩 intent”，询问是否安全重试；再以“调用前保存”和“调用后保存”两条时间线解释为什么单靠 checkpoint 无法推出实际外部效果，最后导出 operation ID/receipt/idempotency。这样会比先解释接口更容易理解与记忆。

### 5.2 时间与阅读节奏（建议非门禁）

默认 80–120 分钟灵活学习：15 分钟场景/预测与回忆，25–35 分钟连续机制讲解，15 分钟交互/故障，15–35 分钟工程验证（可选分日），10 分钟复述与知识迁移。原理或综合单元可省去实现换成推演。阅读可中断并以细分锚点继续，不以写完代码判断是否完成知识学习。

## 6. 新课件形态与设计系统（独立设计提案）

仅设计方式，不产出 HTML、不读取/复用旧模板或 CSS。视觉与阅读目标来自学习者偏好：偏白、低饱和、灰度主导、功能色少、足够可读的对比度。低对比度背景不是低对比文字。

### 6.1 页面信息架构

建议“工程教材阅读器 + 可聚焦实验台”，而非满屏同权重卡片。

~~~text
┌─────────────────────────────────────────────────────────┐
│ ← 课程地图 · L31  工具结果未知时如何安全恢复      目录   │
├────────────┬────────────────────────────────────────────┤
│ 章节锚点    │ 标题与基线 R4 / 实现状态 / 一个工程问题      │
│ 当前位置    │                                            │
│ 依赖复习    │ 连续主讲义（适中的中文阅读宽度）    │
│             │ 叙述 → 行内小图 → 叙述 → 预测检查           │
│             │                                            │
│             │ [查看运行实验]  全宽插入/打开焦点实验台       │
│             │ 逐步时间轴、state/diff、history、观察证据    │
│             │                                            │
│             │ [参考代码 / 框架证据] 按需展开              │
│             │ 自测：先回答 → 显示反馈；继续下一单元        │
└────────────┴────────────────────────────────────────────┘
~~~

桌面：正文最大宽约 740–800px，在 17px 中文正文字号下约 43–47 个全宽汉字；整体内容区至 1280px；左侧窄导航可折叠；实验用宽幅区域，必要时独立全屏焦点视图，不与普通正文挤在同栏。移动：单列；导航弹层或折叠，实验切换步骤/状态/证据面板，禁止整页横向滚动；代码和图的局部滚动可选，关键说明始终可读。

阅读信息层级：H1 单元问题、H2 因果节点、H3 深入解释；标题不是全加粗；正文可读行高 1.65–1.8，中文字 16–18px，caption 14–15px 且对比可读；推荐 system sans-serif 中文回退，代码独立等宽。自然段间距约 12–18px，章节间距 28–40px；避免大段文字密集或每句放进 card，卡片仅用于结论、故障提示、实验状态、决策对比等独立内容。

### 6.2 新设计 token 候选（待样板可读性测试）

| 类别 | 候选值 | 用途 |
|---|---|---|
| Canvas / surface / subtle | #FAFAFA / #FFFFFF / #F3F4F5 | 偏白、阅读区及轻区分 |
| Heading / Body / Secondary | #303439 / #454B51 / #667079 | 灰度主导，可读性优先 |
| Border / divider / hover | #E2E4E7 / #E8EAEC / #EEF0F2 | 轻边界，不让卡片夺主线 |
| Link/focus | #46668A（浅色主题） | 可交互、清晰 focus outline |
| State success | #537867 / #ECF3EF | 仅通过/已确认 |
| Warning/unknown | #87633A / #FAF1E5 | 仅待核验/未知 |
| Failure | #9A5552 / #FAEEEE | 仅失败/被拒绝 |
| Architecture / focus lane | #647F9D / #EDF2F6 | 图中角色与焦点，不大面积背景色 |

最终颜色须以实际样板和 WCAG 可读性检测确认；不保证候选组合全部达到对比目标。无需绿/蓝/红给所有章节编码。状态通过文字、形状或图标同时表达，避免只依赖颜色。按钮有 primary/secondary/ghost 三种最小类型，尺寸统一（移动 tap target 建议至少 44px），可聚焦、键盘操作、禁用/加载明确。代码用语义高亮、选中行和来源链接，不默认展示整个工程。

### 6.3 图、实验、代码呈现

- 架构图先画一张全局系统地图，仅高亮本课会改变的模块；图例明确调用/依赖/数据流/规划虚线，点击或键盘选节点只展示相应源码、状态和职责。
- 时序图用逐步箭头与可变状态，图下有文字等价表述。不要把几十个对象一次性铺在画布上。
- 交互实验：前/后步、运行到完成、重置；用户可选故障/decision，不需理解复杂 UI；每步明确当前 state、history、call ledger、预算或证据。长图用 zoom/fit；不自动播放强运动，支持减少动效。
- 工程代码分层：短片段突出核心不变量（默认可见，如必要）；上下文函数、完整可编译工程、测试/参考答案按需展开。每个片段标注 tag/SHA/path/symbol、是否简化，复制/下载可离线。不存在的未来符号不可锚定为实现。
- 学习记录保留 user answer、理解等级、review date（本地浏览器记录+可导出 JSON/打印）；版本迁移需要兼容与 explicit user import，不把自动记录当已经掌握。离线针对本地文件测试；本地共享 assets 可随仓库下载，必要单页导出/内联资源。

## 7. 实验与工程实践体系

### 7.1 实验场景库（逐阶段，统一可复现）

| ID | 输入/操作 | 关键观察/正确解释 | 来源/实现阶段 |
|---|---|---|---|
| X01 | 模型返回 final/no calls、tool proposal、length | 轮次/结束原因不同，模型未执行现实动作 | R0 |
| X02 | 批中 second unknown/deny/duplicate | preflight 使全部效果为零 | R1 |
| X03 | MCP isError vs corrupt response after send | 一者有业务错误文本，一者外部结果未知 | R1/R2（未知 hold 行为 R2） |
| X04 | 第一个工具成功、第二个 timeout、第三个未开始 | ledger 部分事实 vs 完整 history；unknown/blocked | R2 |
| X05 | approve/reject/expired/权撤销 | 等待与执行分离；恢复需新授权 | R3 |
| X06 | kill at intent / after effect / after commit | 已知与未知的证据，绝不无证据重做 | R4 |
| X07 | 两 owner、旧 revision、重复 command | CAS/epoch 与外部 fencing 的不同 | R4，扩展 R6 |
| X08 | 固定 history，调整 budget | 选择完整 turn、token 估算/极限，原历史不变 | R5 |
| X09 | Memory miss、scope mismatch、generation/ABA | state/长期数据边界与策略失败 | R5 |
| X10 | 多 run、队列拥堵、乱序结果 | bounded scheduling、stable order、worker claim | R6 |
| X11 | trace + injected error、敏感 payload | 观测不泄露，审计事实与 metric 不同 | R6 |
| X12 | prompt injection、429、drain、schema 升级 | 安全、成本、恢复与发布权衡 | R7 |

实验可以有两层：教学互动 fixture（浏览器纯 JS 机制模拟）与实际 Go 集成场景。二者使用同一 scenario ID、输入、期望状态/效果计数，发布前验证一致性。明确标识模拟中简化的时间/网络/并发；不能因浏览器按钮可展示就称运行时实现。先用实际 Go golden fixture 导出状态事件，再写模拟对应图。对未实现能力采用“设计推演”标签，不伪造源码。

### 7.2 Go 实践规范

每个实践先要求学习者做设计判断：输入/输出、所有权、错误语义、测试断言。不强迫逐文件抄 reference。实践分三层：

1. **阅读与预测**：读固定 SHA 的 1–2 个符号，在运行测试前预测输出；画实际调用链。
2. **局部验证**：提供边界任务、编译 skeleton/fixture、显式测试和参考，仅修改受控 exercise 副本；红灯必须来自待实现逻辑而非编译错误，参考绿灯+race/回归。
3. **架构演进**：在阶段末由用户自行实现或选择设计，使用完整 Demo 与跨模块故障验证。Reference 基线的更新独立于 learner root。

附件（未来）：unit manifest 包含基线 SHA、契约版本、需要源文件、验证命令、expected failure class，不把旧附件复制到新课程基础。通过临时隔离工作树或可重复脚本映射目录；禁止修改 learner internal/cmd。无需每个单元独立 go.mod。旧附件仍保存。

## 8. 理解验收与间隔复习

不靠“测试通过”给知识打勾。每个单元根据类型至少选两种可判定问题，其中一道必须无代码。标准：

| 等级 | 行为 | 处理 |
|---|---|---|
| 0 未学习 | 未阅读/未自测 | 将该 ID 放入待学 |
| 1 识别 | 能选对概念但无法解释 | 补原理和反例 |
| 2 解释 | 能用自己的语言说明机制和适用条件 | 给不同输入再推演 |
| 3 迁移 | 能推演异常并给出设计取舍，解释模块关联 | 通过知识单元；进入下一依赖 |
| 4 实践 | 能独立设计或修改实现、验证并指出未覆盖 | 工程进度增强；不强制每课 4 |

具体检查：原理复述（2–4 分钟说清问题/机制）、运行过程推演（给快照，预测转移/调用数）、架构设计（画依赖/权威状态）、故障分析（用事实排除无证据重试）、新需求决策（增加审批/预算/并发等）、跨模块关系（history 与 memory/approval/恢复），以及 Go 验证（解释测试与保证）。提供答案、关键点与典型误区，但先答再展开；口述可由自己录音或与 AI 对话，不依赖实际测试完成。

间隔复习：每个掌握 ID 在 +1、+3、+7、+21 次学习机会用不同场景回忆；时间弹性，未过则降低间隔；扩展新知识前优先抽查关键前置。每阶段综合替代“每周必须添加模块”的机械要求。

独立三套状态：

- **Publication:** unit ID / approved content version / source SHA / evidence status；只依据仓库新课程 manifest。
- **Mastery:** knowledge ID / rubric / evidence / last review / next review；由学习者实际表现更新。
- **Implementation:** learner 独立进度/验证（可未做、局部、完成）；不阻塞课程发布。

复盘例：给一个带 tool result 的 transcript，要求讲为何不能把部分结果回填下一轮；把 Caller/Driver/State/Executor/Memory 画出来；再问 checkpoint 已保存但外部写 timeout 如何处理。若学习者只答“重新执行”，判定 K7 尚未掌握，回到 X06。

## 9. 历史成果迁移：保存 Day34，不重新从 L01 开始

审计确认旧轨发布至 Day34；这是发布事实，不代表所有已掌握或 learner 编码完成。历史知识覆盖仅依据实际源码和进度索引，不用旧课件编排做 design input。

| 已发布范围 | 已有知识/练习成果候选 | 新 ID 覆盖 | 可能需要补齐的迁移差距 |
|---|---|---|---|
| Day01–07 | LLM/Model、同步 loop、事件、预算 | K0–K2 / L01–07 | finish reason、模型控制与真实用量 |
| Day08–14 | registry/tools、policy、auth、MCP | K3/K4 / L08–14 | unified executor、typed Unknown、真正 tool attempt |
| Day15–21 | 观察快照、纯 state、checkpoint/CAS/replay plan | K5/K7 / L15–21, L29–34 | 合并权威状态、真实 restore/claim/receipt |
| Day22–28 | pause、decision、codec、resolve、outcome inspection | K6/K7 / L22–35 | 新 ctx、真实存储恢复与 stale authorization |
| Day29–34 | context/history/window/summary/memory/conditional update | K8/K9 / L36–42 | 统一 runtime 主调用、真实预算、generation |

迁移方案：

1. 保留所有原链接、历史正式 Day01–34 和练习，不修改旧索引；历史状态“冻结于 Day34、下一历史档为 35（不继续旧轨）”。
2. Project A R5 通过后，发布独立的 **Bridge** 导入课（不算 V2-Lxx 的正式新增知识），用新 Driver 的全链路图、结构变化和概念迁移表。用户先确认迁移位置；不要求复刷前 34 篇。
3. 三个诊断任务：B1 从 request 到模型/工具/状态；B2 approve + crash + unknown effect；B3 context budget + source memory。每题用 rubric 标记知识 ID 0–4。依据能力确定补学 ID。
4. 建议起点：若已有知识得分≥3，重点补 L15–20（新状态模型）、L29–35（可靠恢复）与 L36–42（Context/Memory 接线）；若全部验收，通过 L42 综合后进入 L43（需 R6 基线）。不能把这个建议当已验收，不自动跳过。
5. 对原已完成代码保留旧 commit/历史引用，新习题明确差异；learner 可选择迁移自己代码，不自动改。记录迁移 mapping(version, legacy topics, V2 knowledge ID, actual mastery result)。自动化从明确的下一新 unit 或教材未发布 ID 开始，而不是按暂停自然日数扣掉课时。

教材发布优先级可先制作桥接与当前缺口附近单元（例如 L31/L36），再补 L01–14 教材；教材逻辑依赖要完整，可发布必要前置；新课程全量 56 个单元不意味着学习者必须全部重学。

## 10. 新课程实施路线（待 Project A）

建议独立路径与单一事实源，文件名可在用户审查后调整：

~~~text
docs/course-v2/
  index.html                 # 未来创建，新课程独立入口
  KNOWLEDGE-MAP.md           # 稳定 ID、依赖、学习目标、stage
  CURRICULUM.md              # L01-L56 + bridge
  TEACHING-GUIDE.md           # 叙事/证据/单元类型/验收
  DESIGN.md                   # 新阅读器与实验台 token/布局/可达性
  units/                      # v2-l01.html ... v2-l56.html
  labs/                       # offline experiment assets/fixtures
  exercises/                  # isolated practice and manifests
  sources/                    # stage/SHA/symbol/reference evidence
  migration/                  # legacy Day34 freeze, mapping, bridge diagnostics
  manifests/units.json        # publication + capabilities + verification
  reviews/                    # actual test / teaching acceptance records
  automation.md               # future prompt after approved samples
~~~

旧 docs/learning 不改、不复用模板/资源；新入口初期独立，用户认可后单独批准新增首页入口（不改旧页面）。所有 new design 草案以上述新需求推导，而不是继承历史样板。

| 阶段 | 交付/依赖 | 验收 |
|---|---|---|
| B0 | A 设计批准后锁定知识 ID、R0–R7 mapping、Bridge 概念，细化单元 goals | 依赖 DAG 可解析，无矛盾，无旧课件作为设计依据 |
| B1 | R0–R5 passed；新写 TEACHING-GUIDE、DESIGN 和内容 manifest/schema | 连续阅读主线、独立证据标签、无固定模板强绑 |
| B2 | 三个样板：概念/机制（L16）、故障（L31）、数据/context（L36 或 L39），全新设计 | 学习者可以复述原理/机制；同场景 Go 与实验一致；桌面/移动/离线 |
| B3 | 用户样板确认；完成 Bridge 及诊断迁移，确认下一单元 | 未重置已完成学习；三种进度独立；明确 next ID |
| B4 | 生成剩余单元，优先依赖和迁移差距；R6+R7 实现作为对应内容 gate | 实际 SHA/contract + teaching checklist + integration evidence |
| B5 | 新任务提示词审核；重启前预演一次 manual release，复核防重防漏 | A/B gate 同时达标，学习者确认，才可独立恢复 automation |

## 11. 内容生产与质量门禁（未来任务设计，不修改现任务）

每次发布严格读新 ARCHITECTURE、CONTRACTS、EVOLUTION、ADR、KNOWLEDGE-MAP、CURRICULUM、TEACHING-GUIDE、DESIGN、新 manifest、对应 stage 源码/测试、真实框架固定版本/文档。旧 HTML/模板/设计规范禁止作事实或风格依据。输入一旦有冲突（例如目标设计与当前实现差异），标明 planned 与 implemented，缺阶段验收时暂停生成实际教学。

生产流水线：同步 latest main → 确认新 manifest next ID 与已验收 source SHA → 选择单元的核心工程问题、关键先修及实验证据 → 先写自然讲义（确保读者不读代码也理解） → 独立核对解释和框架事实/版本 → 实验由真实 fixture 生成/验证、必要时写 Go 实践 → 新设计渲染 → 内容与架构审查/静态与真实浏览器离线和移动测试 → 更新新索引与单一发布记录 → 安全提交并回读。不得并行生成不同核心 Runtime，日更不是实现架构改动的授权。

发布审查关键问题：

- 一个具体问题是否被完整推导？能否讲清为何选择而不是罗列名词？
- 图与 prose 是否对应真实源码路径、符号、stage/SHA？哪些是设计推演？
- 互动是否揭示机制，故障是否可信，可预测/复位？是否保留文本替代？
- 读者不写代码能否先掌握？理解题是否有可判定反馈并关联知识 ID？
- practice fixture 是否可复现？普通/race/参考基线是否有实际证据与未验证说明？
- 是否支持手机/键盘/离线、代码复制/下载？发布 SHA 与 manifest/新首页链接是否一致？

部署和自动化恢复条件、风险回退见 Document 04。本阶段只有设计，没有生成任何正式课件、旧设计文件或修改任务提示词。
