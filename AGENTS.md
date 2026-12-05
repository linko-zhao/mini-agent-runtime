# Mini Agent Runtime · AI 协作规范

## 当前阶段（2026-12-05）

用户已选择 Greenfield：原课件、学习者代码、参考实现与旧模块均归档并从 main 清理；R0 设计已确认，用户已授权实施 [R0 规格](docs/architecture/stages/R0.md) 范围内的 Go 工程、测试和 CI。阶段标签、正式课件、后续阶段和自动化分别授权。见 [R0-T0 确认记录](docs/architecture/stages/R0-T0.md)。

- 历史档案 archive/legacy-course-day34-2026-12-04，SHA e3feaadaa0d013dc5e2785ab384a87a526ff6c8e。
- 首次清理快照 archive/pre-greenfield-reset-2026-12-04，SHA 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。
- 两份归档不得被后续自动化更新、删除或覆盖。
- 原「Agent Runtime 56 天学习」自动化保持暂停；未经授权不得修改、删除、恢复或触发。

## 规范与事实优先级

1. 已确认 [ADR](docs/architecture/adr/README.md) 与 [Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md)：单一 Driver、权威 State、真实行为与渐进式演进；重大变更通过 ADR。
2. 当前源码、真实验证行为及批准的阶段规格、验收记录；计划与事实差异必须明确。当前实施以 [R0 规格](docs/architecture/stages/R0.md) 为准，目标架构中的完整接口不得提前实施。
3. [Greenfield Implementation Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) 的阶段依赖、安全与验收门禁。
4. [Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) 的独立知识体系、单元与阶段映射。不设固定 56 单元/每阶段七节约束；新正式发布从 L01 开始。
5. [DESIGN.md](DESIGN.md) 的视觉与交互基线；不可因此强制沿用旧课件内容组织、六章节、模板、CSS/JS。

[历史审计](docs/refactoring/01-Current-Architecture-Audit.md) 仅记录归档前源代码及测试局限，不代表当前实现，也不是新接口或课程设计依据。

## 工程边界

- 独立从零构建 canonical Runtime。禁止将归档中的 Go 源码、旧 tests、Go module、旧 API 兼容层、旧教学附件复制或恢复到 main。
- R0 使用一个根 go.mod 与 cmd/internal/integration，按 R0–R7 的真实需求逐步增加包；不提前建空接口、每日 module 或按天/周并行 Runtime。
- main 只保留一套参考实现。个人学习代码位于独立个人分支、fork 或 worktree，自动化不得操作个人工作区；练习使用固定阶段 SHA 的隔离契约与新 fixtures。
- 新实现按已验收阶段逐步演进：唯一执行入口、唯一主模型调用、明确状态所有权、外部副作用、恢复与预算。R0/R1 局部运行事实，R2 才显式 State；安全逐期演进。每次改动从工程问题、决策、行为契约、测试场景推导。
- 每阶段验收须使用真实 Go 工具链与适用的普通/race/vet/集成故障测试，记录命令、环境、SHA、真实结果与未验证项。
- 新模块只有单测通过而未接入主链路时必须标注；不得把计划、教学模拟或空接口宣称为实现。
- 变更前核对最新 main SHA 与相关范围；禁止强推、改写历史、自动移动归档或已验收标签。

## 课程与自动化

课件写作、源码与实验凭证、理解验收及生成质量门禁遵循 [TEACHING-GUIDE.md](TEACHING-GUIDE.md)。发布授权与 Gate B 依路线图执行。

Project A 与 B 采用阶段滚动交付：每阶段 Gate A 验收并固定完整 SHA，再以该基线实施课程 Gate B；后一工程阶段获准后可与当前阶段学习并行，不等待 R0–R5 总完成。禁止以旧代码/课件、原 Day34 日序或 old COUNT 推导新教学内容及进度；历史学习经验只作为个人复习背景。

新课程发布、理解掌握、个人实现三进度独立。用户确认新样板、明确 L01 起点、通过联合恢复门禁和人工首发后，才可在以后单独授权恢复或调整自动化。课程必须基于对应工程阶段的验收证据。自动化只推进已验收阶段，追上工程则暂停，不擅自实现或发布。
