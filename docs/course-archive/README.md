# MAR 旧课件归档索引

本目录是 Issue #36 的课件归档命名空间，不属于当前课程发布。新一轮入口是 [docs/course-v2](../course-v2/index.html)，当前发布只读 [manifest](../course-v2/manifest.json)。

## 盘点基线与保留规则

- 开工 main：`7e33262fb0932908949cfe5f174a9ce3a9347ea3`，与当时 `origin/main` 一致。
- 开工跟踪文件树：73 个文件；按路径排序的 `git ls-tree -r --name-only HEAD` 输出 SHA-256 为 `ae0ecca9501a5ad20671391a2316d2c538ee8112d2aaa8e93601ceee4f9ae058`。
- `main-2026-12-14/` 保存开工 main 的 22 份旧课件、资源与旧接入审阅。移动文件保持原字节；旧 `manifest.json` 按开工提交原文保存。历史文档中的相对链接反映原路径，不通过改写历史正文制造新路径；其原件可用本表的固定提交 URL 回读。
- 快照内的 `architecture/stages`、`architecture/engineering`、`refactoring`、旧 `course-v2/pipeline.md`，以及归档根的规范/STATUS 是兼容符号链接，分别指向现行唯一事实来源。它们恢复旧 manifest、HTML 与审阅的相对证据路径，不复制第二份 R0 或教学规范。
- 旧 `Published`、`Draft`、`Reviewed` 仅描述当时状态，不进入当前 [STATUS](../../STATUS.md) 的发布计数或新 manifest。归档不授予旧课恢复、制作、发布、Runtime 实现或自动化权限。

## 开工 main 逐项处置

“归档路径”均相对本目录。固定原件 URL 的形式为 `https://github.com/linko-zhao/mini-agent-runtime/blob/7e33262fb0932908949cfe5f174a9ce3a9347ea3/<原路径>`。

| 原路径 | 处置与归档路径 | 当时状态与依赖 |
| --- | --- | --- |
| `docs/course-v2/l01/index.html` | [已移入归档](main-2026-12-14/course-v2/l01/index.html) | L01 v1.0 Published；依赖同目录 JS/附件及归档 `assets/` |
| `docs/course-v2/l01/lesson.js` | [已移入归档](main-2026-12-14/course-v2/l01/lesson.js) | 旧 L01 独占交互脚本 |
| `docs/course-v2/l01/r0-source-excerpts.txt` | [已移入归档](main-2026-12-14/course-v2/l01/r0-source-excerpts.txt) | 固定 R0 SHA `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的源码附件 |
| `docs/course-v2/l02-candidate/index.html` | [已移入归档](main-2026-12-14/course-v2/l02-candidate/index.html) | L02 候选，未发布；依赖归档 L01、共享 CSS/JS |
| `docs/course-v2/l02-candidate/r0-source-excerpts.txt` | [已移入归档](main-2026-12-14/course-v2/l02-candidate/r0-source-excerpts.txt) | 旧 L02 固定源码附件 |
| `docs/course-v2/l02-candidate/REVIEW.md` | [已移入归档](main-2026-12-14/course-v2/l02-candidate/REVIEW.md) | 候选技术复核；用户阅读验收未执行 |
| `docs/course-v2/assets/course.css` | [已移入归档](main-2026-12-14/course-v2/assets/course.css) | 旧入口、L01/L02 页面资源 |
| `docs/course-v2/assets/lesson-controls.js` | [已移入归档](main-2026-12-14/course-v2/assets/lesson-controls.js) | 旧 L01/L02 页面资源 |
| `docs/course-v2/assets/scenario-playback.js` | [已移入归档](main-2026-12-14/course-v2/assets/scenario-playback.js) | 旧 L02 回放资源 |
| `docs/course-v2/index.html` | [已移入归档](main-2026-12-14/course-v2/index.html) | 旧课程入口，只列 L01 |
| `docs/course-v2/manifest.json` | [已保存开工原文](main-2026-12-14/course-v2/manifest.json) | 仅 L01 v1.0 Published；当前 manifest 已重置为空 |
| `docs/course-v2/R0-Gate-B.md` | [已移入归档](main-2026-12-14/course-v2/R0-Gate-B.md) | 旧 L01 首发与单元验收记录，不是 R0 全阶段 Gate B |
| `docs/course-v2/generation-prompt.md` | [已移入归档](main-2026-12-14/course-v2/generation-prompt.md) | 历史 HTML 制作入口；新流程不使用 |
| `docs/course-v2/toolkit-profile/README.md` | [已移入归档](main-2026-12-14/course-v2/toolkit-profile/README.md) | 历史兼容候选，不是当前生产前置 |
| `docs/course-v2/toolkit-profile/learning.yaml` | [已移入归档](main-2026-12-14/course-v2/toolkit-profile/learning.yaml) | 依赖原 MAR 快照路径；只能在隔离副本评估 |
| `docs/samples/l01/index.html` | [已移入归档](main-2026-12-14/samples/l01/index.html) | 用户确认的教学样板，非正式单元 |
| `docs/samples/l01/lesson.css` | [已移入归档](main-2026-12-14/samples/l01/lesson.css) | 样板独占样式 |
| `docs/samples/l01/lesson.js` | [已移入归档](main-2026-12-14/samples/l01/lesson.js) | 样板独占交互脚本 |
| `docs/samples/l01/r0-source-excerpts.txt` | [已移入归档](main-2026-12-14/samples/l01/r0-source-excerpts.txt) | 样板固定源码附件 |
| `docs/samples/l01/REVIEW.md` | [已移入归档](main-2026-12-14/samples/l01/REVIEW.md) | 样板实施、浏览器与 Go 对照记录 |
| `docs/architecture/reviews/2026-12-07-issue-30-learning-pipeline.md` | [已移入归档](main-2026-12-14/architecture/reviews/2026-12-07-issue-30-learning-pipeline.md) | 旧 HTML 工作流与发布样例 |
| `docs/architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md` | [已移入归档](main-2026-12-14/architecture/reviews/2026-12-11-issue-30-mar-teaching-contract.md) | 历史 Toolkit 交接与只读演练 |
| `docs/course-v2/pipeline.md` | 通用资源留在现行入口 | 新一轮 Markdown 生产流程 |
| `docs/course-v2/course_map.py` | 通用资源留在现行入口 | 当前知识/工程/发布选择器 |
| `docs/course-v2/knowledge-map.json` | 通用资源留在现行入口 | 当前知识地图，不含发布状态 |
| `scripts/check-course-structure.py`、`scripts/test_course_structure.py`、`scripts/test_course_map.py` | 通用检查留在原路径 | 当前与归档课件共用公共 CLI 检查 |
| `docs/architecture/reviews/2026-12-07-issue-31-course-quality-gate.md` | 通用质量证据留在原路径 | 历史 L01/L02–L06 结论不提升当前发布状态 |
| `docs/architecture/reviews/2026-12-14-issue-35-in-repo-course-production.md` | 当前流程证据留在原路径 | 历史路径按当时事实保留，当前入口由本索引衔接 |
| `docs/architecture/stages/R0-Acceptance.md`、`cmd/`、`internal/`、`integration/`、`go.mod` | 工程事实来源留在原路径 | 唯一 R0 canonical Runtime、测试与固定证据，未随课件归档 |

## 可访问历史提交中的其他课件

这些材料已经完整保留在固定 Git 对象中，不复制第二份到 main。

| 世代 | 固定来源 | 覆盖范围与当时状态 | 依赖/入口 |
| --- | --- | --- | --- |
| L01 教学样板确认版 | [`f549fadb5252cbeacec3b8460e0b70cdbe183ee9`](https://github.com/linko-zhao/mini-agent-runtime/tree/f549fadb5252cbeacec3b8460e0b70cdbe183ee9) | 用户确认的样板；非正式发布 | `docs/samples/l01/`，开工 main 的后续版本已在本目录归档 |
| L02–L06 HTML 候选 | [`439d0c50c3e9b0fd348b89efd01ec09debfd33fe`](https://github.com/linko-zhao/mini-agent-runtime/tree/439d0c50c3e9b0fd348b89efd01ec09debfd33fe/docs/course-v2) | L02–L06 候选，未发布；没有进入当前 manifest | [候选审阅](https://github.com/linko-zhao/mini-agent-runtime/blob/439d0c50c3e9b0fd348b89efd01ec09debfd33fe/docs/course-v2/R0-L02-L06-Review.md)；同提交 `assets/`、各课附件与固定 R0 源码 |
| 旧 Day01–34 与变体 | [`archive/legacy-course-day34-2026-12-04`](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)，SHA `e3feaadaa0d013dc5e2785ab384a87a526ff6c8e` | 旧体系 Day01–34、Day15/29 变体、HTML/CSS/JS、知识图、练习、浏览器记录、源码附件、学习者及参考代码；共 566 个跟踪文件 | [旧课程入口](https://github.com/linko-zhao/mini-agent-runtime/blob/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e/index.html)；`docs/learning/`、`examples/` 与原依赖一起保留 |
| 首次清理前快照 | [`archive/pre-greenfield-reset-2026-12-04`](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04)，SHA `63ae49f8d2ad2ea8ad74bfae35f6630ad496d972` | 共 175 个跟踪文件；无独立 `docs/learning` 或课件 HTML，保留旧规划及 `examples/` 历史代码附件 | 固定分支根目录；不是当前 Runtime 或课程发布来源 |

两个既有归档分支及其 SHA 未修改。历史代码只能作为归档证据，禁止恢复为 canonical Runtime。

## 外部隔离试产与临时产物

| 记录 | 状态 | 输入、产物位置与复跑边界 |
| --- | --- | --- |
| [Toolkit L02 Standard 试产](https://github.com/linko-zhao/learning-toolkit/blob/f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16/evals/results/m1-host/report.md)，Toolkit 提交 `f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16` | Toolkit Reviewed；MAR 候选仍为 Draft，未发布 | 候选、审查与运行收据在同一固定提交的 `evals/results/m1-host/mar/`；恢复用 [Profile](https://github.com/linko-zhao/learning-toolkit/blob/f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16/evals/results/m1-host/mar-resume-learning.yaml) 与 [交接](https://github.com/linko-zhao/learning-toolkit/blob/f4b12f385f2c8116b663a1d4b2f0e299cb61b51a4830f199d639a19bf13eac16/evals/results/m1-host/mar-resume-handoff.md) 位于 `evals/results/m1-host/`。复跑须还原报告指定输入、独立会话和新运行目录，不能移成单文件或伪造成 MAR 审查 |
| [LDS R4 L01 隔离验证](https://github.com/linko-zhao/learning-design-system/blob/v0.1.0/docs/audit/r4-mar-l01-verification.md)，LDS `v0.1.0` | 隔离预览通过；不是 MAR 正式课件或 Release | 首个 `r4-preview.html` 输入为 MAR `991ffbd383e876bbf8b20b4c5ea557273fc9c3b2`、LDS `1044b585c21b52269b0683b6ccfcc30e98ad35996769e73b71244f1b06eba67a` 与 R0 Gate A；产物只在隔离临时目录生成，SHA-256 `8648d5964ebfeed1285fad341337b1ba2371c6c4815c5b1328cc992ff13c0241`。`r4-shell-preview.html` 复用同一 MAR 输入，但 LDS 输入另为未发布本地 0.1.0 候选 ZIP，SHA-256 `672fc7712fa6d36765335c5b5f3ded6ad226b5b619fb3a239a769902360471f4`；该 HTML 同样未提交，报告未记录其产物摘要。按报告的 `git archive` 输入与内嵌步骤可在独立目录重建；临时构建器和 HTML 不在本仓，不声称可直接打开或一键复跑 |

## 旧 URL 兼容入口

开工后的旧路径不再占用新一轮课程命名空间。需要旧课时：

1. 从上表“原路径”找到归档路径；本地旧正式 L01、L02 候选和样板可直接离线打开，页面资源保持相对关系。
2. 需要原发布状态、原相对链接或审阅上下文时，使用 `7e33262fb0932908949cfe5f174a9ce3a9347ea3` 的固定原件 URL；不要用移动的 `main`。
3. L03–L06 与旧 Day 课从各自固定提交进入。[归档 HTML 入口](index.html)提供常用直接链接。

当前新课、工程事实和质量门禁不依赖这些旧页面。旧课恢复只意味着回到本归档入口，不把历史状态写回新 manifest。
