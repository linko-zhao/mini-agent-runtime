# #34 · L02 阅读验收（Content Ready）

[阅读讲义](L02/content.md) · [独立报告](run/round-0-review-0/review.md) · [审查结果](run/result.json) · [原始实验记录](L02/r0-go-capture.txt)

请先写下开篇三种情形的预测，再对照实验和文末迁移题。阅读时重点看两件事：能否解释谁填写结果 ID，以及为什么一次读取尝试可能没有对应的已接纳消息。若有推不出的步骤，请记录卡住的段落和缺少的条件。

## 版本与范围

2026-12-13，用户授权 alpha.4 隔离接入及正向闭环，止于所有者阅读前。远端 main 为 `b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee`。从本地 `2e15b97bbfd0c2a4aaf03561db26635083968a4f` 提取 [v5](../L02/content.md) 与交接材料。沿用 L01 → L02、K0 → K1 和 R0 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。本轮只修订取消窗口与候选历史的讲解，明确 Driver 在何时计数、检查及接纳。原 v5 报告只适用于原稿。

固定 Toolkit `0.1.0-alpha.4`，源提交 `2415e6778ea5b5b9ce17f2cd7f35bcd11b88b8d5aac9c131a5e5931d50424f85`，包树 SHA-256 为 `7cbd1700cc5b2ecc8cbcdf39de66187fa78e85d0330eb6809c30425f0a945476`。核对 release.json 及其逐文件摘要。Profile、Source、Review、宿主计划均为 v1。[运行记录](run/run.json) 含清单摘要、安装锁摘要、权限、输入及 v5 基线。使用宿主 Standard，作者和独立审查分开，角色仅用固定本地资料，不宣称操作系统强制隔离。未启用根 Profile、LDS 或渲染器，正式流程沿用原基线。

## 复验记录

Darwin arm64，Node v24.13.0，Go 1.27.4，Python 3.15.2。首次用 git archive 还原时缺 Git 对象，选择器和宿主预检拒绝。改用同一提交的独立 Git 检出后，预检又指出执行记录缺少单独的输入摘要。补入 r0-go-capture.txt 原件摘要后通过，未改动实验记录。

复跑时在新检出的开工基线按[原交接](../README.md)还原 v5，使用固定包安装及 verify。取 run/run.json 的 plan 对象作为宿主计划。P 为隔离项目，R 为项目外全新运行目录。作者只编辑预检指定的 Draft，审查者使用本轮新分配的调用标识和输出目录。

```sh
cli="$P/.learning-toolkit/bin/learning-toolkit.mjs"
node "$cli" lesson-check --project "$P" --plan "$PLAN" --output "$R" --format json
# 作者完成修订后
node "$cli" validate --profile "$P" --lesson "$P/docs/course-v2/toolkit-profile/L02/lesson-source.json" --format json
node "$cli" lesson-check --run "$R" --author-context "$AUTHOR_CONTEXT" --format json
# 全新独立上下文交付报告对后
node "$cli" lesson-check --run "$R" --format json
```

- 选题 check、next 与 R0 交接检查均通过。正式发布仅 L01。课程结构检查通过，`python3 -B -m unittest discover -s scripts -p 'test_*.py'` 通过 11 项。
- 在隔离项目执行讲义中的三项集成测试、`go test -count=1 ./...` 和 `go vet ./...`，均退出 0。保留原采集时间和证据等级。
- 两次以 L03 依赖未批准的 L02 预检均退出 1，PREREQUISITE_INCOMPLETE。故意让 engineering 与 inputs 摘要冲突得到 WORKFLOW_PLAN，两处一致但与原件不符得到 WORKFLOW_INPUT。均未生成结果。
- 安装、verify、修正后的预检、Validator、作者绑定和最终收取均退出 0，零诊断。独立审查 pass，通用与 MAR 专业门禁均通过。隔离项目已跟踪文件无变化，正式 L01、manifest、STATUS 与 Runtime 均未改动。

## 所有者复核

2026-12-13，课程所有者在 #34 对话中确认「已阅读，可通过」。阅读验收通过，绑定提交 `54c3f2591dc21bfa835a3760e026731da8aee8ad` 的 L02 讲义与下列 Reviewed 结果。复核时远端 main、固定输入和安装锁均未变化，运行目录中的候选与报告和仓库记录逐字节一致。

所有者随后确认已执行 `lesson-approve`。[批准凭证](run/content-ready.json) 记录的批准人为 `linko-zhao`，项目为 `mini-agent-runtime`，单元为 L02。凭证绑定的 [Reviewed 结果](run/result.json) SHA-256 为 `1dfec105c379ae6132e81e70c7bbc817cecd85eb264c963934c9e4e0cb323816`，与阅读验收时一致。

从 `/private/tmp/mar34-alpha4.hB5uSCJX/review` 原样归档批准凭证，文件 SHA-256 为 `d32d567df640189e331f008f26e90d11f5c2d9eae9d2aa88f4f4c592ca09fa0b`。批准后重新比对固定输入、运行记录、独立报告、候选和附件，摘要一致。固定安装的 `verify` 和单课 `validate` 均退出 0，零诊断。远端 main 仍为开工基线。

**L02 Markdown 内容已通过验收，尚未发布。** 按宿主契约，源包保留 Draft，审查结果保留 Reviewed，独立批准凭证记录 Content Ready。未构建 HTML、变更正式清单或启用调度。
