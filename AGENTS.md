# Mini Agent Runtime · AI 协作规范

## 当前状态与授权

当前工程能力、课程发布、详细设计与自动化授权以 [STATUS.md](STATUS.md) 为唯一汇总入口；固定 SHA 的源码、测试与验收记录是具体证据。R1–R7 的目标/候选设计不等于详细 stage spec 或实现。后续工程、课件、阶段标签和自动化分别授权。R0 的历史启动授权见 [R0-T0 确认记录](docs/architecture/stages/R0-T0.md)，不得据此推定后续授权。

- 历史档案 archive/legacy-course-day34-2026-12-04，SHA e3feaadaa0d013dc5e2785ab384a87a526ff6c8e。
- 首次清理快照 archive/pre-greenfield-reset-2026-12-04，SHA 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。
- 两份归档分支不得被后续自动化更新、删除或覆盖；既有 main 课件的本地副本、原路径与外部隔离记录统一从 [课件归档索引](docs/course-archive/README.md) 进入。
- 新一轮课程从空 manifest 和 L01 开始；旧 Published、Draft、Reviewed 只留在归档，不进入当前发布进度。
- 原「Agent Runtime 56 天学习」自动化保持暂停；未经授权不得修改、删除、恢复或触发。

## 规范与事实优先级

1. 当前源码、真实验证行为、固定 SHA 的验收记录及 [STATUS.md](STATUS.md)。STATUS 是当前状态索引，不替代源码证据；计划与事实差异必须记录 Gap，不能静默改写历史。
2. 已确认 [ADR](docs/architecture/adr/README.md) 与 [Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md)：单一 Driver、权威 State、真实行为与渐进式演进；重大变更通过 ADR。目标/候选契约不得提前当作实现。
3. 已批准的阶段/日增量规格与 [Greenfield Implementation Roadmap](docs/refactoring/04-Refactoring-Roadmap.md)：前置依赖、可写范围、独立授权、安全、验证、Gate A/B 和失败暂停。
4. [Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) 的独立知识体系、单元与阶段映射。不设固定 56 单元/每阶段七节约束；新正式发布从 L01 开始，已发布 ID 不重编号。
5. [DESIGN.md](DESIGN.md) 是现有 MAR 页面的视觉与交互基线，不是共享设计系统的副本；通用表现层与 MAR 教学语义的边界见 Roadmap。

[历史审计](docs/refactoring/01-Current-Architecture-Audit.md) 仅记录归档前源代码及测试局限，不代表当前实现，也不是新接口或课程设计依据。

## 工程边界

- 独立从零构建 canonical Runtime。禁止将归档中的 Go 源码、旧 tests、Go module、旧 API 兼容层、旧教学附件复制或恢复到 main。
- 使用一个根 go.mod 与 cmd/internal/integration，按 R0–R7 的真实需求逐步增加包；不提前建空接口、每日 module 或按天/周并行 Runtime。
- main 只保留一套参考实现。个人学习代码位于独立个人分支、fork 或 worktree，自动化不得操作个人工作区；练习使用固定阶段 SHA 的隔离契约与新 fixtures。
- 新实现按已验收阶段逐步演进：唯一执行入口、唯一主模型调用、明确状态所有权、外部副作用、恢复与预算。R0/R1 局部运行事实，R2 才显式 State；安全逐期演进。每次改动从工程问题、决策、行为契约、测试场景推导。
- 每阶段验收须使用真实 Go 工具链与适用的普通/race/vet/集成故障测试，记录命令、环境、SHA、真实结果与未验证项。
- 新模块只有单测通过而未接入主链路时必须标注；不得把计划、教学模拟或空接口宣称为实现。
- 变更前核对最新 main SHA 与相关范围；禁止强推、改写历史、自动移动归档或已验收标签。

## 课程与自动化

课件选题、Markdown 写作、来源/附件检查与阅读复核统一从 [MAR 课程生产流程](docs/course-v2/pipeline.md) 进入；专业讲解、源码与实验凭证、理解验收及质量门禁遵循 [TEACHING-GUIDE.md](TEACHING-GUIDE.md)。当前流程不依赖 Learning Toolkit。新一轮尚无 Published 单元，旧课只从[归档索引](docs/course-archive/README.md)读取。发布授权与 Gate B 依路线图执行。

编写 Markdown 渲染输入、维护构建器或生成 LDS 隔离预览时，使用 [Markdown 渲染契约](docs/markdown-render-contract.md)；构建不替代专业复核或发布授权。

开工前按 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) 核对前置、独立授权和可写路径；遇到验证失败、基线变化或冲突按该文暂停。只有重新评估 Toolkit Profile、共享 UI 或版本升级时，才需查阅历史兼容候选及 [MAR 与共享工具链](docs/refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链)；正式清单写入始终需要独立发布授权。

自动化未获明确恢复授权前不写 Runtime、不操作个人工作区、不触发旧调度。获准后也只处理已验收且明确发布授权的单元，追上证据即暂停，不擅自实现、创 Issue 或发布；日增量通过不自动获得阶段或发布授权。
