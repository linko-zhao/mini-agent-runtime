# Issue #21 · Runtime 目标架构设计审查记录

日期：2026-12-06｜类型：设计审查，不是阶段 Gate A/B｜Issue：[#21](https://github.com/linko-zhao/mini-agent-runtime/issues/21)

## 审查基线与范围

| 项目 | 事实 |
| --- | --- |
| 开工 main | `03f83362d6018861f9731b1c8adee2ab91f21a05` |
| 初次设计提交 | `f120ae08dde9cac4fcd901e3d3b6f7ba7f0bd9f2`；双轴审查后的修正以后续提交追加，不改写历史 |
| R0 Gate A 基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| R0 源码一致性 | 开工时 `go.mod`、`cmd`、`internal`、`integration` 相对 R0 Gate A 基线无差异 |
| 设计文件 | [Runtime Architecture V2 Plan](../../refactoring/02-Runtime-Architecture-V2-Plan.md) |
| 本次范围 | 系统上下文、模块职责/非职责、依赖方向、扩展 Seam、目标 Package 布局、阶段依赖、未决选型与风险 |
| 非范围 | R1–R7 实现、详细类型字段、Provider/MCP/Store 选型、课件、标签、发布和调度 |

## 验收覆盖矩阵

| Issue #21 验收项 | 设计位置 | 审查结论 |
| --- | --- | --- |
| 整体系统架构、模块依赖、目标 Package 布局，覆盖全部指定模块 | Plan §3.1–3.3、§8.1 | Driver、Host、Model/Provider、Tool/MCP、RunState、Lifecycle/HITL/Recovery、Context/Memory、Scheduler、Observe、Evaluation、Safety、Deployment 均有职责与依赖位置 |
| 每模块职责/非职责、依赖方向、扩展边界、引入阶段；R0 Gap；逐图状态 | Plan §3.3–3.4、§8 | 模块表给出五类边界；R0 表逐项链接实际源码并说明 Gap；每个 Mermaid 图前均有实现或规划状态 |
| 对照 ADR-001–004；未决选型、阶段依赖、风险清单 | Plan §8–9；本文 ADR 对照 | 未改变四项 Accepted 决策；R1a–R7 未决事项有决策时点和阻断问题；风险有控制与验证阶段 |
| 目标图、阶段路线与当前 R0 源码关系；设计记录和文件链接；不以空目录/接口充当证据 | Plan §3.4、§8.1、§9；本文 | 当前实现只认 R0 Gate A；目标路径明确标为规划且不得预建；本记录与源码/验收文件互相链接 |

## ADR 对照

| 决策 | 一致性检查 | 结论 |
| --- | --- | --- |
| [ADR-001](../adr/001-single-driver.md) | Scheduler、HITL/Recovery、Evaluation 复用同一 Driver；R0/R1 局部事实，R2 才物化 RunState；外部 I/O 与接纳分离；Observe 只读 | 一致，无第二执行核心或第二在线事实源 |
| [ADR-002](../adr/002-neutral-model-protocol.md) | Provider/MCP 均为 Adapter；wire DTO、RPC ID、远端 annotations 不进入中立历史或授权；主 Generate 只在 Driver | 一致，未冻结未来消息字段 |
| [ADR-003](../adr/003-go-toolchain.md) | 保留根 module 和按阶段最小依赖；Provider/MCP/Store/评测选型推迟到有真实需求的阶段 | 一致，本次无 Go 依赖变化 |
| [ADR-004](../adr/004-stage-baselines.md) | 一套 main Runtime；R0 固定 SHA 不变；规划目录不代表阶段交付；个人工作区、归档、发布与自动化不在本次范围 | 一致，无并行 Runtime 或基线移动 |

本设计没有作出新技术选型或改变 Accepted 决策，因此不新增 ADR。后续选型按 [ADR 索引](../adr/README.md) 和对应 stage spec 独立评审。

## 关键设计判断

1. **Driver 是唯一控制核心。** Scheduler 只提供有界执行机会，Lifecycle 提供持久化/恢复能力，Evaluation 只从公共 Interface 驱动；三者都不能复制模型—工具循环。
2. **RunState 只有 Driver 能提交。** Model、Tool、Memory、Observe 和 Store 视图均不获得在线写权；R2 前不伪造显式 State。
3. **Safety 是横切约束，不是旁路服务。** 从 R0 allowlist/budget 开始逐阶段增加授权、审批、provenance、资源隔离和威胁模型；没有真实共享语义前不建统一大包。
4. **Package 按调用者出现。** 当前不建 `internal/host`、`internal/safety` 或 R1+ 空目录；R0 `internal/document` 在 R1a 迁入统一 Tool 路径，避免长期双实现。
5. **外部效果恢复与状态持久化分开。** R4a ACK、R4b receipt/幂等、R4c claim/epoch、R6 worker 并发分别验收，不把 CAS 或进程重启宣称为 exactly-once。

## 改动文件

- `docs/refactoring/02-Runtime-Architecture-V2-Plan.md`
- `docs/architecture/reviews/2026-12-06-issue-21-runtime-architecture.md`

## 双轴审查与修正

固定点为开工 SHA `03f83362d6018861f9731b1c8adee2ab91f21a05`，审查初次设计提交 `f120ae08dde9cac4fcd901e3d3b6f7ba7f0bd9f2`。

| 轴 | 发现 | 修正 |
| --- | --- | --- |
| Standards | R5a 提前依赖 Memory；MCP Outcome 映射方向会形成循环；Scheduler/Evaluation 到 Observe 的图边缺失；Memory post-commit 路由缺失 | Context 的 Memory Reader 延至 R5b；Outcome 由 Tool 侧映射；补齐 Observe 边；Driver 在提交后触发 Memory maintenance |
| Spec | 缺少 Memory 维护触发者、R6 Host→Scheduler 入队路径；MCP 映射归属不一致；交付 SHA 待记录 | 补齐触发与依赖；增加 Host Submit/backpressure；Tool 拥有 Outcome 映射；记录初次设计 SHA，最终修正 SHA 在完成回复记录 |

两轴均未发现 scope creep；Standards 未报告额外适用的代码 smell。修正保持单 Driver、单一权威事实和按阶段引入包的约束。

## 验证与未验证项

| 检查 | 真实结果 |
| --- | --- |
| R0 源码基线比较 | `git diff --exit-code 78be98ad43752c007767bf1e66d4d8bd3e09ab59 HEAD -- go.mod cmd internal integration` 退出 0，开工时实现路径与验收基线一致 |
| Whitespace | `git diff --check` 退出 0 |
| 文档静态检查 | 对两份改动文件执行本地链接存在性、Mermaid 状态标注/fence、Markdown 表格列数和指定模块覆盖断言，退出 0 |
| Go 全量测试 | `GOTOOLCHAIN=local go test -count=1 ./...` 退出 1：本机为 Go 1.25.14，`go.mod` 要求 Go ≥1.27.0；测试未编译、未执行，未静默下载其他工具链 |

Mermaid 仅检查状态标注与 fence，未用特定渲染器渲染；这不是视觉验收。R1–R7 尚无实现证据，真实 Provider/MCP/Store、分布式调度、生产 Deployment/SLO 均未验证。本次只有文档变化，Go 工具链不足不据此宣称 R0 回归通过，也不改变既有 R0 Gate A 证据。

最终提交完整 SHA 在 Issue #21 完成回复中记录。
