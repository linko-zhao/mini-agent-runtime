# Mini Agent Runtime · AI 协作规范

## 当前状态与授权

当前工程能力、课程发布、详细设计与自动化授权以 [STATUS.md](STATUS.md) 为唯一汇总入口；固定 SHA 的源码、测试与验收记录是具体证据。R1–R7 的目标/候选设计不等于详细 stage spec 或实现。后续工程、课件、阶段标签和自动化分别授权。R0 的历史启动授权见 [R0-T0 确认记录](docs/architecture/stages/R0-T0.md)，不得据此推定后续授权。

- 历史档案 archive/legacy-course-day34-2026-12-04，SHA e3feaadaa0d013dc5e2785ab384a87a526ff6c8e。
- 首次清理快照 archive/pre-greenfield-reset-2026-12-04，SHA 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。
- 两份归档分支不得被后续自动化更新、删除或覆盖；既有 main 课件的本地副本、原路径与外部隔离记录统一从 [课件归档索引](docs/course-archive/README.md) 进入。
- 新一轮课程从 L01 开始。首课隔离预览与历史回读从 [L01 冻结基线](docs/acceptance/L01/README.md)进入，发布只查现行 [manifest](docs/course-v2/manifest.json)。归档状态不进入新进度。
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

在全新 Codex 会话中使用[一句话入口和主控提示词](docs/production/prompts.md#新会话一句话入口)。收到生产或恢复请求后，作为唯一主控依次读取[单课生产契约](docs/production/README.md)、[MAR 领域规则](docs/production/domain.md)、提示词、[记录契约](docs/production/records.md)及其模式和[渲染契约](docs/markdown-render-contract.md)。先查实际授权、最新 main 和持久化记录，按最早失效点恢复。指定课号只处理该课，不换课、不顺延；获准顺序生产时按课程依赖逐课处理，止于本次授权边界。不得依赖旧会话或外部工具包。

生产生命周期、判定与回退只按单课生产契约。每项实质任务、每次整改和每席复审均派全新空白上下文的独立子 Agent。脚本由相应子 Agent 实跑，主控不得代审。按[教学规范](TEACHING-GUIDE.md)核对专业门禁，预授权内自动推进，无需逐课人工确认。资源、权限或证据不足时按契约保留断点和阻断原因。

L03 起按[日常生产规范](docs/production/README.md#l03-起的个人课件归档)在仓外隔离构建，独立验收后将个人课件保存到 `lessons/<lesson-id>/`，在同一候选 PR 更新根 `index.html`。保留历史归档和公开发布记录。

按 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md)分别核对制作、发布和调度授权。默认按 V3 交付个人学习版（Toolkit 增强单文件和完整原件包），只备课时显式选 content。历史控制器写操作须加 `--legacy`。课程生产不写 Runtime、个人工作区、归档或调度。无发布授权不写正式路径。按[主控执行手册](docs/production/controller.md)使用本地 CLI，独立派工需 Codex 主控。共享工具链接入变更另按 [MAR 与共享工具链](docs/refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 执行。
