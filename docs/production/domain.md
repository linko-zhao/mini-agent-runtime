# MAR 单课生产的领域规则

[单课生产契约](README.md)统一决定流程、派工、状态和回退。本页与[角色提示词](prompts.md)一起使用。主控按以下索引把对应章节、检查和原件分给各席，按[记录契约](records.md)验收回执。课件任务只消费已核准的工程事实，不能批准阶段、修 Runtime、改 CI、创建 Issue、打标签或操作调度、个人工作区与归档。

## 选课和恢复

- `preflight` 对照最新 main、[STATUS](../../STATUS.md)、[课程入口](../course-v2/index.html)、[正式清单](../course-v2/manifest.json)、[知识映射](../course-v2/knowledge-map.json)及 [Learning Plan §2、§4](../refactoring/03-Learning-System-V2-Plan.md)，执行 [MAR 选课检查](../course-v2/pipeline.md#1-一次只准备一个单元)。核对目标 K ID 的局部范围、前置发布、上一课已讲内容、未完运行和候选。主控只选授权范围内符合顺序的一课。当前选择器仅返回阶段 Accepted 基线。新课即使有日增量验收、批准设计或固定历史证据，若未选出匹配基线和证据范围的单元，S1 即阻断，不得借用整阶段 SHA 或提前制作候选。
- 实现课按 [ADR-004](../architecture/adr/004-stage-baselines.md)、[工程交接](../architecture/engineering/pipeline.md#6-机器可检查交接)核对固定基线。R0 在仓库根运行 `python3 docs/architecture/engineering/check_handoff.py check docs/architecture/engineering/examples/r0-accepted.json` 并核对 ready 与 [Gate A 原件](../architecture/stages/R0-Acceptance.md)。后续阶段用对应交接及验收原件，不复用 R0 样例。理论、设计和复盘按[证据路线](../course-v2/pipeline.md#证据路线)查证。
- 同一授权、课号、版本和目标先核对运行记录，已交付且仍有效时直接回读。首课见 [L01 冻结基线](../acceptance/L01/README.md)。预览不推进选课顺序。遇旧版候选（如 [L01](../course-v2/l01-candidate/content.md)）且无有效新记录，从 S1 重新核证。旧 Reviewed 仅是历史事实，保留原文件、设计与审查记录。按 S2 重新研究设计，在获准隔离副本核对或修订源，S3 冻结为本次 Draft，重新双审和决策。不得传入旧判词、沿用历史摘要算法、补签、重复占号或直接构建。旧稿的开工 SHA、候选时态与当前用途不符时在源头处理。

## 专业门禁索引

| 任务 | 本仓判据与交接物 |
| --- | --- |
| `research` | 按[证据路线](../course-v2/pipeline.md#证据路线)核读原件，交主张与固定源码、调用关系、测试断言、Scenario、观测和限制的对应表。 |
| `design` | 用 Learning Plan §5–8 的课型、实验与理解标准和[教学规范](../../TEACHING-GUIDE.md)交设计稿，围绕同一文档助理问题解释机制、取舍、反例与迁移，区分运行图、知识依赖和实际调用。 |
| `author`、`content-fix` | 按[候选输入与检查](../course-v2/pipeline.md#2-写作-markdown-并检查来源与附件)和[渲染契约](../markdown-render-contract.md)交唯一正文、绑定及附件，重跑内容检查并交证据。 |
| `teaching`、`technical` | 按[阅读与专业门禁](../course-v2/pipeline.md#3-mar-阅读复核与质量门禁)分别交可见正文推演与逐条工程核验，覆盖[单元 Gate B](../../TEACHING-GUIDE.md#gate-b-教学质量检查)的适用内容项。 |
| `build` | 执行下方构建与静态回归，交独立离线 HTML 和可复核构建证据。 |
| `functional`、`visual` | 按[页面设计验收](../../DESIGN.md#7-生成者与设计验收)及单元 Gate B 核验真实页面，分别交操作与视觉证据。 |
| `page-fix` | 仅改获准的构建与呈现层输入，交差异、复现和回归证据。页面暴露的候选源问题（含绑定、图解）回内容环交 `content-fix`。禁止手改 HTML 产物。控件或共享资源缺陷超出范围时报告阻断。 |
| `delivery`、`release-check` | 交付席复算适用门禁和证据，核对正式区及个人进度未被提前改动。正式目标另核对[发布事务](../course-v2/pipeline.md#4-发布事务与-manifest-规则)与[授权](../refactoring/04-Refactoring-Roadmap.md)，发布后核验席回读实际结果。单元验收与阶段 Gate B 分开。 |

## 隔离构建

在仓库根按[本地构建与验证](../markdown-render-contract.md#本地构建与验证)准备散列锁定环境。以下 Bash 示例中，`py` 为该环境的 Python，`src` 为冻结的 `content.md`，`out` 为已授权且位于候选和 Git 工作区外的新建空目录。

```sh
set -eu
vendor=scripts/course_render/vendor
zip="$vendor/learning-design-system-0.3.0.zip"
node "$vendor/verify-vendor.mjs" "$vendor/vendor-lock.json" "$zip"
sha256sum "$vendor/vendor-lock.json" "$zip" scripts/course_render/requirements.txt
"$py" -m unittest discover -s scripts -p 'test_*.py' -v
"$py" scripts/build-course-preview.py --source "$src" --output "$out/preview.html"
"$py" scripts/build-course-preview.py --source "$src" --output "$out/repeat.html"
cmp "$out/preview.html" "$out/repeat.html"
sha256sum "$out/preview.html"
"$py" scripts/check-course-structure.py
"$py" docs/course-v2/course_map.py check
```

逐项记录版本、命令、退出码、正负例与正式区前后差异。检查跳过项和 C01–C06 覆盖，缺项须在隔离副本补验。页面两席对同一 `preview.html` 实测 C07、C08。现有 Builder 只生成预览。生产 CLI、正式发布链路与真实全流程验收的状态见 [STATUS](../../STATUS.md)。
