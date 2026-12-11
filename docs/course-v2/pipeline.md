# MAR 教学领域契约与发布适配

状态：Issue #30 Design baseline｜适用：R0 后续正式单元与已验收日增量对应课程。当前能力、发布和授权以 [STATUS](../../STATUS.md) 为准；本文件不授予课件制作、发布、Runtime 实现、标签或调度权限。

规范来源：[Learning Plan](../refactoring/03-Learning-System-V2-Plan.md) · [Roadmap](../refactoring/04-Refactoring-Roadmap.md) · [TEACHING-GUIDE](../../TEACHING-GUIDE.md) · [DESIGN](../../DESIGN.md) · [Engineering Pipeline](../architecture/engineering/pipeline.md)。知识依赖只读 Learning Plan，工程事实只读 STATUS 与固定验收记录，发布事实只读 [manifest](manifest.json)；本文件不复制这些状态。

本契约由 MAR 定义选题、Runtime 事实、教学深度、专业接受和正式发布。共享 Markdown author/review、Source Schema、Validator、资源安全与有限修订由 Learning Toolkit 承担；版本锁及 CI 见 Toolkit [#18](https://github.com/linko-zhao/learning-toolkit/issues/18)、[#19](https://github.com/linko-zhao/learning-toolkit/issues/19)、[#20](https://github.com/linko-zhao/learning-toolkit/issues/20)。本文件只定义适配；MAR 实际接入及新课试产由 [#34](https://github.com/linko-zhao/mini-agent-runtime/issues/34) 独立授权和验收。现有 MAR 候选与 [#31 门禁](../../TEACHING-GUIDE.md#可重复质量门禁) 不因本契约迁移或失效。

Toolkit 未获批准接入、或接入验证失败时，已独立授权的 HTML 候选继续走[既有 HTML 制作入口](generation-prompt.md)与 #31，不将 HTML 当作新的 Markdown 源。

## 1. 一次只准备一个单元

每次生产只处理一个有明确知识依赖的单元。先从仓库根运行只读选择器，再核对独立授权；`ready` 只表示知识与工程证据就绪，不表示可以制作或发布。

```sh
python3 docs/course-v2/course_map.py check
python3 docs/course-v2/course_map.py next
```

开工输入必须齐全。缺项、相互矛盾或无法解析时只输出阻断原因，不创建占位课件。

| 输入 | 契约 |
| --- | --- |
| 选题 | `baseSha`（开工 main 的完整 40 位 SHA）、单元 ID、主题、单元类型、目标 stage、K ID、知识与单元前置、可验收目标、非目标。以 [#28 选择器与 Profile 投影](toolkit-profile/README.md) 为准，不另存事实。 |
| 工程事实 | `sourceSha`（已验收阶段/增量或批准设计的完整 40 位 SHA）、[#29 工程交接](../architecture/engineering/pipeline.md#6-机器可检查交接) 与原验收/设计记录、源码路径/符号/行号、结构体与接口职责及方法调用方向；Scenario ID、输入、实测命令/环境/结果、证据等级和限制。 |
| 教学约束 | [TEACHING-GUIDE](../../TEACHING-GUIDE.md) 定义专业讲解与实验，[DESIGN](../../DESIGN.md) 约束适用的页面表现；记录前置单元已讲范围与本单元增量。 |
| 正式参照 | 从 manifest 定位 [L01](l01/index.html) v1.0 及其 [首发记录](R0-Gate-B.md)；复用事实引用与验收深度，不复制正文或发布状态。 |
| 权限 | 制作授权、发布授权、各自可写路径和确认记录；二者分别判断，不由本工作流或选择器授予 |

`baseSha` 用于检测并发冲突，`sourceSha` 用于冻结所讲行为，二者不得混用。完整 SHA 必须解析到提交；源码摘录必须来自 `sourceSha`，不能从移动后的工作树拼贴。

制作获批后，操作者按 [Profile 交接](toolkit-profile/README.md#交给-toolkit-的输入) 在同一隔离快照读取规范、准备固定来源并交给已批准的 Toolkit 版本。缺证据、知识前置不成立或授权不明时，不启动 author。现有选择器只认已发布的单元前置；Toolkit 内已批准的 Markdown 前置不是 Published，不得用它绕过选择器。#34 若要连续生产，需单独验证 Markdown 前置如何与 MAR 选题接合。

### 证据路线

| 路线 | 可用证据与能力标签 | 禁止表述 |
| --- | --- | --- |
| 已验收实现 | 固定阶段/增量 SHA、真实验收记录及适用 Scenario；只对该范围标 `tested` | 把单增量或浏览器模拟升级为整个阶段 Accepted |
| 研究/设计 | 已批准设计、来源和审查记录；标 `proposed`，交互仅作设计推演 | 把候选接口、目标架构或空实现写成已存在/已测试 |
| 纯理论/复盘 | 固定历史证据或已批准设计、无代码推演与理解验收；标 `simulation`/`proposed` | 为每课伪造 Go 改动、fixture 或新工程基线 |

课型仍用 [Learning Plan §5.1](../refactoring/03-Learning-System-V2-Plan.md#51-单元类型与可变结构)，不另设枚举。纯理论以原理型讲解和无代码推演为主；工程设计以架构设计型比较不变量和取舍；运行机制／代码实现解释固定源码，需动手时用工程实践型；实验或故障研究用真实 Scenario 区分预期、实测与模拟；综合复盘贯穿已有证据，不要求新增 Go。课型不赋予证据等级。

对验收子里程碑，`sourceSha` 固定该增量验收提交，`evidence.gateA` 指向其日增量验收记录，不得借用整个阶段的 Gate A。当前 `course_map.py` 的 manifest 检查只支持 STATUS 中整个阶段 `Accepted`；未支持增量条目前，这类候选在发布一致性门禁阻断，由独立质量门禁 Issue 扩展机器契约。不得为绕过检查把未验收阶段改写成 Accepted。

工程测试失败、验收证据缺失或 source SHA 与行为不符时，停止本单元及所有依赖该能力的后续单元；不得在教学任务中修改 Runtime 来消除失败。已发布历史遇到新发现的证据问题时记录 Gap 并停止后续发布，修正或撤下仍需独立授权。

## 2. Markdown 候选契约

用固定安装的 [lesson-author、Validator 与独立 lesson-review](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/README.md#lesson-author)，按 Toolkit [单课闭环](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/spec/lesson-workflow-v1.md)执行。下表只定义 MAR 必须交付的语义；文件格式、摘要与报告结构以 [Lesson Source](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/spec/lesson-source-v1.md) 为准。输出写获批的隔离候选/运行目录，不写正式课程目录、入口、manifest 或 STATUS。

| 输出 | MAR 所需证据 |
| --- | --- |
| 独立 Markdown 正文和元数据 | 可直接阅读工程问题、前置、可检验目标与新增机制；元数据映射课号、课型和单元前置；K ID、stage、`sourceSha`、能力等级与范围随来源/专业审查可追溯。 |
| 来源索引与附件 | 固定 SHA、路径、符号、行号、Scenario 与适用证据级别；必要的源码、设计、fixture 和复跑说明用声明附件或固定来源链接。Markdown 不嵌入完整实现；若后续构建 HTML，具体源码和伪代码须就近、默认折叠。 |
| 实验与理解验收 | [实验契约](../../TEACHING-GUIDE.md#实验契约)要求输入、预测、可观察结果及对照证据；至少一道无代码迁移题。无认知价值时不硬造交互或 Go 练习。 |
| 独立审查记录 | Toolkit 交付通用 review；MAR 另记录专业判断、各自绑定的候选摘要、审核者、实际命令/环境/退出码、未验证项与阻断原因。 |

## 3. MAR 专业审查

| 层 | 判断与写入 |
| --- | --- |
| Toolkit 通用校验与独立 review | 负责 Source/Schema、资源安全、可读性、教学结构、来源/证据完整性及通用修订；其通过只证明 Toolkit Reviewed。 |
| MAR 专业验收 | 由 MAR 维护者按 [教学规范](../../TEACHING-GUIDE.md)核对本课阶段与 K ID、知识/单元前置、Runtime 控制权和生命周期、固定 SHA 与源码/摘录/调用关系、Scenario 的输入到结果能否复现及证据等级是否准确。关掉或不打开源码证据，仍须能复述设计并推演失败。结论与实际证据记入该候选的 MAR 审查记录，不重复 Schema 校验或通用评审打分。 |
| #31 质量回归 | 复用[现有门禁](../../TEACHING-GUIDE.md#可重复质量门禁)验证已发布集合、固定源码和页面表现。已有 HTML 检查适用于正式课程及其隔离预览，不拿它当 Markdown Source Validator；桌面/390px、键盘、离线和可访问性等发布前实测待有页面再运行。 |

内容按 **Draft → Toolkit Reviewed → MAR Content Accepted（Content Ready）** 记录。维护者须确认通用 `pass`、MAR 专业检查均通过且指向**同一**候选摘要。使用闭环时，MAR 审查还需记录确切的 Reviewed `result_sha256`，由获授权所有者从可信环境执行 `lesson-approve --expect <result_sha256>`（完整调用见上游单课闭环）。该批准在运行目录生成独立的 `content-ready.json`，不改已审查候选元数据，不由 worker 或 Toolkit 自动晋级。候选字节、原证据、前置或基线变化后，旧结论不可复用，先停并重新审查。失败、缺核心证据或并发冲突都不推进正式进度。

**Built / Published 是独立交付状态。** 未构建 HTML 不阻塞 Markdown Content Ready；Built 仅记录对应候选版本的产物，不授予发布。发布前须完成对应的页面及发布一致性门禁，任一适用检查未执行、失败或证据不足即停止。

## 4. 发布事务与 manifest 规则

发布必须有独立授权。一次发布只接纳一个已验收候选，将单元文件、课程入口、manifest、发布/验证记录和 STATUS 作为同一原子变更审查；不创建标签，不修改个人工作区、归档或调度。

1. **重读基线**：确认当前 main、`baseSha`、STATUS、Learning Plan、manifest 和固定工程证据。main 已移动、同范围有并发改动或证据冲突时停止；在新基线重新审查候选后再发布，禁止强推或覆盖。
2. **构造期望状态**：从 MAR Content Ready 且通过发布前门禁的候选生成 manifest 条目。新单元首个正式版本为 `1.0`；`id/order/stage/title/path/version/sourceSha` 与 Learning Plan 和讲义一致，`status` 只能为 `published`，`publishedOn` 是实际发布日期。
3. **核对相对路径与证据**：`path` 相对 manifest；`evidence.gateA` 指向固定工程验收，`evidence.gateB` 指向对应版本的单元教学/发布验收并引用内容审查和页面实测，`evidence.attachment` 是已验收附件。路径须存在且与本版本和 `sourceSha` 一致，`scenarios` 全部能在工程验收证据中找到。实践存在时才填写 `practice`，其契约、来源文件、命令和预期失败类别必须真实。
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

见 [L01 正式发布回验、L02 Markdown 交接 dry-run 与阻断验证](../architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md)。历史 [HTML 工作流验收](../architecture/reviews/2026-12-07-issue-30-learning-pipeline.md)保留原时点，不作为 Toolkit 接入或新课验收证据。

本契约不批量生成课程、不实现 Runtime、不恢复自动化。后续自动化即使获准，也只能处理证据与内容版本均已批准且明确授权发布的单元，追上证据即暂停。
