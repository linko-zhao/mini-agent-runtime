# 04 · Refactoring Roadmap

**Mini Agent Runtime V2｜实施顺序、任务拆解、验收与自动化控制**

日期：2026-12-04（北京时间）｜状态：规划完成，等待用户批准；未执行源码或课件重构。

配套文档：01 Current Architecture Audit（实际事实）、02 Runtime Architecture V2 Plan（架构目标）、03 Learning System V2 Plan（独立课程目标）。本文只管理实施依赖与交付，不重复完整设计。

## 1. 总决策与边界

**先确认架构，再做代码重构；先有可运行的真实架构基线，再做正式课程。**

本轮允许的唯一外部状态修改是指定原自动化任务暂停。源码、旧课件、历史链接、根 learner、Issue 与仓库保持原样。后续任何合并、创建 tag、Issue、修改自动化 prompt、恢复任务都是独立已授权操作。当前不实施。

Project A = Runtime Architecture V2：统一执行主链路、权威状态、已学能力集成、可恢复及测试/演进基线。  
Project B = Learning System V2：知识体系、教材呈现、实验、理解验收和自动化生产；Greenfield，不参考/继承旧课件设计。

~~~mermaid
flowchart TD
  S["P0 原自动化暂停 ✓"] --> AU["实际 main 审计 ✓"]
  AU --> PL["A 目标架构/演进规划 + B Greenfield 规划 ✓"]
  PL --> HA{"用户批准 ADR 与范围"}
  HA --> A0["A0: legacy evidence/contract baseline"]
  A0 --> A1["A1: Model / Tool 边界提取"]
  A1 --> A2["A2: 单 Driver + 权威 State"]
  A2 --> A3["A3: 统一 HITL"]
  A3 --> A4["A4: durable checkpoint + recovery"]
  A2 --> A5Prep["A5: pure context/memory tests"]
  A4 --> A5["A5: Context/Memory 接入"]
  A5Prep --> A5
  A5 --> A6["A6: 收敛 demo / CI / docs / tags"]
  HA --> B0["B0: 知识地图与教学方法细化"]
  A6 --> GA{"Gate A: R0–R5 全验收"}
  B0 --> B1["B1: 新教材规范、manifest、设计系统"]
  GA --> B1
  B1 --> B2["B2: 样板与真实实验/源码"]
  B2 --> GB{"Gate B: 学习者确认"}
  GB --> B3["B3: bridge + mastery 迁移；确定 next unit"]
  B3 --> B4["B4: 新课依赖与首发验证"]
  B4 --> B5["B5: 新自动化 prompt 审核 + dry run"]
  B5 --> G{"联合恢复门禁 + 用户授权"}
  G --> Resume["独立恢复原任务或批准替换"]
  A6 -. "后续独立能力演进" .-> AR6["R6/R7: scheduler/observability/production"]
  AR6 -. "对应课前必验收" .-> B4
~~~

Project B 可以与 A 规划期同时设计知识目标和方法，但不得抢先生成真实源码、接口调用链及运行机制正式内容。如果实现修改 ADR/契约，先重新同步 EVOLUTION/课程映射再产生课件，标注变更前后的状态。

## 2. 基线快照及自动化状态（已实际操作）

| 项目 | 记录 |
|---|---|
| 截止版本 | Git main e3feaadaa0d013dc5e2785ab384a87a526ff6c8e |
| 历史正式课程 | Day01–34 连续；索引与首页 34 个正式日一致 |
| 最后成功正式发布 | Day34，2026-12-04 的手动首发（Issue #3 记录与仓库均一致） |
| 下一历史未发布 | Day35。新课程后续迁移位置需另定 |
| 任务标题 | Agent Runtime 56 天学习 |
| 原 task ID | 6adc7dad30588191b5535df7331162a4 |
| 关联仓库 | linko-zhao/mini-agent-runtime，经原 prompt 与环境名核对 |
| 原状态 → 当前 | active / is_enabled=true → paused / is_enabled=false |
| 暂停时间 | 2026-12-04 15:09:11 北京时间（工具更新时刻） |
| 原时区、时间 | Asia/Shanghai，每日 03:00 |
| 原计划 | DTSTART 20261206T030000，FREQ=DAILY;COUNT=23 |
| 原下次计划时间 | 2026-12-06 03:00（保留 schedule，不代表暂停期间会执行） |
| 原 last_run_time | 2026-12-03 02:55:53 北京时间；最近 run_details 没有结果证据，不推断其发布成功 |
| 核验 | 更新仅 is_enabled=false；二次查询证实 paused，task ID、prompt、schedule、时区、model、环境选择/关联环境与原记录一致 |
| 未做 | 不改 prompt/timezone/周期/进度，不删任务/历史，不触发 run_now，不恢复，不影响其他任务 |

保留原配置仅为历史及回退参考；**不允许因为原计划 DTSTART 或自然日流逝而自动跳过课程**。未来恢复可能需调整原 COUNT/起点，必须在迁移位置与用户授权明确后单独处理。本轮无任何恢复动作。

## 3. 工作包与优先级约定

P0：启动或架构门禁必需；P1：架构收敛或课程质量必要；P2：未来扩展或优化。  
工作日估算为一位工程师/AI 辅助的相对量（不是承诺，也不代表学习者每天必须完成）。每个工作包可拆小 commit。失败须报告，不得用接口占位或文档代替代码验收。

### 3.1 Project A 详细任务

| ID / 优先级 | 依赖 | 具体实施与交付物 | 验收 / 回退 |
|---|---|---|---|
| A00 P0 | 用户确认 | 冻结审计 SHA，核对最新 main 并形成差异说明；确认 #1/#10 与新方向关系 | 不自行关闭旧 Issue；新 work branch，不改 main |
| A01 P0 | A00 | 运行 Go 1.22.2+CGO/编译器的 Linux CI 基线、普通/race/vet、6 demo、测试矩阵；记录环境和 SHA | 若 CI 失败定位，不将错误归咎新架构；在变更前解决或记录阻塞 |
| A02 P0 | A00/A01 | ADR-A01–06：State-driven、工具 outcome、storage、approval、context、迁移/版本；创建基线 tag（需授权） | 审查目标/实现状态，契约证据；旧 tag 可复现 |
| A11 P0 | A02 | 收敛 Message/ToolCall clone/validate，Model.Request + adapter 迁移，旧 Model/ToolBinder 窄适配 | Provider wire fixture、finish/usage/cancel、role/ID；仍能原 Demo；逐提交 revert |
| A12 P0 | A11 | 从 Agent 抽取独立 Tool Executor；Registry.Spec、Invokable 与旧接口迁移，新 typed Outcome | preflight zero IO、policy、MCP error classification；保留旧调用 adapter |
| A13 P0 | A12 | MCP 协议与 testkit 分离、Adapter 输出证据分类；R1 tag/tests | 固定 2025-06-18、错误类型/ID/分页验证；不引入新 SDK 依赖 |
| A21 P0 | A11/A12 | 合并 agent.runRecord 与 runstate.State 的优点，定义 canonical State/CallRecord/Attempt、Reduce | 转移表、revision、invalid event 不变、partial call、clone；禁止两套 owner |
| A22 P0 | A21 | 将 Agent.Run/RunWithState 的唯一真实控制流迁到 Driver；所有旧入口暂委托新 Driver | 单 Generate、bounded loop；旧输出/失败回归，再删除旧 for loop |
| A23 P0 | A22 | 把 per-attempt 已知/未知/blocked 结果真正提交；history 按完整组一次追加；引入 Unknown hold | 两工具部分失败、超时/损坏答复、普通 tool error 区分；R2 tag |
| A31 P0 | A23 | Interrupt/Approval 合并 State，resume 命令与 request digest、actor、revision/policy 绑定；内存 RunStore | approve/reject/double/policy changed/cancel，停等不占 Worker；R3 tag |
| A41 P0 | A31 | 偏移生命周期包，确定 durable 本地事务 store 与 schema/config 版本，实现 checkpoint/intent/commit receipt | 实际持久数据重开，atomic state+ledger，模拟 dropped ACK；依赖/兼容 ADR |
| A42 P0 | A41 | Run ownership Claim/CAS/epoch，Resume 新 ctx，通过 same Driver 继续；stale command/claim/终态 | 双 resume 仅一 owner；重启真实测试，非 gob 模拟；暂不宣称多 worker 服务 |
| A43 P0 | A42 | Recovery plan 与 per-call evidence 接入；verified receipt/reuse/hold/qualified invoke，不确定绝不盲重发 | process kill after intent/effect/commit；写效果计数；R4 gate/tag |
| A51 P1 | A21（可与 A31–43 独立测试），接入依赖 A43 | 将 Builder/Window/Compressor 合成唯一 Build API；统一 schema+system+turn+budget；辅助摘要独立计量 | history 不变，完整组，size/token 单位、latest turn mandatory、超限零主模型 |
| A52 P1 | A51/A43 | Memory Recall、来源/scope、entry generation/conditional update；将 compressed summary 工程维护接入 | hit/miss/error、cross scope、source/ABA、后提交维护失败不反转 Run |
| A53 P0 | A51/A52 | 在 Driver 的唯一模型动作前 Build，后 commit accepted response；完整组合 local/MCP/approval/resume/context/memory | R5 E2E + 真实 restart；旧独立 Generate wrappers 退出实际入口 |
| A61 P1 | A53 | 删除/迁移 week02/03/04 host、旧 facade/重复契约；集中唯一 host & demo；专项协议示例薄入口 | 所有旧有用安全断言迁移，不抛弃覆盖；旧 tag 保留旧行为 |
| A62 P0 | A61 | ARCHITECTURE、CONTRACTS、EVOLUTION、ADR、阶段 tag/manifest、Go AST/import tests、演示证据 | source SHA/symbol 与文档一致；go test + race + vet；learner/old pages diff 检查 |
| A63 P0 | A62 | Project A acceptance report，所有未实现能力清单与 rollback plan | 用户审查；通过 Gate A，不自动启动 Project B 实施外动作 |

阶段工期相对估计：A0 1–2 天；A1 2–4 天；A2 4–7 天；A3 2–4 天；A4 5–10 天（外部效果安全为最大风险）；A5 3–6 天；A6 2–4 天。不要把日历压力变成越过安全门禁的理由。R6/R7 为后续单独实施，未纳入这批估算。

### 3.2 A 的阶段交付和逐步兼容

| Milestone | 交付基线 | 是否能够运行 | 何时删除旧入口 |
|---|---|---|---|
| M0 | 冻结旧 SHA；A01/02 | 原 6 demo | 不删除；保存 tag |
| M1 | R0/R1 语义复现 + Model/Tool adapter | 原实际 loop 委托新边界 | 旧 API 可薄适配，不能新增业务逻辑 |
| M2 | R2 单 Driver + State | 正常工具往返，partial/unknown | 所有入口切往 Driver 后移除旧循环，旧 Snapshot 只投影 |
| M3 | R3 内存可暂停恢复 | 同一 Runtime approve/reject | PauseGate 私有权威副状态结束 |
| M4 | R4 持久恢复，实际进程重启 | 稳定边界 + unknown hold；receipt 复用 | 只读 ReviewWeek03/注入 Week04 宿主变专项测试 |
| M5 | R5 Context/Memory + 全链路 | 完整场景离线、故障路径、基线验证 | 删除 Context 的主模型 Generate wrappers、长期 alias |
| GA | A62/A63 | unique runtime demo + tag reproducibility | 主分支不保留平行架构；旧 tag 继续可读 |

每批变更前 fetch main 并核对并发变更；只改 examples 下批准范围及新架构文档。根 go.mod 若需要新的 durable dependency 追加须单独设计确认，不默认为允许变更 learner 依赖；优先最小依赖。根 internal/cmd 和历史 docs/learning、DESIGN/旧模板不得改。可把未来实现通过 feature branch 小提交推进；未达到 A gate 不将新架构声称“稳定”。

### 3.3 Project B 详细任务

| ID / 优先级 | 依赖 | 交付内容 | 验收 / 回退 |
|---|---|---|---|
| B01 P0 | A02（规划同步） | 固定 K0–K14、L01–56、先修 DAG、R0–R7 映射、Bridge 诊断 | 只规划；不使用旧课件设计；Stage 变更联动地图 |
| B02 P0 | B01, Gate A | 新独立路径与 manifest schema、lesson evidence / content status、source 固定版本、发布索引 | 历史目录/URL 不改变；所有 unit ID 不与 Day 混淆 |
| B11 P1 | B02 | 新 TEACHING-GUIDE：6 类型单元、自然讲义、目标/复述/验收/实践/证据规范 | 不硬套旧章节；原理不靠代码替代 |
| B12 P1 | B02 | 独立 DESIGN，正文阅读器、导航、焦点实验台、灰度 token、键盘/移动/离线 | 对比度/字号/行宽与状态识别实际检查，不复用旧 CSS |
| B13 P1 | B02/A63 | 定义实验 fixture schema（scenario/step/phase/ledger/history/evidence）、真实 demo 事件导出 | 实验与已验证 Go fixture 一致；规划/模拟标签清晰 |
| B21 P0 | B11–B13 | 设计并制作三种样板：L16 机制、L31 故障、L36/L39 context | 主讲义、step/decision/failure、实际源码链接、理解反馈、离线/手机/键盘；不改历史 |
| B22 P0 | B21 | 学习者实际确认：可复述为何需要 state/unknown hold/input view，而不只认可样式 | 未确认则迭代新样板，不恢复任务 |
| B31 P0 | B22 | Bridge：旧 Day34 冻结、映射、B1–B3 诊断；记录 publication/maturity/learner 三进度 | 不自动 reset/skip；用户确认迁移后 next unit/所需先修 |
| B41 P1 | B31 | 生成新 course index、所需前置单元与剩余 V2 units；允许以依赖顺序优先 gap | R0–R5 pin；R6/R7 必先 corresponding baseline 或明确仅设计推演 |
| B42 P0 | B41 | 一次人工可重复发布验证：索引/manifest/页面链接/asset/源码 tag、练习与真实浏览器 | 同 unit 重跑不重复生成，失败不占发布进度 |
| B51 P0 | B42 | 审查新 automation prompt + dry-run/恢复门禁，以新 manifest 决定进度，禁止旧课件设计输入 | 保留历史记录，明确 next ID，禁止未验收代码能力混入课程 |
| B52 P0 | B51 + 用户授权 | 后续独立任务恢复或调整现有 automation（本轮不做） | 二次查询状态/时间/时区/结束条件；若失败保持 paused |

估算：B0–B1 2–4 天；B2 三种样板及教学/浏览器验证 3–5 天；B3 1–3 次学习诊断；B4 取决于迁移需补教材数量和 R6/R7 进度；B5 1–2 天。课程本身按学习机会而非自然天数，不要求重学所有已掌握内容。

## 4. 验收门禁

### 4.1 Gate A：Runtime V2 架构基线

全部必须满足（不是以文档宣称通过）：

- [ ] R0–R5 阶段固定 SHA/tag 可复现，旧 baseline 可运行；R6/R7 规划清晰而非空接口占位。
- [ ] 只有一个 Runtime Driver 真实执行主链路、一个 canonical RunState；旧 Run API 如保留也是纯 façade，无第二 loop 和重复 state writer。
- [ ] Model、Tool、MCP、Context、Memory、Checkpoint、HITL、Recovery 接在同一运行。真正的运行日志/源码符号/集成测试可追踪。
- [ ] 正常路径与故障路径：local/MCP mixed、无权限零写、部分 call、审批拒绝、已批准后撤权、timeout/invalid、unknown hold、重复/过期/冲突命令、kill/restart/receipt reuse、commit ACK 丢失、预算超限、Memory 来源/scope 与维护。
- [ ] 可验证外部副作用边界：attempt intent 与 result 独立；不可信 backend 成功/失败不能简单替代 receipt；不可证的 unknown 冻结。
- [ ] 模型输入验证完整工具组；系统提示、上下文/记忆的 trust boundary；count/bytes/token 诚实计量。
- [ ] 统一 Demo 可展示完整请求生命周期，并明确 fake/真实网络差异。
- [ ] Linux Go 目标版本普通测试、race、vet、实际重启测试与目录 gate 通过；本轮 test pass 但 race 环境缺 gcc，不能免除。
- [ ] 架构文档、源码和测试结果一致，根 learner 与历史课件 diff 为零。

### 4.2 Gate B：课程体系与样板

- [ ] 独立知识地图/课程路线与实际 EVOLUTION 对齐；单元有稳定 ID、source SHA、prerequisite、stage/capability status。
- [ ] 三个类型样板均有从场景到设计的连贯解释，不强制相同章节、不照旧课件设计。
- [ ] 读者不写代码也能解释原理、推演运行和故障；至少一道无代码验收。
- [ ] 实验与实际 scenario 的逻辑一致；模拟、实测、规划清楚标记。
- [ ] 参考源码准确，练习隔离可编译、合理红灯和参考绿灯/回归证据；不更改 learner。
- [ ] 页面桌面与移动、离线、导航、键盘、重置、代码复制/下载验证；无不必要远程依赖。
- [ ] 样板由学习者明确认可；Bridge/migration 根据真实理解验收确定下一位置。

### 4.3 Future coverage gate：R6 / R7

R6 实际课程发布前：Scheduler 调用同一 Driver、多个 Run 独立、bounded concurrency、claim fencing、取消/资源隔离、trace/metrics；以实际故障和压力验证。R7 实际课程发布前：安全威胁模型、可重复评估、可靠性策略、部署/回退、状态版本兼容有明确实验，不能把设计方案标作生产能力。先发布理论设计也须标记“规划，未实现”，不提供假源码测试。

## 5. 持续规范与防止架构回退

未来创建以下治理物，路径是提案，不在本轮写入目标仓库。

| 文档/机制 | 负责回答 | 更新触发 |
|---|---|---|
| examples/ARCHITECTURE.md | 当前真实拓扑、唯一控制流、数据/状态所有权、已实现能力表 | 一个实际架构变更落地/验收后 |
| examples/CONTRACTS.md | 模型、工具、状态、保存、approval 等接口/行为约束及历史兼容 | 改契约需 ADR，测试跟进 |
| examples/EVOLUTION.md | R0–R7 每阶段、完整 SHA、能力/缺口、复现命令 | 每阶段验收 |
| examples/adr/NNNN-*.md | 决策、备选、理由、代价、迁移、风险、状态（proposed/accepted/superseded） | 架构重要变更前 |
| docs/course-v2/KNOWLEDGE-MAP.md & CURRICULUM.md | K/L IDs、知识依赖、stage/SHA、学习目标 | ADR/EVOLUTION 更新后复核 |
| docs/course-v2/TEACHING-GUIDE.md | 教学原则、内容证据、单元类型与验收 | 用户反馈/样板审查 |
| docs/course-v2/DESIGN.md | 新阅读/实验界面、组件 token 与可达性 | 样板可读性确认后 |
| docs/course-v2/manifests/units.json | 新发布单一事实源 | 每次真实验收发布 |
| 新 AGENTS 工作规则（计划另经授权） | 优先级、允许范围、防回退与自动化门禁 | 项目切换后，不由日更自行修改 |

规则优先级：已确认 ADR/目标架构 > 当前真实源码和受测行为 > 阶段 contract、EVOLUTION > 新 knowledge map > 新教学和视觉规范。目标与实现不一致应维护 **Gap Register**（目标项/actual SHA/缺口/owner/下一 gate），不能用目标压倒实测事实或悄悄让代码跟旧课件回退。

### 5.1 工程自动门禁

- Go AST 检查允许的主 Model.Generate 调用点（Driver + 明确 adapter/tests/aux summarizer 例外）；不允许 context/memory/assembly 新增主 Generate。
- Package 依赖 allowlist：runstate 不依赖 runtime/model adapter/tool I/O；lifecycle 不能调用 Driver；memory 不反向依赖 contextview；mcp 无业务 tool 依赖；只有 host 组装。
- 静态或架构测试禁止 core 按 day/week 路径新增；新增独立 module 必有 ADR 与明确计划。
- canonical State 类型/提交入口明确；验证 reducer determinism、atomic revision 与 terminal immutability；不随意用另一个 Snapshot 作为恢复源。
- integration fixture 按能力矩阵逐阶段全链路运行；遇到新独立模块必须有 integration ticket 和依赖，不可因单测绿而宣称接通。
- git diff --check，检查 learner/旧课件/旧模板限制路径；Go module/依赖更新单独审批。
- 课件 manifest 绑定实际 source stage/SHA、test evidence；检查文件/符号存在、implemented/simulation/proposed 标签；离线验证，不用历史页面推断。

静态 AST/import 门禁只能防部分回退，不能证明状态所有权或外部效果安全；必须结合集成、fault injection、代码审查。

### 5.2 AI 工作约束

以后每次代码或课程执行：先读取治理物并 fetch main、核对 SHA 与当前阶段；提出改动范围/契约；不允许课程生成任务独立创造运行架构；如当天知识需要新模块，先为 Project A 提议变更及验收，等待批准与真实基线，而不是新增周次宿主。课件规划作者不能以 learner 代码提供自动执行进度；用户自评不影响发布事实。

## 6. 风险登记与回退策略

| 风险 | 概率/影响（定性） | 预防 | 回退/应对 |
|---|---|---|---|
| 未知效果误重放 | 中/严重 | typed outcome、write intent、receipt、保守 hold、fault test | 停调度与重复执行，保留 ledger、人工核验；不得仅 git revert 自动重跑 |
| 跨进程两 owner 同时 I/O | 中/严重 | claim CAS/epoch、后端 fencing/dedup、expiry 保护 | 停止新 dispatch；查询外部事实，不能假设旧 worker 已死 |
| 模型或 tool 协议破坏旧契约 | 中/高 | 分阶段 adapter、旧行为矩阵、明确 breaking change | 撤销对应 commit；历史 tag 保留 |
| 状态 schema 或 checkpoint 不兼容 | 中/高 | version/config hash、事务迁移、兼容策略、旧未决 run 排空 | 先停止新 run、保全数据、只读核验，兼容回退；不强行旧 schema |
| Context 压缩破坏完整组/预算误计 | 中/高 | validate whole history、保留 latest turn、预算分类、fixture | identity/无 compression 安全降级（必须预算满足），不重写 history |
| Memory 来源污染/跨租户/ABA | 中/高 | scope ACL、source/generation、untrusted 标签、maintenance CAS | 禁用可选 recall/隔离坏记录，核验来源后人工修复 |
| 面向教学过度设计 | 高/中 | R0–R5 明确边界、无无用接口、只解决真实故障 | 推迟 R6+、简化 ADR，保持最小 Driver |
| 后续自动化重回旧架构/课件 | 高/高 | Gate A/B + 独立路径、AI 规则、唯一 manifest | 原任务保持 paused；阻止写入而非重置进度 |
| Race 环境不足 | 当前已出现/高 | A01 Linux CI Go1.22.2 with gcc、记录结果 | 停止合并门禁，环境处理；未执行不可报 pass |
| 课程迁移造成重复/跳过知识 | 中/中 | 独立发布/掌握/实践三进度、诊断桥接 | 按 knowledge IDs 补学，原发布记录不动 |
| 旧 Issue 策略与 Greenfield 冲突 | 高/中 | 用户确认更新/冻结 #1 迁移方向；#10 单独实施 | 不在旧 Epic 自动执行历史迁移或关闭议题 |

回退原则：代码回退与系统运行状态回退不同；已发生外部效果和已发布历史材料不得“撤回是假装没发生”。自动化回退只暂停/恢复获准配置，不删除发布记录。在每个 gate 保存 test/manifest/source SHA、用户审查、已知限制。

## 7. 未来自动化恢复检查表

**本次保持 paused。全部满足且用户另行授权才允许恢复。**

1. [ ] Gate A：Runtime V2 R0–R5 已验收，单主链路及演进基线。
2. [ ] Gate B：独立知识体系、课程规划和样板通过学习者确认。
3. [ ] EVOLUTION 与课程 K/L 映射一致，各实际单元可复现对应 stage。
4. [ ] 新课件完成样板验收（并非旧 V2 样板）。
5. [ ] 新任务 prompt 正式审查，明确只读必要的新架构/教学规范；日更不越权重构。
6. [ ] Day34 历史进度保存，Bridge/先修/掌握迁移与下一新 ID 明确。
7. [ ] 新任务禁止读取旧课件及旧设计规范作为新体系依据，防止回退。
8. [ ] 一次 manual release dry run 通过；重试 no duplicate，manifest/入口/远端 SHA 一致；R6/R7 未完成时不可误发布其实际课程。
9. [ ] 审核实际 task ID、时区、执行频率、起点/结束条件；暂停自然日不耗课时；用户明确允许恢复。

新任务逻辑（提案，不是已保存 prompt）：从 main 新 manifest 恢复进度→读取 approved stage/evidence→检查先修/下一未发布 unit→独立讲义→事实/机制/实验与实践审查→新页面渲染、实际测试→单一版本提交→回读 SHA/发布记录→报告。若缺架构基线/权限冲突/源不一致，只报告阻塞，不生成假课，不把 learner 未完成实现当发布阻塞。到课程结束条件后停止；不根据当前原 COUNT 盲推新课数量。

## 8. 本轮交付核对与需用户决策

- 已暂停指定自动化，二次读取验证。
- 已完成最新 main 源码、实际依赖与调用链审计；普通测试、6 个 Demo 成功；race 因 CGO/gcc 环境未执行，列入 A01。
- 已核对 Issue #2/#3 closed、#1/#10 open 及三批相关提交。未改 Issue。
- 已提供四份规划文档，未写回目标仓库；无正式课件、模板、CSS 或代码重构。

下一次应先由学习者确认：

1. 接受单 Driver + State-driven reducer + typed outcome/恢复设计吗？
2. 同意 R0–R5 为首轮 Project A 范围、R6/R7 后续演进吗？
3. 同意新课程采用独立 56 学习单元 + Bridge/掌握诊断且保留旧 Day34 记录吗？
4. 同意冻结旧 Epic 的历史迁移并另立 A/B 实施任务吗？（具体 Issue 操作后续单独授权。）
5. 目标 durable storage 选择单机事务型存储（首选 SQLite 候选）是否接受，需在 ADR 验证？

推荐顺序：先审阅 Document 02 的权威状态、操作意图、恢复安全契约；确认 A00–A02 后启动 A1…A6。Project B 的正式实施只在相应架构验收后启动。本次停止在设计审查前，不自动继续。
