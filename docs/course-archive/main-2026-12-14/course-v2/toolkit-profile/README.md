# MAR → Learning Toolkit Profile（历史兼容性候选）

> **仅供回顾。** Issue #35 已将当前课件生产切回 [MAR 仓库内流程](../pipeline.md)，不要求安装 Toolkit 或启动 Worker/Reviewer。本文、`learning.yaml` 及下列验证记录保留重新评估所需的固定输入和兼容基线，不是 active 生产入口或接入授权。

[`learning.yaml`](learning.yaml) 只声明引用与 Markdown 候选范围；不是根目录配置，也不是接入授权。评估时只在隔离的 MAR 快照中把它放到项目根；Profile 路径相对该根。`publishing.enabled: false`，没有 builder。不要为评估生成课件或修改正式清单。

| 通用输入 | 如何从 MAR 读取 |
| --- | --- |
| 单元、目标与课型 | 在同一快照运行 `python3 docs/course-v2/course_map.py next`；仅 `ready` 时读取 `unit`、`knowledge` 与 `context.topicAndType`、`context.objective`。目标是 Learning Plan §4.1 的原单元目标/安排列，课型在同一行，不补猜后续单元。 |
| 前置 | `context.unitPrerequisites` 是已发表的单元依赖，正式条目从 `progress.release_record` 读取并和 `progress.authority` 核对。`context.knowledgePrerequisites` 是直接 K ID 依赖；需回溯时按 `documents.curriculum` §2 展开，不等于个人掌握。 |
| 工程证据 | `stage`、`sourceSha`、`context.sourcePaths` 定位固定提交中的模块；`context.evidence` 绑定验收记录路径与 Scenario ID。结果、命令和未验证项从对应验收记录读，不从 Scenario 名或工作树推断。`documents.knowledge_map` 只维护 K ID 到这些证据/待决契约的关联。 |
| 参考文档 | 从 `documents` 读取教学规范、DESIGN、L01 首发凭证、课程路线、Runtime 候选契约及教学流程。正式 L01 正文由 `progress.release_record` 的条目定位；真实实现以 `sourceSha` 源码为准，Runtime Plan 不是实现证据。 |
| 输出位置 | `content.roots` 内的 `<unit>/` 是闭环在**运行副本**里的候选目标，`content.metadata` 是其中的元数据文件名。运行输出须在输入快照之外的获批新目录，不得写正式发布目录、STATUS 或 manifest。 |

`blocked` 只消费 `blockers`，不生成候选；`none` 不自动分配新课号；命令非零或 Toolkit 进度诊断非空时停止。每次选题重新读同一快照中的事实来源，不把 CLI 输出、知识图谱、工程状态、Scenario 结果或发布条目保存为 Profile 数据。课型枚举由 Toolkit v1 要求显式声明；加载器核验枚举存在于课型规范中，候选课型仍从 Learning Plan 读取，不把枚举当选题数据。

## 交给 Toolkit 的输入

1. MAR 操作者在同一隔离快照回读 `baseSha`、选择器、STATUS、manifest 和独立制作授权；既有实现只读取已验收的固定 `sourceSha`、[#29 交接原件](../../architecture/engineering/pipeline.md#6-机器可检查交接)和实际 Scenario 结果。核对源码路径、符号和行号，沿真实调用关系选出本课能证明的行为。纯理论/复盘改用已批准设计或固定历史证据，对新推演标 `simulation`/`proposed`；不为其补造 Go。
2. 按 Toolkit [单课闭环 v1](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/spec/lesson-workflow-v1.md)填操作计划：`id ← unit`，`content_root ←` 获批 Profile 内容根，`prerequisites ← context.unitPrerequisites`（已发布项只需 `id`，K ID 仍来自 MAR），`engineering ← [{path, sha256}]`。`path` 是快照根相对的固定源码或验收记录原件，`sha256` 取实际文件字节，不是 Git `sourceSha`；当前树同名文件未与固定原件核对时不得交接。固定包摘要和独立 worker 由部署负责人按上游契约填入，不来自候选或 Profile。
3. 操作者在获批的隔离输入快照中写一份当次只读交接简报（普通 Markdown），通过 Profile v1 已有的 `documents` 路径映射（例如 `documents.mar_handoff`）声明该文件。简报标明 `baseSha`、L/K ID、目标、前置、`sourceSha`、真实方法关系、Scenario 与限制，并引用上一步摘要锁定的原件；不得保存为第二份进度或覆盖原件。author 与独立 reviewer 各从自己的 `project` 根读取该 Profile 文档和原件，不从作者对话、日志或已写候选恢复事实。闭环固定所声明文档及 `engineering` 原件的字节；MAR 承担语义核验。快照或原件不能安全交给两者时停止，不从可变工作树补摘或跳过隔离。见 [L01/L02 实例](../../architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md)。

## Toolkit 兼容缺口与维护方反馈

对照 Toolkit [`b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3` 的 Profile v1 Schema](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/schemas/project-profile.schema.json)：`documents` 能声明引用，`mar-status-manifest` 能读取发布进度；上游操作计划能锁定 `engineering` 原件字节，但不会从 Profile 自动执行 MAR 选题、解析 K ID 或接管证据等级。`validation.command` 不是选题或证据解析接口；评估采用上面的显式交接，不添加私有字段、任意命令钩子或事实缓存。

已向 [Toolkit 总跟踪 #1 反馈](https://github.com/linko-zhao/learning-toolkit/issues/1#issuecomment-7609216397)：定义一种由调用方提供、在生成前读取并核验的项目选题/证据输入；需能区分 `ready` / `blocked` / `none`，在阻断时不启动生产，并保留固定 SHA、Scenario 与报告的引用。保持 Toolkit 无 MAR 阶段判断、无事实回写，不增加通用工作流语言。兼容性基线不等于采用版本；生效仍依 [Roadmap](../../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 独立授权。

## #28 本地验收

MAR 开工基线 `66d1d90789fcb45590db91fe20b502c05e1aae9c` 与远端 main 一致；#26 的骨架验收见 [STATUS](../../../STATUS.md)，#27 的知识路线由 `documents.curriculum` 引用。环境：Linux x64，Toolkit 使用 Node `v26.8.1`。

| 实际验证 | 结果 |
| --- | --- |
| `python3 -m unittest discover -s scripts -p 'test_*.py'` | 10 项通过。覆盖重复 ID、失效依赖、Scenario 缺失、SHA/状态冲突、目标更新和不跳过被阻断单元。 |
| `python3 scripts/check-course-structure.py`；`python3 docs/course-v2/course_map.py check` | 均通过；L01 文件有效，只发布 L01，15 个 K ID。 |
| `python3 docs/course-v2/course_map.py next`；同命令附 `K4` | L02 `ready`，带 R0 固定源码与验收记录；K4 `blocked`，缺 R1a/X02 与 R1b/X03，工程前置走 #23。 |
| 在固定 Toolkit 源码运行 `npm ci --ignore-scripts --no-audit --no-fund`，用 Node 调用 `loadProjectProfile(snapshot)`、`readProjectProgress(profile)` 与 MAR `next` | 真实 MAR 隔离快照加载 Profile v1；仅 L01 Published，零进度诊断。手动映射得到 `ready/L02` 与 `blocked/K4`，发布禁用。 |
| `git cat-file -t 78be98ad43752c007767bf1e66d4d8bd3e09ab59`；与该 SHA 比较 Go 源码与 module；与开工 main 比较 manifest | 固定 SHA 是 commit；Go 实现及 L01 清单无差异。 |
| 双轴审查修复后：`python3 -m unittest discover -s scripts -p test_course_map.py`，以及重跑 `check`、`next`、`next K4` | 4 项通过；新增重复 Scenario 与摘要不得替代行为证据的回归覆盖。三个 CLI 结果保持不变。 |

未运行 Toolkit author/review、渲染或新一轮 Runtime Gate A；未激活 Profile、改变发布状态或操作旧调度。接入前需 Toolkit 处理上述缺口，或由 MAR 单独批准并验收显式调用流程。
