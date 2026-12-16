# MAR 选课、证据与正式发布规则

[单课生产契约](../production/README.md)是生命周期与决策的唯一入口。[MAR 领域规则](../production/domain.md)把下列检查交给对应角色。本文件不授予制作、发布、Runtime 实现、标签或调度权限。生产使用仓内工具，不安装 Learning Toolkit，不启动 Worker 或 Reviewer CLI。

已交付的首课隔离预览与证据见 [L01 冻结基线](../acceptance/L01/README.md)。

## 1. 一次只准备一个单元

每次生产只处理一个有明确知识依赖的单元。先核对授权范围。前置核证席从仓库根运行只读选择器，保留完整 JSON 与退出码。

```sh
python3 docs/course-v2/course_map.py check
python3 docs/course-v2/course_map.py next
```

`check` 应返回 `ok`。读 `next` 的 `status`，因为 `ready`、`blocked`、`none` 都可退出 0。主控核对 `ready` 指向的首个未发布单元及所有前置，指定课号也不越序。选择器不检查授权、未完候选或实际证据语义。已有正式版本的回读和授权修订按 §4 核对原单元，不新占课号。

**S1 同时核对选课结果和本课证据路线。** 当前 `next` 对所有已编号新课都要求单元前置已发布、所映射的 stage 在 STATUS 中为 `Accepted`，且每个 K ID 均有该 stage 的 `acceptedEvidence`。它只返回该 stage 的验收 SHA。即使已有日增量验收、批准设计或固定历史证据，缺少上述条件仍在 S1 阻断。即便返回 `ready`，若输出无法对应本课获准的基线和证据范围，也在 S1 阻断。阻断时，内容、预览和发布目标均不得进入 S2 或制作候选。不得以指定课号、`next K编号`、改课型或手填 SHA 绕过检查。

开工输入必须齐全。缺项、相互矛盾或无法解析时留存证据和阻断原因，不创建占位课件。

| 输入 | 契约 |
| --- | --- |
| 选题 | `baseSha`（开工 main 的完整 40 位 SHA）、单元 ID、主题、单元类型、目标 stage、K ID、知识与单元前置、可验收目标、非目标。以 [Learning Plan §4.3 与选择器输出](../refactoring/03-Learning-System-V2-Plan.md#43-工程证据映射与状态契约) 为准，不另存事实。 |
| 工程事实 | `sourceSha`（已验收阶段/增量、批准设计或固定历史证据的完整 40 位 SHA）、[#29 工程交接](../architecture/engineering/pipeline.md#6-机器可检查交接) 与原验收/设计记录、源码路径/符号/行号、结构体与接口职责及方法调用方向；Scenario ID、输入、实测命令/环境/结果、证据等级和限制。 |
| 教学约束 | [TEACHING-GUIDE](../../TEACHING-GUIDE.md) 定义专业讲解与实验，[DESIGN](../../DESIGN.md) 约束适用的页面表现；记录前置单元已讲范围与本单元增量。 |
| 历史参照 | 从[归档 manifest](../course-archive/main-2026-12-14/course-v2/manifest.json)定位旧 [L01](../course-archive/main-2026-12-14/course-v2/l01/index.html) v1.0 及其[首发记录](../course-archive/main-2026-12-14/course-v2/R0-Gate-B.md)；只复用事实引用与验收深度，不复制正文或历史发布状态。当前新课只读现行 manifest。 |
| 权限 | 制作与交付授权、允许写入的候选及隔离路径。仅正式目标另查发布授权，定时调用另查调度授权，均核对适用课号、版本、时限与撤销条件 |

开工 `baseSha` 对应运行的 `mainCommit`，用于检测并发冲突。工程 `sourceSha` 对应授权的 `baseline`，用于冻结所讲行为。候选 `sourceCommit` 固定本次教学输入，构建 `buildCommit` 固定工具。完整 SHA 必须解析到提交；源码摘录必须来自 `sourceSha`，不能从移动后的工作树拼贴。

选择器返回 `blocked` 时按 `blockers` 定位，不绕过阻断：缺固定源码或 Scenario 时回到 #29 的工程交接和原验收记录，必要时另立工程任务；缺单元先修时先完成并正式发布先修，不手工改 manifest；`baseSha` 已移动或证据相互矛盾时停止，在新基线重新选题。`none` 不自动分配新课号。可用 `python3 docs/course-v2/course_map.py next K4` 检查指定知识主题及其传递前置。

### 证据路线

| 路线 | 可用证据与能力标签 | 禁止表述 |
| --- | --- | --- |
| 已验收实现 | 固定阶段/增量 SHA、真实验收记录及适用 Scenario；只对该范围标 `tested` | 把单增量或浏览器模拟升级为整个阶段 Accepted |
| 研究/设计 | 已批准设计、来源和审查记录；标 `proposed`，交互仅作设计推演 | 把候选接口、目标架构或空实现写成已存在/已测试 |
| 纯理论/复盘 | 固定历史证据或已批准设计、无代码推演与理解验收；标 `simulation`/`proposed` | 为每课伪造 Go 改动、fixture 或新工程基线 |

课型仍用 [Learning Plan §5.1](../refactoring/03-Learning-System-V2-Plan.md#51-单元类型与可变结构)，不另设枚举。纯理论以原理型讲解和无代码推演为主；工程设计以架构设计型比较不变量和取舍；运行机制／代码实现解释固定源码，需动手时用工程实践型；实验或故障研究用真实 Scenario 区分预期、实测与模拟；综合复盘贯穿已有证据，不要求新增 Go。课型不赋予证据等级。

上表规定各路线能证明的事实。验收子里程碑须用该增量的验收提交作 `sourceSha`，用其日增量验收记录作 `evidence.gateA`，不得借用整个阶段的 SHA 或 Gate A，也不得提前把阶段标为 Accepted。设计、理论或复盘可围绕经 S1 核实的阶段基线授课，按表另核设计或历史原件，无需新增 Go 实现。

当前选择器和 manifest 检查均不能独立表达日增量、设计或历史基线。仅有这类基线时，在 S1 留存实际输出、证据缺口与恢复条件。机器契约的扩展另立质量门禁 Issue，获准实施并验证后重跑 S1。发布另须通过 §4 全部门禁。

实现路线逐条对照 Gate A 或子里程碑原件，记录输入、预期、实际输出、退出码、测试断言和覆盖限度。用 `git show <sourceSha>:<path>` 定位源码及测试。在获准的隔离副本用指定工具链复跑所讲行为及适用反例。R0 可从仓库根导出到新建的空目录 `$scratch` 后执行以下 Bash 示例，`sourceSha` 取自已核对的 R0 验收记录。其他基线用各自验收矩阵。

```sh
set -eu -o pipefail
git archive "$sourceSha" | tar -x -C "$scratch"
(
  cd "$scratch"
  export GOTOOLCHAIN=local
  go version
  go test -count=1 -v ./integration
  go run ./cmd/runtime 'Agent 安全规范要求什么？'
)
```

核对 [R0 验收矩阵](../architecture/stages/R0-Acceptance.md)中的工具链、普通、race、vet、构建、离线及故障证据。集成测试通过不能证明所有中间快照均被观测。对照测试与观测附件的输入、注入点及采集方式，区分实测事件、源码推断与浏览器模拟。观测需临时探针时保存其差异、命令和原始结果，不改参考实现。历史测试、仅阅读断言及本轮实跑分别记录。

工程测试失败、验收证据缺失或 source SHA 与行为不符时，停止本单元及所有依赖该能力的后续单元；不得在教学任务中修改 Runtime 来消除失败。已发布历史遇到新发现的证据问题时记录 Gap 并停止后续发布，修正或撤下仍需独立授权。

## 2. 写作 Markdown 并检查来源与附件

制作授权内，在隔离工作副本的 `docs/course-v2/<name>-candidate/` 写一份可独立阅读的 `content.md`，按[渲染契约](../markdown-render-contract.md)提供必要的 `render.json` 和附件。目录名不取得发布状态；不写正式课程入口、manifest 或 Published 状态，也不需要 `lesson-source.json`、Toolkit 运行目录或外部服务。

| 输出 | MAR 所需证据 |
| --- | --- |
| Markdown 正文与单元信息 | 开头记录课号、K ID、课型、stage、`baseSha`、`sourceSha`、单元前置和能力等级；正文给出工程问题、前置、可检验目标、机制推导、正常/失败路径和局限。 |
| 来源索引与附件 | 正文设「来源与附件」章节。真实源码用本仓 GitHub 的完整 40 位 SHA 行号链接；验收或设计凭证用固定 URL，声明附件用候选目录内的相对 Markdown 链接。 |
| 实验与理解验收 | [实验契约](../../TEACHING-GUIDE.md#实验契约)要求输入、预测、可观察结果及对照证据；至少两种可判定问题，含一道无代码迁移题、独立答案和误区解释。无认知价值时不硬造交互或 Go 练习。 |
| 独立记录 | 设计稿、证据表、审查与修订记录按[记录契约](../production/records.md)单独保存。正文、绑定、图、全体声明附件及其实际依赖须纳入冻结输入，检查未声明资源和跨版本引用。 |

按[渲染契约](../markdown-render-contract.md#本地构建与验证)安装锁定依赖，每次写作或修订后运行[内容检查](../../TEACHING-GUIDE.md#可重复质量门禁)。普通链接检查与渲染 AST 检查分开，两者均不证明链接目标语义、Scenario 或教学结论正确。

## 3. MAR 阅读复核与质量门禁

- **教学席**按[可见正文推演](../../TEACHING-GUIDE.md#可重复质量门禁)先作答再对照，记录作答、依据、依赖跳步、图文矛盾及迁移题判据。核对本课 K ID、前置、目标、正常与故障链、适用条件和后续学习边界。
- **技术席**逐项核对固定源码、符号、行号、摘录、工程证据和实际外链目标。沿真实调用方向追踪宿主装配、唯一 Driver、主模型调用点、工具派发、预算与取消、历史接纳及终止条件。对每组 Scenario 检查输入、选项、反馈和逐步快照，与对应 Go 实测或设计原件逐项比对。验证计数、零新增 I/O 的适用分支及未观测边界。实现课独立复跑关键测试和反例，理论及设计路线按 §1 的原件和推演判据验收。R0 只含脚本模型与固定进程内只读工具，不推论真实 Provider、MCP 或持久 State。
- **复审与页面**沿用同一专业标准。内容整改重跑 §2 检查，两席重新审查同一完整候选。内容放行依[生产契约](../production/README.md)自动判定。仅内容交付不要求 HTML，也不算单元 Gate B 完成。页面实测见[领域索引](../production/domain.md)及[教学验收](../../TEACHING-GUIDE.md#gate-b-教学质量检查)。

## 4. 发布事务与 manifest 规则

以下为正式发布所需契约。现有预览命令不执行正式事务。首次发布前须另行解决[选课测试](../../scripts/test_course_map.py)对当前零发布状态的依赖，隔离空清单夹具并验证非空回归。现有正式检查要求阶段 Accepted 与本地实现证据，不能表达的增量或纯理论条目不得伪造实现、借用阶段或削减检查。没有支持对应版本、课型和原子写入的发布链路时，正式目标阻断。

仅限正式目标、有独立发布授权且独立交付审查通过，由主控应用核准事务。一次发布只接纳一个已验收候选，将单元文件、课程入口、manifest、发布/验证记录和 STATUS 作为同一原子变更审查；不创建标签，不修改个人工作区、归档或调度。

1. **重读基线**：确认当前 main、`baseSha`、STATUS、Learning Plan、manifest 和固定工程证据。main 已移动、同范围有并发改动或证据冲突时停止；在新基线重新审查候选后再发布，禁止强推或覆盖。
2. **构造期望状态**：在隔离副本用 Verified 原字节准备 `docs/course-v2/lNN/index.html` 及 manifest 条目。若正文仍标候选、未发布等不适用时态，回到内容环，不得改写 HTML。新单元首个正式版本为 `1.0`；`id/order/stage/title/path/version/sourceSha` 与 Learning Plan 和讲义一致，`status` 只能为 `published`，`publishedOn` 是实际发布日期。
3. **核对相对路径与证据**：`path` 相对 manifest；`evidence.gateA` 指向固定工程验收，`evidence.gateB` 指向对应版本的单元教学/发布验收并引用内容审查和页面实测，`evidence.attachment` 是已验收附件。路径须存在且与本版本和 `sourceSha` 一致，`scenarios` 全部能在工程验收证据中找到。实践存在时才填写 `practice`，其契约、来源文件、命令和预期失败类别必须真实。
4. **发布前回读**：在隔离的预期状态运行下列发布后检查，逐项核对证据内容、摘要、路径和版本。确认 [课程入口](index.html) 只出现一个对应链接，manifest 只出现已正式发布单元，STATUS 摘要与 manifest 一致。未发布候选不得为了“预留”而写入 manifest。
5. **发布后验证**：全新 `release-check` 从权威目标读取已提交版本，运行 `python3 scripts/check-course-structure.py` 和 `python3 docs/course-v2/course_map.py check`，回读最终 ID、版本、路径、SHA、证据和 STATUS，并再次检查幂等结果。任一失败即停止交付，按正常增量修正；不得把部分写入称为发布成功。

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
- [#32 既有 HTML 候选试点](../course-archive/main-2026-12-14/course-v2/l02-candidate/REVIEW.md)与[历史 HTML 制作入口](../course-archive/main-2026-12-14/course-v2/generation-prompt.md)：保留原候选和验收记录；新课按[单课生产契约](../production/README.md)执行。
- [#34 Toolkit 隔离试产](https://github.com/linko-zhao/learning-toolkit/blob/f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16/evals/results/m1-host/report.md)：固定提交中的历史候选达到 Toolkit Reviewed，但在 MAR 仍为 Draft；不作为 Content Ready、发布或重新接入证据。
- [#35 仓库内流程验证](../architecture/reviews/2026-12-14-issue-35-in-repo-course-production.md)：记录生效文件、相关 Issue 复核和实际命令结果。

本流程不批量生成课程、不实现 Runtime、不恢复自动化。定时触发另按 [Roadmap](../refactoring/04-Refactoring-Roadmap.md) 核权，追上证据即暂停。
