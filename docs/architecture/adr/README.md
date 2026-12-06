# Architecture Decision Records

本目录管理具有长远影响的设计决定。2026-12-05（北京时间），用户确认了四项启动前决定，历史确认见 [R0-T0 确认记录](../stages/R0-T0.md)。当前实现与后续授权状态统一见根 [STATUS.md](../../../STATUS.md)；Accepted ADR 不等于对应能力已实现。

## 规范

文件名 NNN-short-title.md，ID 单调递增不复用；包含日期、状态、适用阶段、上下文/问题、候选/取舍、决定、影响/风险、可验证验收、复议或替代触发条件。状态 Proposed → Accepted / Rejected → Superseded（链接新 ADR）；Accepted 记录确认人/时间/证据，实质改变新建 ADR，不静默覆写原决定。Accepted 不等于实现；对应 stage gate 或按 ADR-004 固定 SHA 并验收的子里程碑才提供实现证据。若现有实现不符合 ADR，记录 Gap 与迁移/回退，不盖过事实。

| ID | 决策 | 状态 |
|---|---|---|
| [001](001-single-driver.md) | 唯一执行核心与阶段性权威事实 | Accepted |
| [002](002-neutral-model-protocol.md) | 中立消息与 Model 边界 | Accepted |
| [003](003-go-toolchain.md) | Go 版本、工具链与依赖 | Accepted |
| [004](004-stage-baselines.md) | 源码基线、个人实践隔离 | Accepted |

## 后续决策点（仅计划，不冻结 ID/接口/存储选型）

| 阶段 | 需要决定的问题 |
|---|---|
| R1a/b | Registry snapshot/授权、schema 覆盖、业务/未知结果、重试预算；MCP 版本与 transport/SDK、provider 支持与 usage |
| R2 | State 粒度、事件和 reducer、per-call key/attempt/partial 组、unknown 停止 |
| R3 | 审批绑定/expiry/拒绝、命令幂等、内存 store 版本与等待 |
| R4a | 本地事务 store 候选、ACK、schema/config 版本和迁移，真实重启策略 |
| R4b | intent/receipt、operation identity、幂等资格、结果不确定与人工处置 |
| R4c | 单活接管的可信证据、claim/epoch、stale commit、外部 fencing/hold |
| R5a | 输入选择、预算单位、摘要调用及失效策略 |
| R5b | Memory scope、provenance、ACL、TTL、generation、维护失败 |
| R6 | Scheduler 公平、工具并行、lease/renewal/fencing、资源与观测 |
| R7 | 评估、SLO、威胁模型、部署升级与回退 |

阶段启动前评审对应 ADR，未决阻断能力不得实施；其他阶段可继续已授权范围。
