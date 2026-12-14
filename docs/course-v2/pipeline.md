# MAR 课程生产、专业复核与发布流程

状态：Issue #30 Design baseline；Issue #35 将当前课件生产切回仓库内流程。适用：R0 后续正式单元与已验收日增量对应课程。当前能力、发布和授权以 [STATUS](../../STATUS.md) 为准；本文件不授予课件制作、发布、Runtime 实现、标签或调度权限。

规范来源：[Learning Plan](../refactoring/03-Learning-System-V2-Plan.md) · [Roadmap](../refactoring/04-Refactoring-Roadmap.md) · [TEACHING-GUIDE](../../TEACHING-GUIDE.md) · [DESIGN](../../DESIGN.md) · [Engineering Pipeline](../architecture/engineering/pipeline.md)。知识依赖只读 Learning Plan，工程事实只读 STATUS 与固定验收记录，发布事实只读 [manifest](manifest.json)；本文件不复制这些状态。

当前流程由 MAR 完成选题、Markdown 写作、来源检查、独立阅读复核和正式发布，只需要本仓 Git 历史、Python 标准库及适用的 Go 工具链，不安装 Learning Toolkit，也不启动 Worker、Reviewer CLI。Toolkit Profile、试产报告和通用 author/review 仅保留为[历史入口](#5-历史入口与边界)，重新评估须独立立项。

## 1. 一次只准备一个单元

每次生产只处理一个有明确知识依赖的单元。先从仓库根运行只读选择器，再核对独立授权；`ready` 只表示知识与工程证据就绪，不表示可以制作或发布。

```sh
python3 docs/course-v2/course_map.py check
python3 docs/course-v2/course_map.py next
```

开工输入必须齐全。缺项、相互矛盾或无法解析时只输出阻断原因，不创建占位课件。

| 输入 | 契约 |
| --- | --- |
| 选题 | `baseSha`（开工 main 的完整 40 位 SHA）、单元 ID、主题、单元类型、目标 stage、K ID、知识与单元前置、可验收目标、非目标。以 [Learning Plan §4.3 与选择器输出](../refactoring/03-Learning-System-V2-Plan.md#43-工程证据映射与状态契约) 为准，不另存事实。 |
| 工程事实 | `sourceSha`（已验收阶段/增量或批准设计的完整 40 位 SHA）、[#29 工程交接](../architecture/engineering/pipeline.md#6-机器可检查交接) 与原验收/设计记录、源码路径/符号/行号、结构体与接口职责及方法调用方向；Scenario ID、输入、实测命令/环境/结果、证据等级和限制。 |
| 教学约束 | [TEACHING-GUIDE](../../TEACHING-GUIDE.md) 定义专业讲解与实验，[DESIGN](../../DESIGN.md) 约束适用的页面表现；记录前置单元已讲范围与本单元增量。 |
| 历史参照 | 从[归档 manifest](../course-archive/main-2026-12-14/course-v2/manifest.json)定位旧 [L01](../course-archive/main-2026-12-14/course-v2/l01/index.html) v1.0 及其[首发记录](../course-archive/main-2026-12-14/course-v2/R0-Gate-B.md)；只复用事实引用与验收深度，不复制正文或历史发布状态。当前新课只读现行 manifest。 |
| 权限 | 制作授权、发布授权、各自可写路径和确认记录；二者分别判断，不由本工作流或选择器授予 |

`baseSha` 用于检测并发冲突，`sourceSha` 用于冻结所讲行为，二者不得混用。完整 SHA 必须解析到提交；源码摘录必须来自 `sourceSha`，不能从移动后的工作树拼贴。

选择器返回 `blocked` 时按 `blockers` 定位，不绕过阻断：缺固定源码或 Scenario 时回到 #29 的工程交接和原验收记录，必要时另立工程任务；缺单元先修时先完成并正式发布先修，不手工改 manifest；`baseSha` 已移动或证据相互矛盾时停止，在新基线重新选题。`none` 不自动分配新课号。可用 `python3 docs/course-v2/course_map.py next K4` 检查指定知识主题及其传递前置。

### 证据路线

| 路线 | 可用证据与能力标签 | 禁止表述 |
| --- | --- | --- |
| 已验收实现 | 固定阶段/增量 SHA、真实验收记录及适用 Scenario；只对该范围标 `tested` | 把单增量或浏览器模拟升级为整个阶段 Accepted |
| 研究/设计 | 已批准设计、来源和审查记录；标 `proposed`，交互仅作设计推演 | 把候选接口、目标架构或空实现写成已存在/已测试 |
| 纯理论/复盘 | 固定历史证据或已批准设计、无代码推演与理解验收；标 `simulation`/`proposed` | 为每课伪造 Go 改动、fixture 或新工程基线 |

课型仍用 [Learning Plan §5.1](../refactoring/03-Learning-System-V2-Plan.md#51-单元类型与可变结构)，不另设枚举。纯理论以原理型讲解和无代码推演为主；工程设计以架构设计型比较不变量和取舍；运行机制／代码实现解释固定源码，需动手时用工程实践型；实验或故障研究用真实 Scenario 区分预期、实测与模拟；综合复盘贯穿已有证据，不要求新增 Go。课型不赋予证据等级。

对验收子里程碑，`sourceSha` 固定该增量验收提交，`evidence.gateA` 指向其日增量验收记录，不得借用整个阶段的 Gate A。当前 `course_map.py` 的 manifest 检查只支持 STATUS 中整个阶段 `Accepted`；未支持增量条目前，这类候选在发布一致性门禁阻断，由独立质量门禁 Issue 扩展机器契约。不得为绕过检查把未验收阶段改写成 Accepted。

工程测试失败、验收证据缺失或 source SHA 与行为不符时，停止本单元及所有依赖该能力的后续单元；不得在教学任务中修改 Runtime 来消除失败。已发布历史遇到新发现的证据问题时记录 Gap 并停止后续发布，修正或撤下仍需独立授权。

## 2. 写作 Markdown 并检查来源与附件

制作获批后，在获批候选目录写一份可独立阅读的 `content.md`，例如 `docs/course-v2/l01-candidate/content.md`。目录名不取得发布状态；不写正式课程入口、manifest 或 Published 状态，也不需要 `lesson-source.json`、Toolkit 运行目录或外部服务。

| 输出 | MAR 所需证据 |
| --- | --- |
| Markdown 正文与单元信息 | 开头记录课号、K ID、课型、stage、`baseSha`、`sourceSha`、单元前置和能力等级；正文给出工程问题、前置、可检验目标、机制推导、正常/失败路径和局限。 |
| 来源索引与附件 | 正文设「来源与附件」章节。真实源码用本仓 GitHub 的完整 40 位 SHA 行号链接，例如 `https://github.com/linko-zhao/mini-agent-runtime/blob/<sourceSha>/internal/runtime/protocol.go#L1-L20`；验收记录、设计证据和声明附件使用相对 Markdown 链接。附件放同一获批候选目录，不用移动分支代替固定来源。 |
| 实验与理解验收 | [实验契约](../../TEACHING-GUIDE.md#实验契约)要求输入、预测、可观察结果及对照证据；至少一道无代码迁移题。无认知价值时不硬造交互或 Go 练习。 |
| 独立复核记录 | 在获批的 `REVIEW.md` 或候选审查记录中写明候选 SHA-256、审核者、`baseSha`/`sourceSha`、实际命令/环境/退出码、修订、未验证项与阻断原因。 |

每次写作或修订后，在仓库根运行（将示例路径换成本次获批文件；有独立复核记录时一并列出）：

```sh
python3 scripts/check-course-structure.py --markdown \
  docs/course-v2/l01-candidate/content.md \
  docs/course-v2/l01-candidate/REVIEW.md
python3 docs/course-v2/course_map.py check
```

Markdown 模式检查代码外的行内链接/图片及同页答案锚点，核对本地目标、声明附件是否存在，以及本仓源码链接是否使用可解析的完整 commit SHA、blob 路径和有效单行/区间行号；支持嵌套标签与含括号文件名，不访问网络，不检查外部网站可达性。自动通过不证明源码摘录语义、Scenario 结论或教学质量正确，也不代替下节人工复核。

## 3. MAR 阅读复核与质量门禁

| 层 | 判断与写入 |
| --- | --- |
| 仓库自动检查 | 上述 Markdown 检查负责链接、附件和固定来源可解析性；`course_map.py check` 负责知识/工程/发布事实的一致性。 |
| MAR 阅读复核 | 由未代写本节结论的复核者按 [教学规范](../../TEACHING-GUIDE.md)核对本课阶段与 K ID、知识/单元前置、Runtime 控制权和生命周期、固定 SHA 与源码/摘录/调用关系、Scenario 的输入到结果能否复现及证据等级是否准确。关掉或不打开源码证据，仍须能复述设计并推演失败。结论与实际证据记入该候选复核记录。 |
| #31 质量回归 | 复用[现有门禁](../../TEACHING-GUIDE.md#可重复质量门禁)验证已发布集合、固定源码和页面表现。HTML 检查适用于正式课程及其隔离预览，不拿它当 Markdown 语义审查；桌面/390px、键盘、离线和可访问性等发布前实测待有页面再运行。 |

内容按 **Draft → Reviewed → Content Ready** 记录。维护者须确认阅读复核和适用的自动检查通过且指向**同一**候选 SHA-256。候选字节、原证据、前置或基线变化后，旧结论不可复用，先停并重新审查。失败、缺核心证据或并发冲突都不推进正式进度。

**Built / Published 是独立交付状态。** 未构建 HTML 不阻塞 Markdown Content Ready；Built 仅记录对应候选版本的产物，不授予发布。发布前须完成对应的页面及发布一致性门禁，任一适用检查未执行、失败或证据不足即停止。

## 4. 发布事务与 manifest 规则

发布必须有独立授权。一次发布只接纳一个已验收候选，将单元文件、课程入口、manifest、发布/验证记录和 STATUS 作为同一原子变更审查；不创建标签，不修改个人工作区、归档或调度。

1. **重读基线**：确认当前 main、`baseSha`、STATUS、Learning Plan、manifest 和固定工程证据。main 已移动、同范围有并发改动或证据冲突时停止；在新基线重新审查候选后再发布，禁止强推或覆盖。
2. **构造期望状态**：从 Content Ready 且通过发布前门禁的候选生成 manifest 条目。新单元首个正式版本为 `1.0`；`id/order/stage/title/path/version/sourceSha` 与 Learning Plan 和讲义一致，`status` 只能为 `published`，`publishedOn` 是实际发布日期。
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

旧 L01 v1.0、其 `sourceSha`、首发记录和两个历史归档分支保持原事实，只从[课件归档](../course-archive/README.md)读取；本流程不回填旧发布日期或状态。新一轮从空 manifest 和 L01 开始，不批量生成或发布 L02–L06。

## 5. 历史入口与边界

- [Toolkit Profile 候选与 #28 兼容验证](../course-archive/main-2026-12-14/course-v2/toolkit-profile/README.md)：仅供回顾和后续重新评估，不是根 Profile，不是当前生产前置。
- [#30 L01/L02 交接 dry-run](../course-archive/main-2026-12-14/architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md)：保留当时的固定输入、Profile 读取和阻断证据，不证明当前需要 Toolkit。
- [#30 历史 HTML 工作流验收](../course-archive/main-2026-12-14/architecture/reviews/2026-12-07-issue-30-learning-pipeline.md)：保留原 HTML 流程审查，不作为新 Markdown 的生产入口。
- [#32 既有 HTML 候选试点](../course-archive/main-2026-12-14/course-v2/l02-candidate/REVIEW.md)与[历史 HTML 制作入口](../course-archive/main-2026-12-14/course-v2/generation-prompt.md)：保留原候选和验收记录；新的 Markdown 生产统一从本文件进入。
- [#34 Toolkit 隔离试产](https://github.com/linko-zhao/learning-toolkit/blob/f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16/evals/results/m1-host/report.md)：固定提交中的历史候选达到 Toolkit Reviewed，但在 MAR 仍为 Draft；不作为 Content Ready、发布或重新接入证据。
- [#35 仓库内流程验证](../architecture/reviews/2026-12-14-issue-35-in-repo-course-production.md)：记录生效文件、相关 Issue 复核和实际命令结果。

本流程不批量生成课程、不实现 Runtime、不恢复自动化。后续自动化即使获准，也只能处理证据与内容版本均已批准且明确授权发布的单元，追上证据即暂停。
