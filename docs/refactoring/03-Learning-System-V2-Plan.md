# 03 · Learning System V2 Plan

**Project B｜Agent Runtime Architecture Engineering**

版本：每日增量学习设计 / 2026-12-06

依赖：Document 02 的目标架构与核心契约；实际工程、发布和授权状态统一见根 [STATUS](../../STATUS.md)。课程可基于已验收日增量制作，不必等待整个阶段，但不得把候选能力写成已测试实现。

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

非目标：背完 API；照着逐文件复刻框架；训练/微调模型；在固定课时中实现完整企业 Agent 平台。

## 2. 独立知识体系：由问题和依赖决定，而非旧课件日序

课程定义稳定知识 ID，支持跨课复习及迁移。以下地图来自领域问题与 R0–R7 设计，不复用历史页面章节、模板、卡片、CSS、知识组织、原日序、旧代码实现或旧 API；历史审计不是新课程的设计来源。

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
| K13 Security/Deployment（安全贯穿各阶段） | untrusted context、tool auth、sandbox、运维版本 | 威胁模型、版本兼容、状态迁移、drain |
| K14 综合 | 把所有模块组合为可维护 Agent service | 独立设计/故障演习/取舍陈述 |

## 3. 核心学习场景：一个持续演进的 Agent 服务

全课程使用“内部文档助理与发布工作流”作为讲解锚点。不是现有仓库中的业务代码重命名，而是以具体输入输出定义案例；实现时按新场景独立定义文档领域工具及测试，不复用旧知识工具源码。

场景：用户要求找《Agent 安全规范》，汇总差异；若满足条件，可在人工审核后发布修订摘要。运行要求：

- 只读搜索和文档读取通过本地工具；另有 MCP 远端知识服务。
- 写操作 publish 需要权限与审批；远端写结果可能丢失；以操作 ID 读取 receipt。
- 对话较长，保留最近用户轮次与完整工具组，旧文本可摘要；有带来源/租户的历史记忆。
- 后续多个请求进入队列，受限的 worker 并发执行，证据/trace 支持排错。

R0 即实现“模型建议读取→Runtime 执行固定只读工具→再次模型”，并对比直接回答；然后加入 write/approval、重启、预算、memory、多请求和部署。每次新增约束都应使旧方案的某个失败可复现。讲义用同一示例请求解释历史如何演化；使用固定 Mock 保证可重复，另外注明真实 Provider/网络的差异，不混用。

## 4. 弹性知识路径与滚动交付

能力依赖（K0–K14）不变，课时由工程问题、认知负荷和验证深度推导，不维持 56 单元或每阶段七节。L01 已使用首个正式编号；后续按已验收日增量和主题簇分配连续 Lxx，已发布 ID 不重编号。正式发布、个人理解和个人实践三进度独立，当前发布事实只读 STATUS 与 manifest。

| 基线 | 候选学习主题（不是固定单元数） | 先修/综合 |
|---|---|---|
| R0 | L01 模型与工具闭环、L02 消息/调用关联、L03 Driver、L04 边界、L05 确定性测试、L06 综合 | K0/K1/K2/K3 入门；详细规格见 [R0](../architecture/stages/R0.md) |
| R1a | 模型工具定义/Registry；schema 与身份、整批预检、结果分类、权限/重试 | K3；恶意提案零效果、多工具有序关联 |
| R1b | Model provider wire/usage、MCP session/discovery/调用、未知结果和协议边界 | K2/K4；同一 Executor 本地/远端对比、Eino |
| R2 | 控制栈困境、state/reducer、唯一 Driver、call/attempt、部分结果、快照、异常与不变量 | K5；imperative vs graph 对比，unknown 停止 |
| R3 | 中断与等待、授权与审批、决策绑定、resume/撤权/取消、内存存取与版本 | K6/K7；OpenAI Agents/LangGraph 对照，审批发布综合 |
| R4a | 序列化 vs durability、事务与 ACK、稳定 checkpoint、真实重启和 schema | K7；先无不确定写恢复 |
| R4b | 意图、外部副作用 crash window、operation ID、receipt、幂等、partial batch、replay | K7/K3；Temporal 对照，未知不重发 |
| R4c | 单活接管、CAS/epoch、stale owner、external fencing 的边界、恢复综合 | K7；旧 owner 可能活着的失败推演 |
| R5a | 原始历史 vs 输入 view、完整轮与工具组、预算、压缩/summary I/O、注入边界 | K8；Context 独立综合 |
| R5b | 来源、scope、检索/miss/failure、TTL、更新/失效、generation/ABA、维护报告 | K9；Memory 单独综合，和恢复/Context 联动 |
| R6 | Scheduler 与 Driver、队列与公平、并行归并、租约、资源隔离、trace/metric 与 redaction | K10/K11；压力/故障综合 |
| R7 | 任务评价、policy 回归、重试放大、降级、部署/schema/drain、综合威胁模型、系统设计答辩 | K12–K14；综合故障与取舍 |

R4、R5 可按独立子里程碑发布对应课程，不依赖剩余子里程碑；任一阶段内的已验收日增量也可先形成对应单元。每簇综合按需要安排，纯理论/复盘单元可以没有代码变更，但须使用已批准设计或固定历史证据并明确 simulation/proposed，不得伪装 tested 实现。安全贯穿：R0 只读白名单、R1 权限和不可信工具协议、R2 事实不可信、R3 撤权、R4 副作用与所有权、R5 prompt injection/来源隔离、R6 资源/secret、R7 综合防御/评估。学习复盘跨阶段复现相同文档助理场景；课程制作不得追赶尚未验收的工程增量。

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

例如 R4b 的标题不必是 Checkpoint 概念。先让读者看到“发布写请求已到后端、客户端超时，重启时只剩 intent”，询问是否安全重试；再以“调用前保存”和“调用后保存”两条时间线解释为什么单靠 checkpoint 无法推出实际外部效果，最后导出 operation ID/receipt/idempotency。这样会比先解释接口更容易理解与记忆。

### 5.2 时间与阅读节奏（建议非门禁）

默认 80–120 分钟灵活学习：15 分钟场景/预测与回忆，25–35 分钟连续机制讲解，15 分钟交互/故障，15–35 分钟工程验证（可选分日），10 分钟复述与知识迁移。原理或综合单元可省去实现换成推演。阅读可中断并以细分锚点继续，不以写完代码判断是否完成知识学习。

## 6. 课件形态与首样板规格

视觉、排版、布局、控件、功能色、焦点/折叠及移动端测试唯一规范为根 [DESIGN.md](../../DESIGN.md)。本文件不维护第二套 token、尺寸、模板或 DESIGN；主讲义、工程设计与运行逻辑默认展开，自然正文中穿插小图和预测题；具体源码、伪代码、附件与答案默认折叠。图示使用阶段实际拓扑，不把未来组件画成已实现。全局知识地图由本文件管理 K ID，当前核心及依赖按 DESIGN 标示；正式统一资源待样板批准后新建。

### 首个教学样板：L01

L01 以 R0 的模型与固定只读工具闭环为起点，关联 K0/K1 和 K3 的入门边界。前置是能读 Go 接口调用和 JSON。完成后可独立画出执行过程、指出控制权与历史所有者、推导第二轮输入，并为相同问题选择单次模型调用、固定工作流或 Runtime。

样板使用固定 Gate A SHA，覆盖 R0-X01A/B、R0-X02、R0-X03。知识图复用本计划的 K ID，只展示当前直接相关节点与解释依赖所需的少量未来阶段。样板状态及核验见 [L01 记录](../samples/l01/REVIEW.md)。写作、源码分层、实验契约与读者确认见 [教学规范](../../TEACHING-GUIDE.md)，视觉与交互见 [DESIGN.md](../../DESIGN.md)。

## 7. 实验与工程实践体系

### 7.1 实验场景库（逐阶段，统一可复现）

| ID | 输入/操作 | 关键观察/正确解释 | 来源/实现阶段 |
|---|---|---|---|
| R0-X01–07 | 固定文档读取、direct final、非法提案、预算、取消、隔离、CLI | 实际 2/1 与 1/0 调用计数、完整消息、零额外 I/O | R0（详见 R0 spec） |
| X02 | 批中 second unknown/deny/duplicate | preflight 使全部效果为零 | R1 |
| X03 | MCP isError vs corrupt response after send | 一者有业务错误文本，一者外部结果未知 | R1/R2（未知 hold 行为 R2） |
| X04 | 第一个工具成功、第二个 timeout、第三个未开始 | ledger 部分事实 vs 完整 history；unknown/blocked | R2 |
| X05 | approve/reject/expired/权撤销 | 等待与执行分离；恢复需新授权 | R3 |
| X06 | kill at intent / after effect / after commit | 已知与未知的证据，绝不无证据重做 | R4b |
| X07 | 两 owner、旧 revision、重复 command | CAS/epoch 与外部 fencing 的不同 | R4c，扩展 R6 |
| X08 | 固定 history，调整 budget | 选择完整 turn、token 估算/极限，原历史不变 | R5a |
| X09 | Memory miss、scope mismatch、generation/ABA | state/长期数据边界与策略失败 | R5b |
| X10 | 多 run、队列拥堵、乱序结果 | bounded scheduling、stable order、worker claim | R6 |
| X11 | trace + injected error、敏感 payload | 观测不泄露，审计事实与 metric 不同 | R6 |
| X12 | prompt injection、429、drain、schema 升级 | 安全、成本、恢复与发布权衡 | R7 |

实验可以有两层：教学互动 fixture（浏览器纯 JS 机制模拟）与实际 Go 集成场景。二者使用同一 scenario ID、输入、期望状态/效果计数，发布前验证一致性。明确标识模拟中简化的时间/网络/并发；不能因浏览器按钮可展示就称运行时实现。**宣称 tested 行为的实验**先用实际 Go golden fixture 导出状态事件，再写模拟对应图；纯设计推演使用已批准设计中的输入和状态转换，明确没有 Go fixture，不得标为 tested。对未实现能力采用“设计推演”标签，不伪造源码。

### 7.2 Go 实践规范

每个实践先要求学习者做设计判断：输入/输出、所有权、错误语义、测试断言。不强迫逐文件抄 reference。实践分三层：

1. **阅读与预测**：读固定 SHA 的 1–2 个符号，在运行测试前预测输出；画实际调用链。
2. **局部验证**：提供边界任务、编译 skeleton/fixture、显式测试和参考，仅修改受控 exercise 副本；红灯必须来自待实现逻辑而非编译错误，参考绿灯+race/回归。
3. **架构演进**：在阶段末由用户自行实现或选择设计，使用完整 Demo 与跨模块故障验证。Reference 基线的更新独立于学习者的个人分支或工作区。

附件（未来）：unit manifest 包含基线 SHA、契约版本、需要源文件、验证命令、expected failure class，不把旧附件复制到新课程基础。通过从已验收阶段 SHA 建立独立练习工作树、个人分支或可复现隔离脚本完成；禁止自动化修改学习者私有代码。main 只承载一套标准 Go Runtime，按阶段演进，不为每日另建模块或恢复旧 examples。旧附件只在归档中保存。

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
- **Implementation:** 学习者个人工作区内的独立进度/验证（可未做、局部、完成）；不阻塞课程发布。

复盘例：给一个带 tool result 的 transcript，要求讲为何不能把部分结果回填下一轮；把 Caller/Driver/State/Executor/Memory 画出来；再问 checkpoint 已保存但外部写 timeout 如何处理。若学习者只答“重新执行”，判定 K7 尚未掌握，回到 X06。

## 9. 发布、学习和实践进度

新课程与历史 Day01–34 不做迁移对应，不承接旧编号、发布日历或代码实现。历史课程及学习者/参考代码均已归档；其完成情况只作为个人知识经历，不算作新课已发布或新 Runtime 已实现。

- **发布起点**：第一正式单元为 L01，发布状态以[单元清单](../course-v2/manifest.json)为准；后续编号随阶段规格与学习难度确认。
- **实现历史起点**：2026-12-04 的 main 清理后没有 Go 文件、模块、参考工程和个人练习；R0 随后从新的最小模块/协议/Driver、脚本模型、固定本地文档工具及测试建立。该历史叙述不代表当前完成度，当前实现与固定 SHA 只读 STATUS。
- **学习起点**：先学习 L01 对新 Runtime 的整体心智模型、源码规范与验证方式；已有背景可以减少重复阅读深度，但不能仅因旧 Day34 跳过新知识依赖和正式发布顺序。
- 在新课程入口可提供一次**非计分的入门诊断**：模型/工具边界、状态/副作用、Context/Memory 三组问题。它只决定讲解深度与个人复习分支，不生成旧→新课号映射，不把旧实现复制回新仓库。
- 实践应重新设计新问题并在独立个人分支/worktree 完成；不会自动导入历史代码。个人掌握、代码完成与发布状态分别记录，新课发布节奏不因旧任务 COUNT 或自然日推移而跳过单元。

两份历史备份：完整旧课件与代码在 archive/legacy-course-day34-2026-12-04；第一次清理后（仍保留两套代码与原规划）的状态在 archive/pre-greenfield-reset-2026-12-04。新课程的不变量、教学单元与工程验证全部从新需求独立推导。

## 10. 课程实施与质量门禁

按 [Roadmap](04-Refactoring-Roadmap.md) 执行“日增量证据→单元验收/独立发布→阶段 Gate A/B”。已验收日增量可以先制作对应单元，不必等待整个阶段；阶段 Gate A/B 仍综合检查全部能力与课程。L01 的样板、人工首发和 Gate B 是固定历史证据，见 [Gate B 与首发记录](../course-v2/R0-Gate-B.md)，当前发布状态只读 STATUS 与 manifest。

在 `docs/course-v2/` 维护已发布单元、入口、manifest、可复现凭证、必要本地共享资源及验证记录。知识地图/课程路线以本文为源，视觉以根 DESIGN 为源，实际 unit manifest 只管理已批准单元 ID、顺序、阶段/增量、完整 SHA、证据、版本和发布状态，不另建冲突计划。无课件不创建空资源目录。

每次生产：读取最新 main、STATUS 与 manifest → 核验增量/阶段 SHA、授权、契约和可写路径 → 选择单元问题与先修 → 写连续讲义 → 核对事实/参考版本 → 比对实验与 Go 或设计证据 → 验证渲染、可访问性、离线、移动端和键盘 → 经独立发布授权更新索引/manifest/STATUS 并回读。理论/复盘单元使用设计或历史证据及无代码理解验收，不伪造 Go fixture。

验证失败、证据冲突、越权路径或基线变化时停止，不补假证据，不更改 Runtime/个人代码来迁就课件。未验收能力只能明确标为设计推演，不能作为 tested 能力发布。自动化恢复条件由 Roadmap 统一管理；实际批准前不写 Runtime、不操作个人工作区、不触发旧调度。
