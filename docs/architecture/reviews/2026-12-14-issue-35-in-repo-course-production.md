# #35 · 仓库内课件生产流程验证

日期：2026-12-14｜开工 main：`b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee`（与 `origin/main` 一致，工作区无既有改动）｜类型：流程接入与只读检查，不制作或发布新课。

## 生效流程与文件

当前唯一生产入口是 [MAR 课程生产流程](../../course-v2/pipeline.md)：`course_map.py check/next` 选题 → 在获批候选目录写 `content.md` 与附件 → `check-course-structure.py --markdown` 检查行内链接、附件和固定源码 → MAR 独立阅读复核。只需要 Git、Python 标准库和适用的 Go 工具链，不安装 Learning Toolkit，不启动 Worker/Reviewer CLI。

| 文件 | 生效改动 |
| --- | --- |
| [README](../../../README.md)、[AGENTS](../../../AGENTS.md)、[STATUS](../../../STATUS.md) | 指向仓库内生产入口；标明 Toolkit 不是当前前置，历史 Profile 仅供回顾。 |
| [课程生产流程](../../course-v2/pipeline.md) | 定义选题、缺证据/Scenario/先修时的定位、Markdown 与附件契约、检查命令、Draft → Reviewed → Content Ready 及独立发布事务。 |
| [TEACHING-GUIDE](../../../TEACHING-GUIDE.md) | 保留 MAR 专业教学规则和 #31 门禁，加入 Markdown 检查；自动通过不代替阅读复核。 |
| [Learning Plan](../../refactoring/03-Learning-System-V2-Plan.md)、[Roadmap](../../refactoring/04-Refactoring-Roadmap.md) | 知识路线继续提供唯一选题事实；共享 Toolkit 接入暂停，重新评估仍须独立授权。 |
| [检查器](../../../scripts/check-course-structure.py)、[CLI 测试](../../../scripts/test_course_structure.py) | 复用现有公共 CLI 增加 `--markdown`；检查本地链接/附件、完整 40 位源码 SHA、Git 路径和行号范围，不访问网络。 |
| [历史 HTML 入口](../../course-archive/main-2026-12-14/course-v2/generation-prompt.md)、[历史 Toolkit Profile](../../course-archive/main-2026-12-14/course-v2/toolkit-profile/README.md) | 只保留既有候选回读与重新评估基线，不是新 Markdown 的生产入口。 |

[CI](../../../.github/workflows/r0.yml) 原本只运行 Python、Go 与课程检查，没有 Toolkit 安装或 Worker/Reviewer 调用，本次无需修改；新增测试由现有 `Course quality structure` 步骤自动执行。本任务未迁移目录，未修改 Runtime、正式 L01、manifest、归档、标签或调度。

## 历史入口与相关 Issue 复核

| 入口 | 当前结论 |
| --- | --- |
| #28 Profile、#30 dry-run、[#34 隔离试产](https://github.com/linko-zhao/learning-toolkit/blob/9328d8b03320285e043707ce494c7cbde15d650b36ada2b91583e440a663bbd1/evals/results/m1-host/report.md) | 固定输入、兼容缺口和独立审查仍可回读；#34 已按暂不计划关闭。试产的 Toolkit Reviewed 不等于 MAR Content Ready，候选仍为 Draft。重新接入须按届时版本和成本另立项。 |
| [#22 每日自动化](https://github.com/linko-zhao/mini-agent-runtime/issues/22) | 仍延期且未操作调度。恢复准备须基于本仓实际选题、写作与复核入口重写 dry-run；原 Toolkit 安装、固定版本、author/review 与闭环验收门禁是待替换的历史方案。幂等、证据缺失、并发 main、权限、日志和人工接管检查仍适用。 |
| [#32 完整课件试点](https://github.com/linko-zhao/mini-agent-runtime/issues/32) | 已改为等待 #35 后验收一节完整仓库内 Markdown。#28 选题、#29 固定 SHA/源码/Scenario、#30/#31 阅读与专业复核仍适用；HTML 预览、正式发布和调度不随候选自动发生。既有 [L02 HTML 试点](../../course-archive/main-2026-12-14/course-v2/l02-candidate/REVIEW.md)保持历史状态。 |
| #29 / #31 工程与质量检查 | `check_handoff.py` 的 `ready/blocked`、固定完整 SHA、真实 Go/Scenario 结果、`course_map.py check`、HTML 结构/固定摘录和发布一致性检查继续生效。本次只替换课件生产门禁，不移除工程验收。 |

正式 [manifest](../../course-archive/main-2026-12-14/course-v2/manifest.json) 与 [L01 首发记录](../../course-archive/main-2026-12-14/course-v2/R0-Gate-B.md) 继续回读；制作、发布、自动化权限仍分别由课程流程和 Roadmap 管理。

## TDD 与隔离故障验证

公共测试 seam 是现有课程检查 CLI 和 `course_map.py` CLI，不测试内部函数或伪造人工阅读结论。

1. 先加入合法 Markdown 草稿测试；实现前 `test_markdown_checks_local_attachments_and_fixed_sources` 失败，CLI 报 `unrecognized arguments: --markdown`。实现后该测试通过。
2. 再加入缺附件、移动分支源码、固定 SHA 下缺文件及越界行号测试；实现前移动分支和缺文件两个子用例未被拒绝。实现后 `python3 -m unittest scripts/test_course_structure.py -v` 共 9 项通过。
3. 既有 `test_course_map.py` 继续覆盖缺失 Scenario、未知/失效先修、固定 SHA 与发布状态冲突，无需另写同义测试。

在开工 HEAD 的临时 detached worktree 应用本次补丁，创建不提交的 `l02-candidate/content.md` 和 `r0-evidence.txt`；快照无根 `package.json` 或 `learning.yaml`，未安装 Toolkit，未执行 Worker/Reviewer 命令。

| 实际命令/操作 | 结果 |
| --- | --- |
| `python3 docs/course-v2/course_map.py check` | 退出 0；R0 Accepted、仅 L01 Published、15 个知识主题。 |
| `python3 docs/course-v2/course_map.py next` | 退出 0；`ready/L02`、K1、R0 固定 SHA、L01 先修和固定源码/Scenario 齐全。 |
| `python3 docs/course-v2/course_map.py next K4` | 退出 0；`status=blocked`，传递工程证据缺 X02/X03，不创建课件。 |
| `python3 scripts/check-course-structure.py --markdown docs/course-v2/l02-candidate/content.md` | 退出 0；固定协议源码行号、R0 Gate A 相对链接和声明附件均通过。 |
| 临时移走附件后重跑上一命令 | 退出 1；报 `missing local resource: r0-evidence.txt`；恢复附件后清理临时草稿和 worktree。 |
| `python3 scripts/check-course-structure.py` | 退出 0；正式集合仍只有 `l01/index.html`。 |

该冒烟证明干净快照中的文档命令和仓库检查可运行，不声称草稿完成教学复核或达到 Content Ready。外部网站可达性、正文语义和阅读质量由 MAR 人工复核；本次未制作新课，未运行浏览器、实体读屏、远端 CI 或新一轮 Go Gate A。

## 双轴审查整改

首次提交 `da4ddee9604fe9d00deb571a2c7565f39bff1e29` 后，Standards 轴指出行内链接解析、commit 类型、源码行号和历史报告固定版本问题；Spec 轴另指出同页答案锚点、单行/文档锚点和含括号附件名问题。两组发现均已在修复提交前处理：

- 用代码外行内链接扫描替代单一正则，覆盖嵌套标签、平衡括号、围栏代码与同页标题/HTML 锚点。
- Git 查询先要求完整 SHA 的对象类型为 `commit`、来源路径为 `blob`；Go/Python 来源必须有 `#Lx` 或 `#Lx-Ly`，历史 Markdown 可使用普通章节锚点。
- 补回 #30 HTML 工作流审查，#34 报告固定到 Toolkit `9328d8b03320285e043707ce494c7cbde15d650b36ada2b91583e440a663bbd1`，不再使用移动 `main`。
- 新回归先复现有效单行/文档锚点被拒、代码示例误检，以及嵌套缺失附件、失效答案锚点、tree SHA 和无行号源码漏检；修复后两个 Markdown 测试方法全部通过，既有 HTML 测试保持通过。

## 最终回归

最后一次代码与流程文档修改后执行：

| 命令 | 实际结果 |
| --- | --- |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 13 项全部通过，含 Markdown 正例、缺附件、移动分支源码、缺固定文件和越界行号。 |
| `python3 scripts/check-course-structure.py` | 退出 0；正式集合仍只有 L01。 |
| `python3 docs/course-v2/course_map.py check` | 退出 0；R0、L01 和 L02 `ready` 状态一致。 |
| `python3 scripts/check-course-structure.py --markdown <本次 10 份变更/新增 Markdown>` | 退出 0；10 份文件的本地链接与固定来源通过。 |
| `git diff --check` | 退出 0，无空白错误。 |

上述命令在本记录补入最终结果后，又对记录自身重跑 Markdown 链接检查和 `git diff --check`，结果不变。
