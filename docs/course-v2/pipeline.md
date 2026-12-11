# Daily Learning Pipeline · 每日教学生成与发布工作流

状态：Issue #30 Design baseline｜适用：R0 后续正式单元与已验收日增量对应课程。当前能力、发布和授权以 [STATUS](../../STATUS.md) 为准；本文件不授予课件制作、发布、Runtime 实现、标签或调度权限。

规范来源：[Learning Plan](../refactoring/03-Learning-System-V2-Plan.md) · [Roadmap](../refactoring/04-Refactoring-Roadmap.md) · [TEACHING-GUIDE](../../TEACHING-GUIDE.md) · [DESIGN](../../DESIGN.md) · [Engineering Pipeline](../architecture/engineering/pipeline.md)。知识依赖只读 Learning Plan，工程事实只读 STATUS 与固定验收记录，发布事实只读 [manifest](manifest.json)；本文件不复制这些状态。

本流程负责 MAR 教学领域契约；采用 Toolkit 后，通用 Markdown author/review 及校验按 [MAR 与共享工具链](../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 执行。候选审查与构建不等于发布；接入前继续执行下列现有流程。

## 1. 一次只准备一个单元

每次生产只处理一个有明确知识依赖的单元。先从仓库根运行只读选择器，再核对独立授权；`ready` 只表示知识与工程证据就绪，不表示可以制作或发布。

```sh
python3 docs/course-v2/course_map.py check
python3 docs/course-v2/course_map.py next
```

开工输入必须齐全。缺项、相互矛盾或无法解析时只输出阻断原因，不创建占位课件。

| 输入 | 契约 |
| --- | --- |
| 选题 | `baseSha`（开工 main 的完整 40 位 SHA）、单元 ID、主题、单元类型、目标 stage、K ID、单元与知识前置、非目标 |
| 工程事实 | `sourceSha`（已验收阶段/增量或批准设计的完整 40 位 SHA）、验收/设计审查记录、源码路径/符号/行号、Scenario ID、实际命令/结果和未验证项 |
| 教学约束 | [TEACHING-GUIDE](../../TEACHING-GUIDE.md)、[DESIGN](../../DESIGN.md)、前置单元已讲范围及本单元增量 |
| 正式参照 | [L01](l01/index.html) v1.0、[样板审查](../samples/l01/REVIEW.md) 与 [首发记录](R0-Gate-B.md)；复用事实引用和验收深度，不复制正文或发布状态 |
| 权限 | 制作授权、发布授权、各自可写路径和确认记录；二者分别判断，不由本工作流或选择器授予 |

`baseSha` 用于检测并发冲突，`sourceSha` 用于冻结所讲行为，二者不得混用。完整 SHA 必须解析到提交；源码摘录必须来自 `sourceSha`，不能从移动后的工作树拼贴。

### 证据路线

| 路线 | 可用证据与能力标签 | 禁止表述 |
| --- | --- | --- |
| 已验收实现 | 固定阶段/增量 SHA、真实验收记录及适用 Scenario；只对该范围标 `tested` | 把单增量或浏览器模拟升级为整个阶段 Accepted |
| 研究/设计 | 已批准设计、来源和审查记录；标 `proposed`，交互仅作设计推演 | 把候选接口、目标架构或空实现写成已存在/已测试 |
| 纯理论/复盘 | 固定历史证据或已批准设计、无代码推演与理解验收；标 `simulation`/`proposed` | 为每课伪造 Go 改动、fixture 或新工程基线 |

对验收子里程碑，`sourceSha` 固定该增量验收提交，`evidence.gateA` 指向其日增量验收记录，不得借用整个阶段的 Gate A。当前 `course_map.py` 的 manifest 检查只支持 STATUS 中整个阶段 `Accepted`；未支持增量条目前，这类候选在发布一致性门禁阻断，由独立质量门禁 Issue 扩展机器契约。不得为绕过检查把未验收阶段改写成 Accepted。

工程测试失败、验收证据缺失或 source SHA 与行为不符时，停止本单元及所有依赖该能力的后续单元；不得在教学任务中修改 Runtime 来消除失败。已发布历史遇到新发现的证据问题时记录 Gap 并停止后续发布，修正或撤下仍需独立授权。

## 2. 候选交付物

获得制作授权后，使用[生成提示词](generation-prompt.md)产生一个候选单元。候选可以位于获批课程路径或独立工作树，但在发布前不得加入课程入口或 manifest，也不得改变 STATUS 的 Published 状态。

| 输出 | 必须包含 |
| --- | --- |
| 独立讲义 | 一个可离线阅读的 `index.html`；场景、前置、可检验目标、连续讲解、适用图示和本单元边界。以前置单元为已知条件，用短回顾和链接承接，不重新展开已充分讲解的内容 |
| 工程设计 | 讲义内默认展开的自然语言说明：关键结构体/接口的职责与字段理由，方法的输入输出、控制流和分支，数据所有者与接纳时机，正常/失败路径、取舍和局限 |
| 源码与伪代码 | 紧跟对应讲解的就近 `details`，默认折叠；真实摘录注明路径、符号、行号和完整 `sourceSha`，伪代码注明简化范围。关闭全部折叠区仍能复述设计与运行逻辑 |
| 实验与理解验收 | 稳定 Scenario ID、具体输入、先预测后揭示、关键快照/尝试次数/终止原因；模拟与真实 Go 或设计证据逐项对应。理解检查覆盖因果复述、运行推演、职责、故障和迁移中的适用项，至少一道无代码题，答案默认折叠 |
| 附件 | 必要的本地源码/设计摘录、隔离实践 fixture 和复跑说明；与固定来源逐字一致，使用现有共享 CSS/JS，不复制归档或旧课程资源 |
| 验证记录 | 来源审查、教学审查、实验对照、浏览器/可访问性/离线检查、真实命令/环境/退出码、未验证项、候选版本与后续依赖。未运行的检查明确保留为未验证 |

不要求每个单元都有 Go 实践或交互模拟；没有认知价值时不硬造。候选未通过来源与质量审查前，不得覆盖任何已发布文件。

## 3. 候选审查与发布前质量门禁

候选先审查，再申请发布。以下门禁是最低证据契约；[TEACHING-GUIDE](../../TEACHING-GUIDE.md#可重复质量门禁)定义统一的结构检查、人工审阅和浏览器验收命令。`check-course-structure.py` 与 `course_map.py` 只证明机器可检查的结构和事实一致，不证明正文教学质量或浏览器行为。

| 门禁 | 通过条件 |
| --- | --- |
| 来源与范围 | 授权和路径有效；主题、K ID、前置、stage、`sourceSha`、源码和 Scenario 一致；规划与实现标签无混淆 |
| 独立讲解 | 无源码时仍能理解结构/接口、方法控制流、所有权和失败边界；没有以前置课原文填充篇幅，没有提前讲授未授权能力 |
| 实验与理解 | 预测不泄题；模拟、附件、真实测试或设计推演的输入和结果一致；无 JavaScript 时核心内容仍可读 |
| 页面与资源 | 按 TEACHING-GUIDE/DESIGN 实测桌面、390px、键盘、无 JS、离线、本地资源、复制/下载和反馈；记录实际工具与缺口 |
| 发布一致性 | ID、顺序、版本、路径、完整 SHA、证据、课程入口、manifest 和 STATUS 的拟议变更相互一致；重复发布与冲突规则见下节 |

任一门禁未执行、失败或证据不足，结论都是 `blocked`，不得发布。失败记录保留实际输出；修复形成新候选后重新执行受影响门禁及发布一致性检查。

## 4. 发布事务与 manifest 规则

发布必须有独立授权。一次发布只接纳一个已验收候选，将单元文件、课程入口、manifest、发布/验证记录和 STATUS 作为同一原子变更审查；不创建标签，不修改个人工作区、归档或调度。

1. **重读基线**：确认当前 main、`baseSha`、STATUS、Learning Plan、manifest 和固定工程证据。main 已移动、同范围有并发改动或证据冲突时停止；在新基线重新审查候选后再发布，禁止强推或覆盖。
2. **构造期望状态**：从已审查候选生成 manifest 条目。新单元首个正式版本为 `1.0`；`id/order/stage/title/path/version/sourceSha` 与 Learning Plan 和讲义一致，`status` 只能为 `published`，`publishedOn` 是实际发布日期。
3. **核对相对路径与证据**：`path` 相对 manifest；`evidence.gateA/gateB/attachment` 指向存在且与 `sourceSha` 相符的记录/附件，`scenarios` 全部能在工程验收证据中找到。实践存在时才填写 `practice`，其契约、来源文件、命令和预期失败类别必须真实。
4. **发布前回读**：确认课程入口只出现一个对应链接，manifest 只出现已正式发布单元，STATUS 摘要与 manifest 一致。未发布候选不得为了“预留”而写入 manifest。
5. **发布后验证**：运行 `python3 scripts/check-course-structure.py` 和 `python3 docs/course-v2/course_map.py check`，回读最终 ID、版本、路径、SHA、证据和 STATUS，并再次检查幂等结果。任一失败即停止交付，按正常增量修正；不得把部分写入称为发布成功。

### 幂等与冲突

发布身份是 `(id, version)`，不是自然日或旧课程 COUNT。

| 重试/冲突 | 结果 |
| --- | --- |
| 同一 `(id, version)` 的讲义、附件、证据、入口和 manifest 期望状态逐字节一致 | 幂等 no-op；不新增副本，不改发布日期 |
| 同一 `(id, version)` 但任一内容、路径或证据不同 | 冲突，停止发布；先审查来源和质量，不覆盖已发布成果 |
| 已发布 ID 的新版本 | 只有明确修订范围和独立发布授权才可处理；保留历史记录，不以候选稿静默替换 |
| 不同 ID 使用相同路径/order，或 manifest 有条目但文件/证据缺失 | 状态不一致，停止发布并记录 Gap |
| 发布完成后重试整个操作 | 回读到完全相同期望状态后无新增变更 |

L01 v1.0、其 `sourceSha`、首发记录和两个历史归档保持不动；本工作流不重编号、不迁移也不回填 L02–L06 的发布信息。

## 5. 契约样例与边界

[Issue #30 验证记录](../architecture/reviews/2026-12-07-issue-30-learning-pipeline.md)以正式 L01 回验完整输入/输出，以选择器返回的下一单元 L02 演示 dry-run 和授权阻断。样例不是新课件，不构成 L02 制作或发布授权。

本工作流只定义生成、审查、发布和失败停止契约；不批量生成课程，不实现 Runtime，不恢复自动化。独立质量门禁的实现与验证见 [Issue #31 记录](../architecture/reviews/2026-12-07-issue-31-course-quality-gate.md)。后续自动化即使获准，也只能处理证据与内容版本均已批准且明确授权发布的单元，追上证据即暂停。
