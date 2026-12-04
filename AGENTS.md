# Mini Agent Runtime · AI 协作规范

## 当前状态（2026-12-04）

用户已确认 Runtime Architecture V2 与 Learning System V2 规划方向。本阶段仅执行历史归档、main 清理、规划文档入库、文档结构调整和过期 Issue 收尾。**尚未授权开始工程实施、正式课件制作或恢复课程自动化。**

- 历史归档：archive/legacy-course-day34-2026-12-04，固定 SHA e3feaadaa0d013dc5e2785ab384a87a526ff6c8e。
- 当前 examples 为 Day34 参考实现基线，并非目标 V2 Runtime。已有独立 runstate、Checkpoint/Recovery、HITL、Context/Memory 能力不得被描述为已接通。
- 原自动化任务「Agent Runtime 56 天学习」保持暂停；不得修改、删除、恢复或触发执行，除非用户以后明确授权。

## 必读与优先级

每项后续工作先核对最新 main SHA、实际源码/测试及相关范围，按下列规范处理：

1. 已确认架构决策及 [Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md)；重大变更须先以 ADR 明确原因和适用边界。
2. 当前真实源码、已验证行为与 [现有接口契约](examples/CONTRACTS.md)、[架构审计](docs/refactoring/01-Current-Architecture-Audit.md)。设计与实现有差距时明确标注，不以目标设计替代事实。
3. [Refactoring Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) 的实施依赖、架构演进与验收门禁；未来正式实施后以经批准的 ADR/ARCHITECTURE/CONTRACTS/EVOLUTION 与验收证据为准。
4. [Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) 的独立知识体系、课程与阶段映射；在相应架构基线通过验收后，才生成实际能力教学。
5. [DESIGN.md](DESIGN.md) 保留视觉和交互基线；新教材组织、章节结构、HTML、CSS/JS 不继承旧课件设计，正式样板待另行实施及审查。

详细文档及状态见 [规划入口](docs/refactoring/README.md)。规划原文描述编写时的审计状态；用户本次批准的归档、清理动作及阶段状态由 README 和本文件记录。

## 代码与文档工作边界

- 根 internal/、cmd/ 是学习者成果，未经独立明确授权不得修改。examples/ 是参考实现，禁止两套实现混用类型。当前归档阶段不改变 Go 源码、测试、go.mod 或 go.sum。
- 后续 Project A 需用户另行授权启动；按 A00–A63 逐步进行，先建立测试基线、确认 ADR，再迁移执行控制。不得一次性重写或增加并行 Agent Loop、权威状态、独立主模型调用入口。
- Project B 采用 Greenfield。旧课件和附件在归档分支，只能用于核对历史覆盖和学习迁移，不能用于新设计或新课架构事实。新课程绝不重新使用旧日更任务提示词。
- 禁止把课程生成当作架构改动授权；未实现能力只能标注为规划/模拟，不能以空接口、纯函数单测或临时宿主宣称主链路已集成。
- 代码或教材交付必须记录实际 SHA、命令、测试结果和未验证项；普通/race 及适用集成场景是后续架构验收条件。竞态环境不足不得报告通过。
- 变更前读取最新 main 与相关文件，限制范围，保留并发修改；禁止强推、改写历史或自行移动归档分支。提交前检查 diff 与受保护路径。

## 项目依赖与暂停条件

Project A：审计 → 执行边界 → 单一 Driver/RunState → HITL/恢复 → Context/Memory → R0–R5 验收。R6/R7 按后续阶段演进。

Project B：独立课程知识体系 → 对应已验收源码 → 新样板 → 学习者确认 → Bridge/进度迁移 → 审核新自动化方案。

每日任务仅能在 Roadmap 的联合恢复门禁全部满足且用户明确授权后恢复。发布、掌握和工程实现三种进度必须独立；历史 Day34 保留，不按暂停日历跳跃，不重置学习进度。
