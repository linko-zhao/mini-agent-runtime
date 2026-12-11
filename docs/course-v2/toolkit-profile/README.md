# MAR → Learning Toolkit Profile（兼容性候选）

[`learning.yaml`](learning.yaml) 只声明引用与 Markdown 候选范围；不是根目录配置，也不是接入授权。评估时只在隔离的 MAR 快照中把它放到项目根；Profile 路径相对该根。`publishing.enabled: false`，没有 builder。不要为评估生成课件或修改正式清单。

| 通用输入 | 如何从 MAR 读取 |
| --- | --- |
| 单元、目标与课型 | 在同一快照运行 `python3 docs/course-v2/course_map.py next`；仅 `ready` 时读取 `unit`、`knowledge` 与 `context.topicAndType`、`context.objective`。目标是 Learning Plan §4.1 的原单元目标/安排列，课型在同一行，不补猜后续单元。 |
| 前置 | `context.unitPrerequisites` 是已发表的单元依赖，正式条目从 `progress.release_record` 读取并和 `progress.authority` 核对。`context.knowledgePrerequisites` 是直接 K ID 依赖；需回溯时按 `documents.curriculum` §2 展开，不等于个人掌握。 |
| 工程证据 | `stage`、`sourceSha`、`context.sourcePaths` 定位固定提交中的模块；`context.evidence` 绑定验收记录路径与 Scenario ID。结果、命令和未验证项从对应验收记录读，不从 Scenario 名或工作树推断。`documents.knowledge_map` 只维护 K ID 到这些证据/待决契约的关联。 |
| 参考文档 | 从 `documents` 读取课程路线、教学规范、Runtime 候选契约及教学流程。真实实现以 `sourceSha` 源码为准；Runtime Plan 不是实现证据。 |
| 输出位置 | `content.roots` 内的 `<unit>/` 是**隔离快照**的候选目录，`content.metadata` 是其中的元数据文件名。只有另获制作授权才可写候选；不得写发布目录、STATUS 或 manifest。 |

`blocked` 只消费 `blockers`，不生成候选；`none` 不自动分配新课号；命令非零或 Toolkit 进度诊断非空时停止。每次选题重新读同一快照中的事实来源，不把 CLI 输出、知识图谱、工程状态、Scenario 结果或发布条目保存为 Profile 数据。课型枚举由 Toolkit v1 要求显式声明；加载器核验枚举存在于课型规范中，候选课型仍从 Learning Plan 读取，不把枚举当选题数据。

## Toolkit 兼容缺口与维护方反馈

对照 Toolkit [`b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3` 的 Profile v1 Schema](https://github.com/linko-zhao/learning-toolkit/blob/b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3/schemas/project-profile.schema.json)：`documents` 能声明引用，`mar-status-manifest` 能读取发布进度，但没有受支持的入口将 MAR 的只读选题结果及固定工程证据作为生产输入。`validation.command` 是校验命令，不是解析接口，不应混用。评估时由调用方显式运行 MAR CLI 并按上表映射；不要在 Profile 加私有字段、任意命令钩子或缓存事实。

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
