# Project Status

本文件是当前工程能力、课程发布与授权状态的**唯一汇总入口**。具体事实以固定 SHA 的源码、测试和验收记录为证据；正式发布条目以 [manifest](docs/course-v2/manifest.json) 为准。目标计划不得覆盖本文件，历史文档保留其历史时点。

## 状态术语

- **Implemented**：能力已接入 canonical Runtime 的实际主链路；不等于已完成工程验收。
- **Accepted / Gate A**：真实实现已在指定完整 SHA 通过工程验收，不等于后续阶段或生产环境全部通过。
- **Published**：正式课件单元已按指定版本、基线和证据发布；不代表读者已掌握、个人实践已完成或整个阶段通过 Gate B。
- **Gate B(stage)**：阶段 Gate A 后，对该阶段全部计划单元和知识覆盖的综合教学验收；单个单元 Published 不等于此状态。
- 内容、构建、页面验证、发布及阻断状态只按[单课生产契约](docs/production/README.md)判定。运行记录与正式发布清单分开。
- **Design baseline**：目标架构或候选契约文档已提交，不是详细 stage spec，不是实现证据。
- **Detailed design approved**：该阶段/增量的范围、契约、测试和非目标已独立批准；当前 R1–R7 均无此状态。
- **Planned**：只有目标路线或候选主题，未获准实施。日增量验收不自动提升整个阶段状态。

## 当前实现与框架设计

| 项目 | 当前事实 | 证据 |
| --- | --- | --- |
| Runtime 实现 | 仅 R0 Accepted；当前 `go.mod`、`cmd`、`internal`、`integration` 与 R0 固定实现一致 | [R0 Gate A](docs/architecture/stages/R0-Acceptance.md)，SHA `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| R0 详细规格 | 已确认并完成其范围；不作为 R1+ 实施授权 | [R0 spec](docs/architecture/stages/R0.md) |
| 目标架构 #21 | Design baseline；定义模块边界、Package 方向、阶段依赖和 Gap | [固定 SHA 的 Runtime Plan](https://github.com/linko-zhao/mini-agent-runtime/blob/827bcf263a7dd33a4b236263eecf982d3054a08f/docs/refactoring/02-Runtime-Architecture-V2-Plan.md) · [设计审查](https://github.com/linko-zhao/mini-agent-runtime/blob/827bcf263a7dd33a4b236263eecf982d3054a08f/docs/architecture/reviews/2026-12-06-issue-21-runtime-architecture.md)，提交 `827bcf263a7dd33a4b236263eecf982d3054a08f` |
| 核心契约 #24 | Design baseline；定义类型关系、候选模块契约和控制权，不是已存在 API | [固定 SHA 的 Runtime Plan §4–7](https://github.com/linko-zhao/mini-agent-runtime/blob/3c3f4a947ac23d4b853212243f86479152c81c31/docs/refactoring/02-Runtime-Architecture-V2-Plan.md) · [设计审查](https://github.com/linko-zhao/mini-agent-runtime/blob/3c3f4a947ac23d4b853212243f86479152c81c31/docs/architecture/reviews/2026-12-06-issue-24-runtime-contracts.md)，提交 `3c3f4a947ac23d4b853212243f86479152c81c31` |
| Go 骨架 #26 | 现有 R0 根 module、唯一 CLI/Driver、最小包和集成边界已复验；Go/CI 无改动，不是新阶段 Gate A | [固定 SHA 的骨架验证与 Gap 记录](https://github.com/linko-zhao/mini-agent-runtime/blob/7453ec381d8e41d8a3b6259d9a70f953da8a2c22/docs/architecture/reviews/2026-12-06-issue-26-framework-skeleton.md)，结果提交 `7453ec381d8e41d8a3b6259d9a70f953da8a2c22` |
| 知识—工程映射 #28 | Design baseline；关联 K ID、固定源码/待决契约、Scenario 证据与发布状态，不新增实现或发布 | [Learning Plan §4.3](docs/refactoring/03-Learning-System-V2-Plan.md) · [证据索引](docs/course-v2/knowledge-map.json) · [只读检查器](docs/course-v2/course_map.py) |
| 每日工程工作流 #29 | Design baseline；定义单增量交接、授权/证据检查、零写入理论交接与 R0/R1 示例，不授权 R1 实现 | [Engineering Pipeline](docs/architecture/engineering/pipeline.md) · [初版验证记录](docs/architecture/reviews/2026-12-07-issue-29-engineering-pipeline.md) · [整改复验 #29](https://github.com/linko-zhao/mini-agent-runtime/issues/29) |
| MAR 教学领域契约 #30 | Design baseline；#35 将当时的生产入口切换为 MAR 仓库内 Markdown 写作、来源/附件检查与阅读复核，保留独立发布契约 | [MAR 领域检查](docs/course-v2/pipeline.md) · [#35 验证](docs/architecture/reviews/2026-12-14-issue-35-in-repo-course-production.md) · [历史 Toolkit 交接](docs/course-archive/main-2026-12-14/architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md) |
| 课程质量门禁 #31 | 结构检查、固定源码逐行核对与 CI 已接入；历史 L01 复验仅作归档证据，新一轮发布从零起步 | [可重复质量门禁](TEACHING-GUIDE.md#可重复质量门禁) · [检查器](scripts/check-course-structure.py) · [验证记录](docs/architecture/reviews/2026-12-07-issue-31-course-quality-gate.md)，实现提交 `9d65b3095c40548614e024b5450ef466aec49885` |
| 每日试点 #32 | 旧 L02 v1.0 候选及其 Go/场景、结构和浏览器记录已归档；未发布，不进入新一轮状态 | [归档 L02 候选与试点记录](docs/course-archive/main-2026-12-14/course-v2/l02-candidate/REVIEW.md)；R0 固定 SHA `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 不变 |
| 仓库内课件生产 #35 | 选题、写作与专业复核沿用本仓工具，无需 Toolkit。#36 已迁移旧课目录 | [MAR 领域检查](docs/course-v2/pipeline.md) · [#35 验证](docs/architecture/reviews/2026-12-14-issue-35-in-repo-course-production.md) · [归档 Profile](docs/course-archive/main-2026-12-14/course-v2/toolkit-profile/README.md) |
| 课件归档与新一轮重置 #36 | 已有课件、样板、候选、资源及旧接入记录均已归档或固定引用；当前发布数为 0，首个新单元为 L01 | [归档索引](docs/course-archive/README.md) · [当前课程入口](docs/course-v2/index.html) · [#36 验证](docs/architecture/reviews/2026-12-14-issue-36-course-archive-reset.md) |
| Markdown → LDS 预览 #37 | 固定 LDS Builder 仅供隔离预览。合成回归不证明真实首课通过 C01–C08 或单元 Gate B | [渲染契约](docs/markdown-render-contract.md) · [处理记录](docs/architecture/reviews/2026-12-14-issue-37-markdown-rendering.md) |
| 单课生产规范 | [S4–S8 主控与本地 CLI](docs/production/controller.md)。独立派工依赖 Codex，常驻执行器、正式发布链路和跨会话复现仍待验证或开发 | [生产契约](docs/production/README.md) · [MAR 领域规则](docs/production/domain.md) |
| 阶段标签 | 当前没有 `runtime-v2-*` 标签；固定 SHA 不因此失效，创建标签须独立授权 | [ADR-004](docs/architecture/adr/004-stage-baselines.md) |

## 阶段、详细设计、实现与课程状态

下表以 #21/#24 的 Design baseline 为目标规划。R1–R7 没有已批准详细 stage spec，没有实现或正式课程；单个增量通过也不等于整个阶段 Accepted。

| 阶段 | 详细设计 | 实现 / Gate A | 正式单元发布 | Gate B(stage) | 下一前置 |
| --- | --- | --- | --- | --- | --- |
| R0 | R0 spec 已确认 | **Accepted**，SHA `78be98ad43752c007767bf1e66d4d8bd3e09ab59` | 新一轮尚未发布；首个单元为 L01 | 未验收；旧 L01 单元记录仅保留在归档 | 后续增量与阶段教学综合验收独立授权 |
| R1a | Planned；无批准 stage spec | 无 | 无 | 无 | R0 + R1a 增量规格/ADR/授权 |
| R1b | Planned；无批准 stage spec | 无 | 无 | 无 | R1a + Provider/MCP 选型决策 |
| R2 | Planned；无批准 stage spec | 无 | 无 | 无 | R1a+b + State/Event 决策 |
| R3 | Planned；无批准 stage spec | 无 | 无 | 无 | R2 + HITL/内存 Store 决策 |
| R4a | Planned；无批准 stage spec | 无 | 无 | 无 | R3 + 事务 Store/schema/ACK 决策 |
| R4b | Planned；无批准 stage spec | 无 | 无 | 无 | R4a + intent/receipt/外部效果 fixture |
| R4c | Planned；无批准 stage spec | 无 | 无 | 无 | R4b + 单活接管/epoch/fencing 决策 |
| R5a | Planned；无批准 stage spec | 无 | 无 | 无 | R4c + Context/预算/摘要决策 |
| R5b | Planned；无批准 stage spec | 无 | 无 | 无 | R5a + Memory scope/store/generation 决策 |
| R6 | Planned；无批准 stage spec | 无 | 无 | 无 | R5b + R4c 所有权语义 + Scheduler/Observe 决策 |
| R7 | Planned；无批准 stage spec | 无 | 无 | 无 | R6 + Evaluation/Safety/Deployment/SLO 决策 |

## 课程发布与个人进度

| 项目 | 当前事实 | 证据 |
| --- | --- | --- |
| 新一轮 L01 候选 #38 | 原 Reviewed 仅留档。新流程的内容、构建、页面与独立交付结论分开记录，见[LDS v0.1.0 历史验收](docs/acceptance/L01/README.md)。未发布 | [候选](docs/course-v2/l01-candidate/content.md) · [原复核](docs/course-v2/l01-candidate/REVIEW.md) · [恢复规则](docs/production/domain.md#选课和恢复) |
| L01 预览升级 #39 | LDS v0.2.0 原预览的验收结论仅适用于运行 `mar39` 的页面。未发布 | [固定版验收索引](https://github.com/linko-zhao/mini-agent-runtime/blob/56570d45fceda180505244b9879dc6a68248202e/docs/acceptance/L01/v020/README.md) · [原页校验](docs/acceptance/L01/header/README.md#复验原预览) |
| L01 常驻标题栏 | 通用 LDS 标题栏接续预览，限隔离交付。新结果以 `docs/acceptance/L01/header/run.json` 为准。未发布 | [接续预览索引](docs/acceptance/L01/header/README.md) · [渲染契约](docs/markdown-render-contract.md) |
| 正式课程 | 新一轮已发布数为 0，首个单元为 L01；旧 L01 v1.0 的发布日期、版本和教学检查只在归档保留，不作为当前发布或 R0 全阶段 Gate B 证据 | [当前 manifest](docs/course-v2/manifest.json) · [旧 L01 Gate B 与首发记录](docs/course-archive/main-2026-12-14/course-v2/R0-Gate-B.md) |
| 理解掌握 | 不由发布状态推断，以学习者实际表现记录 | [Learning Plan](docs/refactoring/03-Learning-System-V2-Plan.md) |
| 个人实现 | 不属于 main 参考实现；在独立分支、fork 或 worktree 中进行 | [ADR-004](docs/architecture/adr/004-stage-baselines.md) |

## 共享工具链接入

当前课件生产由 MAR 在仓库内完成，不安装 Learning Toolkit、不启动 Worker/Reviewer CLI。Markdown 隔离构建使用 [固定 LDS 版本](docs/markdown-render-contract.md#本地构建与验证)，不替换历史页面。未来 Toolkit/LDS 重新评估、兼容性审查与升级按 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 单独授权。

[#28 的只读 Profile 候选、固定输入与兼容缺口](docs/course-archive/main-2026-12-14/course-v2/toolkit-profile/README.md)仅供历史回顾和后续重新评估，不是已采用的根 Profile 或当前生产前置。#34 的隔离试产报告同样保留为历史证据，不改变候选或发布状态。

## 自动化、归档与变更规则

- 自动化没有恢复、写 Runtime、创 Issue、发布或调整调度的通用授权。实际批准前不得写 Runtime、操作个人工作区或触发旧调度；本状态不声称已重新查询外部调度器。
- 归档 `archive/legacy-course-day34-2026-12-04`（`e3feaadaa0d013dc5e2785ab384a87a526ff6c8e`）与 `archive/pre-greenfield-reset-2026-12-04`（`63ae49f8d2ad2ea8ad74bfae35f6630ad496d972`）保持不变；既有 main 课件及外部隔离记录由 [课件归档索引](docs/course-archive/README.md) 单独保存。
- 工程或课程仓内事实变化时，在同一获准增量提交中更新本文件并链接新证据。隔离生产的中间状态只记入当次运行；同时保留历史验收记录，不把历史文档改写成当前状态。
- 日增量与发布授权、可写范围、失败暂停和冲突处理以 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) 为准；协作者入口见 [AGENTS](AGENTS.md)。
