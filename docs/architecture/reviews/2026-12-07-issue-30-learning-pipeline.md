# Issue #30 · 每日教学生成与发布工作流验证记录

日期：2026-12-07｜类型：工作流设计与契约样例，不是课件发布或阶段 Gate A/B｜Issue：[#30](https://github.com/linko-zhao/mini-agent-runtime/issues/30)

## 基线、范围与结论

| 项目 | 事实 |
| --- | --- |
| 开工 main | `7b182c3552a428a2d647c914cd816d05a3976fd6` |
| 被审查结果提交 | `089abedac49fd87e912fb4d28daf259ab08f7c8b` |
| 固定 R0 Gate A | `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，历史证据不变 |
| 本次范围 | Learning Pipeline、生成提示词、候选/发布/manifest 契约、L01/L02 输入输出样例、现有入口与 STATUS 索引 |
| 非范围 | L02–L06 制作或发布、Runtime/CI、独立质量门禁实现、标签、个人工作区、归档和调度 |
| 结论 | L01 真实发布物满足回验契约；L02 选择结果为 `ready`，但缺少独立制作/发布授权，dry-run 实际结果为 `blocked`，未生成文件或修改发布状态 |

[Pipeline](../../course-v2/pipeline.md)复用 Learning Plan 的知识依赖、STATUS/验收记录的工程事实、TEACHING-GUIDE/DESIGN 的教学质量规则和现有 manifest/checker，没有建立第二套知识或发布状态。[生成提示词](../../course-v2/generation-prompt.md)只生成候选，授权不足时只输出阻断原因。

## L01 已发布单元回验样例

这是用当前契约回验历史发布物，不是把当前开工 SHA 改写成 L01 的历史制作基线。

### 输入样例

| 字段 | 实际值 |
| --- | --- |
| 主题与单元 | L01「模型不会读文档，Agent 为什么能回答？」；运行机制型；R0；K0/K1/K3 入门 |
| 前置 | Go/JSON 阅读基础，无前置正式单元 |
| `sourceSha` | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 行为证据 | [R0 Gate A](../stages/R0-Acceptance.md)；R0-X01A、R0-X01B、R0-X02、R0-X03；真实 Go 调用计数、完整消息组、错误与预算边界 |
| 教学输入 | [TEACHING-GUIDE](../../../TEACHING-GUIDE.md)、[DESIGN](../../../DESIGN.md) |
| 正式参照 | 回验时使用已发布 [L01](../../course-v2/l01/index.html) v1.0、[样板审查](../../samples/l01/REVIEW.md) 和 [首发记录](../../course-v2/R0-Gate-B.md) |
| 历史授权 | #18 样板制作与读者确认；#19 独立正式发布授权 |

### 输出样例

| 契约输出 | 已存在交付物与回验结果 |
| --- | --- |
| 独立讲义 | `docs/course-v2/l01/index.html`；`question`、`mechanism` 等 section 可离线阅读 |
| 工程设计 | `mechanism`/`evidence` 默认展开，解释接口、Driver 控制流、历史所有权、完整消息组与失败边界 |
| 就近折叠源码/伪代码 | `evidence` 内真实声明、完整 `Driver.Run`、伪代码与附件均为默认关闭的 `details`，带固定路径/行号/SHA |
| 实验 | `playback` 使用 R0-X01A/B、X02、X03，先预测再揭示；Go 一致性证据见样板审查 |
| 实践与理解验收 | `practice` 与 `understanding` 分离个人实践和知识掌握，参考答案默认折叠 |
| 附件 | `docs/course-v2/l01/r0-source-excerpts.txt`，固定 R0 源码摘录 |
| 验证与发布记录 | `docs/samples/l01/REVIEW.md`、`docs/course-v2/R0-Gate-B.md` |
| manifest | 仅一个 L01，`order=1`、`version=1.0`、`status=published`，路径、SHA、Gate A/B、附件和 Scenario 与实际文件一致 |

回验同时确认：相同 L01 v1.0 期望状态只能幂等回读；若候选内容不同，Pipeline 要求冲突停止而不是覆盖。本次未修改任何 L01 文件或历史记录。

## L02 下一未发布单元 dry-run 样例

### 输入样例

| 字段 | 实际值 |
| --- | --- |
| 主题与单元 | L02「消息角色、CallID 与完整工具组」；运行机制型；R0；K1 |
| 前置 | L01 已正式发布；学习侧掌握不由发布状态推断 |
| `sourceSha` | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 行为证据 | R0-X01A/R0-X01B 推导第二轮消息与 direct final；R0-X02 检验错 ID、非法角色/结束类型、重复 ID 和零工具效果；R0-X03 作为后续预算边界，不提前展开为 L04 |
| 教学输入 | TEACHING-GUIDE、DESIGN、正式 L01 及其已讲范围；本单元只增加消息关联与完整组，不重复整课闭环 |
| 选择器 | `python3 docs/course-v2/course_map.py next` 返回 `status=ready`、`unit=L02` |
| 授权 | Issue #30 只授权工作流契约；L02 制作和正式发布均无独立授权 |

### 预期输出契约（不是已生成文件）

若以后取得制作授权，候选应包含 `l02/index.html`、必要的 `l02/r0-source-excerpts.txt` 和 `l02/REVIEW.md`：自然语言讲清消息字段、角色、CallID、Driver 接纳顺序和半组拒绝边界；真实源码/伪代码就近默认折叠；实验先手推第二轮消息，再用错 ID/半组反例核对固定 Go 证据；理解验收覆盖复述、推演、所有权与故障。候选版本与证据先审查，未发布前不加入课程入口或 manifest。

**本次实际输出：`blocked`。** 阻断项是制作与发布授权缺失，而不是知识或工程证据缺失。没有创建 `docs/course-v2/l02`，没有候选稿、发布日期或 manifest 条目；L01 仍是唯一 Published 单元。该样例证明 `ready` 不会绕过授权，也未把 dry-run 预期文件冒充交付物。

## 发布、幂等与失败契约审查

- 发布身份为 `(id, version)`；同版本同期望状态 no-op，同版本任何差异冲突停止，不同 ID 的路径/order 冲突或证据缺失同样停止。
- 发布前重读 main 和事实来源；基线移动、同范围并发修改或证据冲突时不发布。单元、入口、manifest、验证记录与 STATUS 作为一个原子变更审查。
- 来源、独立讲解、实验/理解、页面资源和发布一致性任一门禁未执行或失败都为 `blocked`。自动质量门禁不在本 Issue 实现。
- 工程失败停止依赖该能力的课件；理论/复盘复用固定证据，不要求每次写 Go。
- 验收子里程碑使用自己的完整 SHA 和验收记录。当前 checker 只支持整个阶段 Accepted 的 manifest，未支持前增量发布候选必须阻断，不能伪造阶段状态。

## 真实验证

公共验证缝是现有 `course_map.py` CLI 与仓库发布文件契约；没有新增可执行代码，因此没有新的单元测试或 TDD 红绿循环。平台：Linux amd64。

| 命令/检查 | 真实结果 |
| --- | --- |
| `python3 docs/course-v2/course_map.py check` | 退出 `0`；`status=ok`、15 个知识主题、仅 L01 Published、R0 固定 SHA 可解析，下一单元 L02 |
| `python3 docs/course-v2/course_map.py next` | 退出 `0`；`ready/L02`、K1、R0 SHA 与 R0-X01A/B/X02/X03 |
| 发布样例断言 | 通过；L01 讲义/附件/审查记录存在，六个教学 section 齐全，所有 `details` 默认关闭；L02 目录不存在，manifest 仍只有 L01 v1.0 和固定 R0 SHA |
| 文档本地链接与提示词必需契约断言 | 通过；七个变更文档的相对链接均存在，提示词覆盖结构/接口、控制流、所有权、失败边界、默认折叠和禁止发布 |
| `go vet ./...` | 退出 `0`，无诊断 |
| `go test -count=1 ./...` | 退出 `0`；`integration` 与 `internal/runtime` 通过，其余包无测试文件 |

首次链接断言在 STATUS 指向本记录、而本记录尚未创建时按预期失败；创建本记录后执行完整复验，不以该中间失败作为最终结果。

## 双轴审查

固定点为开工 SHA `7b182c3552a428a2d647c914cd816d05a3976fd6`，被审查提交为 `089abedac49fd87e912fb4d28daf259ab08f7c8b`，比较命令为 `git diff 7b182c3552a428a2d647c914cd816d05a3976fd6...089abedac49fd87e912fb4d28daf259ab08f7c8b`。两个独立 reviewer 子代理分别审查：

- **Standards：0 findings。** 未发现 AGENTS、教学规范、DESIGN、Roadmap 或既有工作流规则违例，也无可操作 smell。
- **Spec：0 findings。** 四项验收、非目标和共同约束均覆盖；验收增量的 checker 限制被明确阻断，没有冒充已实现支持。

审查为只读，reviewer 未运行测试；主流程的真实检查结果见上节。审查后仅固定提交 SHA 与本审查记录，不改变工作流契约或 L01/L02 样例结论。

## Gap、未验证项与后续依赖

- 独立质量门禁 runner 尚未实现；授权真实性、教学质量、浏览器行为和发布事务仍需人工/后续工具验证，不能用结构检查替代。
- 当前 `course_map.py` 不支持未 Accepted 阶段内的验收子里程碑 manifest；后续质量门禁 Issue 必须扩展该契约，才能发布此类候选。
- 本次没有生成 L02 候选，因此未执行其浏览器、离线、可访问性或实验对照；幂等/并发规则仅做文档审查，没有真实发布或并发写入。
- 没有重新在 R0 固定 SHA 的隔离副本运行历史浏览器/Go 证据；L01 的历史结果只读原记录。
- 远端 CI、macOS、Windows、标签、调度、个人工作区和归档均未操作。

## 改动文件

- `docs/course-v2/pipeline.md`
- `docs/course-v2/generation-prompt.md`
- `docs/refactoring/03-Learning-System-V2-Plan.md`（仅链接唯一工作流）
- `docs/refactoring/04-Refactoring-Roadmap.md`（仅链接唯一工作流）
- `README.md`（入口）
- `STATUS.md`（仅新增 Design baseline 索引，工程与发布状态不变）
- `docs/architecture/reviews/2026-12-07-issue-30-learning-pipeline.md`（本记录）

后续依赖是独立质量门禁实施，以及 L02 各自的制作、教学验收和正式发布授权。本 Issue 不代替任何工程、课件发布或调度授权。
