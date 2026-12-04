# 04 · Greenfield Implementation Roadmap

**Mini Agent Runtime V2｜从零构建新 Runtime 与新课程的完整实施顺序**

日期：2026-12-04（北京时间）｜状态：已选择 Greenfield；当前仅保留设计文件，未实施新的 Go 工程或正式课件。

配套文档：[01 历史架构审计](01-Current-Architecture-Audit.md)、[02 Runtime Architecture V2](02-Runtime-Architecture-V2-Plan.md)、[03 Learning System V2](03-Learning-System-V2-Plan.md)。

## 1. 总决策与范围

用户已确认清理历史课程之外的学习者代码和原参考实现。**没有旧 API 迁移、旧接口兼容、旧模块依赖或旧代码复用任务。** 重新从一个空的代码基线设计整个课程架构并逐阶段实现。历史审计仅记录曾经的工程问题，不能规定新实现、课程结构或新课时。

- Project A：独立设计并构建一套 canonical Go Runtime，从 R0 最小可运行实现逐步演进到 R5，再按需求实现 R6/R7。
- Project B：独立设计知识体系、讲义、实验及学习验证，从 L01 开始正式发布。新课的实际源码必须来自 Project A 新的已验收阶段。
- 个人学习实践使用独立学习分支、fork 或 worktree，不在 main 放置第二套 Runtime；自动化不得写个人实现。
- 本次只做备份、清理与设计规划调整。后续代码、正式课件、CI、tag、Issue 实施任务和自动化修改均须按用户授权启动。
- 56 是当前候选教材规模，不是历史日历或已承诺课时；在课程评审时可按知识依赖和实验复杂度调整。

~~~mermaid
flowchart TD
  B["历史代码与课件完整归档"] --> D["空代码基线 + 统一设计"]
  D --> P["批准 ADR、知识地图与阶段验收"]
  P --> R0["R0：新 Go Module / 最小 Runtime"]
  R0 --> R1["R1：Tool / MCP"]
  R1 --> R2["R2：单 Driver / State / Call & Attempt"]
  R2 --> R3["R3：Interrupt / Approval"]
  R3 --> R4["R4：Durable Recovery"]
  R4 --> R5["R5：Context / Memory"]
  R5 --> GA{"Gate A：新 R0–R5 基线验收"}
  P --> B0["B0：独立课程体系与教学方法"]
  GA --> B1["B1：新课件规范、阶段 SHA 与 manifest"]
  B0 --> B1
  B1 --> B2["B2：新教学样板"]
  B2 --> GB{"Gate B：学习者确认"}
  GB --> L01["新课程 L01 人工首发"]
  L01 --> AUTO{"共同验收 + 用户授权"}
  AUTO --> PUB["未来课程发布"]
  R5 --> R6["按需求演进 R6 / R7"]
  R6 -. "相应课前必须验收" .-> PUB
~~~

这是能力依赖，不代表代码先完成后才能设计教学。课程知识体系和方法现在可以设计，但实际源码、测试、图与正式教学内容必须绑定通过验收的基线。

## 2. 归档与当前基线

| 事项 | 记录 |
|---|---|
| 完整历史档案 | [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)，SHA e3feaadaa0d013dc5e2785ab384a87a526ff6c8e |
| 第一次清理后的完整快照 | [archive/pre-greenfield-reset-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04)，SHA 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972 |
| 旧课程 | 已归档 Day01–34，旧首页/附件/验证记录全部保留；不是新发布进度 |
| 旧学习者代码 | cmd/internal 已归档，main 不再包含 |
| 旧参考实现 | examples 已归档，main 不再包含 |
| 旧模块 | go.mod、go.sum 已归档，待 R0 新建 |
| 新实现 | 0 个 Go 源文件，所有能力均为 planned；不建立空包、假实现或旧兼容层 |
| 新课程 | 0 个正式单元，计划 L01 起始，候选课程规模可独立设计 |
| 原 Issue | #1–10 已关闭；旧迁移计划不再执行 |
| 原自动化 | 「Agent Runtime 56 天学习」保持 paused，原 task ID、prompt、时区和 03:00 调度保留，不修改、不恢复 |
| 历史测试 | Document 01 记录旧例程曾通过；本次无新 Go 工程，不能将历史 test/race 作为新能力验收 |

两个归档分支不得被后续自动化更新、删除或覆盖。新 main 使用独立增量提交，不重写 Git 历史。

## 3. Project A：从零实现的工作包（尚未启动）

P0 为架构前置或关键验收；P1 为完善能力。每项在相应前置通过、明确授权后实施；新工程用根 go.mod，目录见 Document 02。每个任务从工程问题、设计取舍、行为契约和验收场景开始，不从旧代码或历史课件重建接口。

| ID / 优先级 | 前置 | 实施与交付 | 验收 |
|---|---|---|---|
| A00 P0 | 用户批准启动 | 确认空代码基线、设计范围、工具链、仓库边界和新实施任务 | 归档完整不动；当前没有实现能力 |
| A01 P0 | A00 | 新 ADR：单 Driver、消息契约、typed outcome、存储/审批/Context 边界、阶段版本策略；确定 Go 版本和最小依赖 | 设计可解释；无历史 API 兼容要求 |
| A02 P0 | A01 | 创建新模块及最小 CI 基础；仅按 R0 需求建包 | 普通/race/vet 实际可执行，记录环境；不预建未来空接口 |
| A10 P0 | A02 | R0：新 Model/Request/Response、Mock/fixture、单一最小执行循环、停止与轮次预算 | 离线请求、非法 response、取消/超限；固定 R0 基线 |
| A11 P0 | A10 | 新 Provider adapter、wire 转换及 finish/usage/error semantics | HTTP fixture，真实/模拟边界、role/ID/finish，唯一主调用 |
| A12 P0 | A11 | R1：新 Tool Spec/Registry/Executor、整批预检、权限与执行策略、typed outcomes | 本地工具往返、拒绝零 IO、未知结果保护和预算 |
| A13 P0 | A12 | MCP adapter、测试对端、规则明确的协议 ID/模型 ID 与错误分类 | 同一 Executor 执行 local/MCP，R1 基线 |
| A21 P0 | A13 | R2：从 R1 控制流实际局限推导 canonical State、CallRecord、Attempt、pure Reduce | 单 writer、合法/非法 transition、deep copy、partial |
| A22 P0 | A21 | 将新 Runtime Driver 演进为 state-driven；移除 R1 旧有执行形态（仅指新工程阶段） | 唯一 loop/主模型入口与有界轮次；兼容本阶段已认可行为 |
| A23 P0 | A22 | 每工具结果及未知/blocked outcome ledger、完整组进入 history | 部分成功、超时、损坏响应、未知 hold；R2 基线 |
| A31 P0 | A23 | R3：在 canonical State 中实现 Interrupt/Approval、resume 命令、内存 Store/claim | approve/reject/stale/撤权/取消；等待不持执行权，R3 基线 |
| A41 P0 | A31 | R4：独立选型可事务持久 Store，snapshot/intent/receipt 及 schema/config 版本 | 原子提交、真实重开、dropped ACK；不借历史数据迁移 |
| A42 P0 | A41 | Run ownership Claim/CAS/epoch；Resume 从新 ctx 继续同 Driver | 两请求竞争、旧 owner 不提交、真正进程重启 |
| A43 P0 | A42 | 只读核验及 Recovery plan、known reuse/qualified invoke/unknown hold | kill after intent/effect/commit、写效果计数；R4 基线 |
| A51 P1 | A21，接入 A43 | R5：一处全新 Context Build，history vs view、window/compression、budget | 完整组、latest turn、摘要一次、预算超限不调用 Model |
| A52 P1 | A51/A43 | 全新 Memory scope/来源/retrieval/generation、维护流程 | miss/error、跨域拒绝、更新失效与 ABA、维护不反转 Run |
| A53 P0 | A51/A52 | 在同一 Driver 接 Context + Memory、local/MCP、审批、重启和最终结果 | 全链路 E2E，真正重启，R5 基线 |
| A61 P1 | A53 | 单一 host/统一 demo、真实 architecture/contract/evolution/ADR 文档、新阶段 tags | 每阶段可重现；未实现能力有明确标签，无日/周并行 Runtime |
| A62 P0 | A61 | Go 普通/race/vet、依赖 gate、完整故障矩阵、源证据、归档/学习分支保护 | 实际结果、SHA 与文档一致 |
| A63 P0 | A62 | Project A 验收报告及后续 R6/R7 规划 | 用户审核，通过 Gate A；不自动推进 B |

阶段性交付：R0 最小闭环；R1 完整工具执行；R2 明确权威状态；R3 可暂停及继续；R4 可安全持久恢复；R5 完整上下文/记忆主链路。每一阶段建立 Git SHA/tag 后再供课程使用。不能将归档中的任意 commit 标注为新课程基线。

工期不预设固定日期。复杂度最高的是 R4 外部效果、持久化、真实重启和并发所有权；优先实现可验证的单 owner 模型，再扩大到多 worker。R6/R7 单独规划和批准。

## 4. Project B：独立课程实施

| ID | 前置 | 交付物 | 验收 |
|---|---|---|---|
| B01 | A01（设计并行） | 独立知识地图/前置 DAG、课程范围、候选 L01–L56、R0–R7 映射 | 知识依赖优先；56 可调整，不复制旧路线 |
| B02 | B01, Gate A | 新课程目录、单元 manifest、source SHA/能力状态字段 | 新发布状态从 0 开始，不迁移旧 Day34 |
| B11 | B02 | TEACHING-GUIDE：自然讲义、学习目标、单元类型、复述/推演、实践 | 不以术语或测试代替知识教学 |
| B12 | B02 | 新课件信息架构、阅读器/实验台、根 DESIGN 的共享视觉规范、可访问性 | 不用旧模板、固定章节、旧 CSS/JS |
| B13 | B02/A63 | 统一实验 scenario ID、step、state、history、ledger、evidence 的新 fixture | 实验与新 Go 场景一致；明确模拟/已实现/规划 |
| B21 | B11–B13 | 新样板：基础机制、状态/故障、Context/Memory 各一类 | 同一 Runtime 的新源码与互动一致，离线、移动、键盘 |
| B22 | B21 | 学习者确认样板阅读和复述效果 | 未认可继续调整，不恢复自动化 |
| B31 | B22 | 入门诊断、三进度模型；空 manifest，明确第一正式单元 L01 | 不继承旧发布编号或自动导入旧代码 |
| B41 | B31 | 以已验收的 R0 阶段源码正式生成 L01 及随后单元 | 依赖、实际证据、讲解、源码、实验与实践验收；R6/R7 未验收不作实际能力教学 |
| B42 | B41 | 一次人工首发与可重复发布验证 | 重跑不重发，源码 SHA/manifest/入口/附件完整一致 |
| B51 | B42 | 新自动化方案及实际 dry-run | 明确从新 manifest 推进、禁止读取旧架构/课件作为设计输入 |
| B52 | B51 + 独立授权 | 新任务恢复或调整（本轮不执行） | 二次查询调度与起止条件；失败保持 paused |

建议阶段性新单元逐渐展开代码。个人实现可以选择从 R0 起自行写、使用验收契约和 TDD 练习；全部在独立学习工作区。无需重复维护每日 Go module 或 main 内完整 learner Runtime。

## 5. 联合验收门禁

### Gate A：新 Runtime R0–R5

- [ ] 新 Go module、唯一 Driver 和权威 State；无旧 API 兼容层、独立周次宿主、平行主模型调用。
- [ ] R0 至 R5 每个真实基线可运行、tag/SHA 与实际测试完整，可重复且不断演进。
- [ ] Model、Tool、MCP、Lifecycle、Context、Memory 真实接入统一 Runtime，不以规划、接口或教学模拟冒充实现。
- [ ] 正常及故障矩阵：零效果授权拒绝、部分结果、审批/撤权、超时/损坏/未知、重复/过期、真实 kill/restart、已知 receipt 复用与预算超限。
- [ ] 外部副作用意图、结果与执行权边界，未知默认 hold，未证明幂等不盲重发。
- [ ] complete history、Context budget 单位、Memory scope/来源/版本，真实日志/trace 与权威事实分离。
- [ ] Go 普通/race/vet、实际重启、集成与依赖门禁全部真实通过；每项未验证明确记录。
- [ ] 新代码和架构文档一致；归档未变更，学习者代码在独立工作区；R6/R7 只标规划。

### Gate B：新课程

- [ ] 知识地图、单元目标、实际 source SHA、前置/后续依赖和能力标签一致。
- [ ] 三种独立教学样板及其自然讲义、可交互实验、口述/故障推演、理解验收经过用户确认。
- [ ] 工程练习独立、可重复，和新基线同一契约；没有旧代码、旧附件或旧日序复用。
- [ ] 桌面/移动/离线、可访问性、导航、下载复制与重置真实通过。
- [ ] 新发布状态从 0 开始，L01 为第一正式单元；掌握和个人实现进度独立。
- [ ] R6/R7 对应实际课程须先验收 scheduler/concurrency/isolation/observability 和 security/evaluation/reliability/deployment 相关基线。

## 6. 治理文件与防回退

| 文件（未来创建，非当前实现） | 管理职责 |
|---|---|
| docs/architecture/ARCHITECTURE.md | 当前真实拓扑/运行路径/数据和控制状态所有权 |
| docs/architecture/CONTRACTS.md | 新接口/行为/失败语义和测试 |
| docs/architecture/EVOLUTION.md | R0–R7 阶段、固定 SHA、已实现能力、缺口 |
| docs/architecture/adr/ | 设计取舍、原因、风险、状态、重大变化 |
| docs/course-v2/KNOWLEDGE-MAP.md、CURRICULUM.md | 知识依赖、学习单元与阶段映射 |
| docs/course-v2/TEACHING-GUIDE.md、DESIGN.md | 新教学与课件规范；根 DESIGN 是视觉基线 |
| docs/course-v2/manifests/units.json | 单一发布事实源 |
| AGENTS.md | 工作授权与规范优先级 |

优先级：已确认架构决策与目标 → 当前源代码/经过验证的行为 → 新阶段契约/演进路线 → 新知识地图 → 教学与设计规范。目标实现有差异时记录 Gap Register（目标、实际 SHA/缺口、下一 gate）；不能用设计覆盖真实代码。

工程门禁：唯一 Driver 主模型调用点的 Go AST 检查；包依赖 allowlist；状态 reducer 不访问 IO；lifecycle 不调 Driver；memory 不反向依赖 context engine；禁止日/周核心包、旧 API 兼容层、第二个完整 Runtime 和无意义插件。所有模块都需有实际主链路集成计划、测试证据与能力标签。静态检查只能防部分问题，安全性必须用 fault injection 和设计审查确认。

## 7. 风险与回退

| 风险 | 预防 | 回退 |
|---|---|---|
| Greenfield 被快速复制旧代码破坏 | 新需求推导、独立 ADR、新 fixtures、审核 Git diff | 阻止引入归档实现；从新阶段基线重新设计 |
| 过度设计 | 从 R0 按问题递进；不先创建空目录/接口/平台 | 缩小当期范围，延后 R6/R7 |
| 未知外部副作用重复执行 | typed outcome、intent、receipt、ownership、安全 hold | 停止调度、保留记录、核验外部效果 |
| 持久 schema/并发授权不兼容 | schema/version、lease/token、明确 crash windows | 停止新 run，保持 ledger，仅在兼容时回退 |
| Context/Memory 污染 | 完整 group、来源/预算、scope/ACL、untrusted 数据 | 禁用相应策略，按事实恢复，不改历史 |
| 课件与实现割裂 | 绑定实际阶段 SHA/验收、单一 manifest、禁止计划冒充实现 | 停止该单元发布，先补架构基线 |
| 学习者代码被覆盖 | 独立个人分支、worktree/fork、明确变更范围 | 停止自动化，保全个人工作区与 Git 历史 |
| 竞态或环境测试不足 | R0 建立 CI、实际 Go toolchain 与 C compiler | 门禁不通过，不宣称测试成功 |

回退不等同重写 Git 历史。任何阶段失败都可回到新工程之前的验收版本；未决外部效果不能因 git revert 直接重放。归档分支始终固定。

## 8. 自动化恢复条件

本次**保持暂停**。仅在独立授权且全部通过时恢复：

1. R0–R5 新架构基线通过 Gate A；R6/R7 对应实现另验收。
2. 新课程、知识地图、阶段映射及新样板通过 Gate B；学习者确认。
3. 新课程 manifest 和第一正式单元 L01 明确；一次人工首发、幂等重跑和回读一致性验证成功。
4. 新自动化 prompt 经确认，只依据已批准的新源码、证据、知识地图和教学规范；禁止旧课时、旧代码、旧课程、自然日计数作为新设计/进度依据。
5. 根据新计划明确启停、时区、周期和结束条件；不可沿用旧 COUNT 推算课程，不自动触发历史日程。

未来任务逻辑：读取新 manifest → 核验阶段 SHA 与能力 → 选择下一新单元 → 编写讲义 → 工程事实/实验/练习审查 → 独立页面设计 → 实测质量与发布 → 回读真实提交与索引。冲突或验收缺失只报告阻塞，不擅自改架构或个人代码。

## 9. 当前停止条件

当前为设计准备阶段：代码与旧课件已归档，main 只保留设计文档和协作规范。下一步应先审查新设计、确定 R0 的问题/契约和 Go 工具链，然后在用户明确授权后开始 A00–A02。当前不创建 Go module、源文件、测试、课件、CI 或新的实施 Issue，不恢复自动化。
