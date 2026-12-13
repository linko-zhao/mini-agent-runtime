# mini-agent-runtime / L02 独立审查

候选位于项目根 P 的 docs/course-v2/toolkit-profile/L02。P 为 /private/var/folders/mx/j1c6sp0j3j30jgmdsdk2fzn00000gn/T/mar-issue34-l02.IhVGElQ3/subagents.pefDzWfw/project。Profile v1 learning.yaml SHA-256 为 74e1f04f8bdf5f4439ab9a16c925f6761ada7276d68fe097ff8302bb014f3d4b。项目规范及 acceptance 取自 b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee，Go 来源取自 78be98ad43752c007767bf1e66d4d8bd3e09ab59。使用 Source v1、Review Report v1。

独立审查者 Codex GPT-6 /root/spec，调用方确认与作者分离。UTC 2026-12-13T07:48:30Z。Darwin arm64，Node v24.13.0，Toolkit 0.1.0-alpha.2，包 SHA-256 f91870758e7e5f9b8fb5eb192d73211d1249aa120336802f5a16c88feb9737e4。

## Candidate digest

```json
{
  "metadata_sha256": "763e75b49c0da31c82562f54e552fcb7671acfe8b483a33231143778147dace5",
  "body_sha256": "3acf819fb88a2eb7f180a3d1d370046b05097913db5bde82a3026bf2ef6720e1",
  "sources_sha256": "ee9135b3b983deb17698f3b8800d4f9183ac2893e0440f192c055c90976238de",
  "resources": {
    "trace": "e5305572832936ad070f8008e806f3a9cced9016de15f402f3722704fe70220f",
    "scenario": "d5b631fd992c16a853255306ab81bf4092928f40bffa928cbb32055a9c5766d1",
    "r0-go-run": "b5cf98648c0f28594f9d2c4b37a3545d2cd185a3f203f1cbb40995aed5715b50"
  }
}
```

## 输入

- 全读 lesson-source.json、content.md、sources.json、trace.mmd、r0-go-capture.txt。外部资源 scenario 为 integration/runtime_test.go，读取全文件字节计算摘要，审阅 1–185、285–323 等相关行。
- model 对应 internal/model/model.go，driver、protocol 分别对应 internal/runtime/driver.go、internal/runtime/protocol.go，tests 对应上述集成测试，acceptance 对应 docs/architecture/stages/R0-Acceptance.md。另核对 docs/architecture/engineering/examples/r0-accepted.json 相关条目。
- 项目依据包括 AGENTS.md、STATUS.md、TEACHING-GUIDE.md、DESIGN.md，docs/refactoring/02、03、04 的 R0、课型与职责相关章节，docs/course-v2 下的 manifest.json、knowledge-map.json、R0-Gate-B.md、pipeline.md 相关条目及 toolkit-profile 下的 README.md、issue34-handoff.md、r0-l02-go.txt。无 Profile 扩展。安装版 lesson-review、references/reviewing.md、spec/lesson-source-v1.md、spec/review-report-v1.md、schemas/review.schema.json。

## Actually run

下列只读操作均在本次审查期间完成，时间采用上述审查记录 UTC，项目命令从 P 执行。

- Node 以安装版 src/profile.js 的 loadProjectProfile(P) 解析成功，发布禁用。node "$PWD/.learning-toolkit/bin/learning-toolkit.mjs" 返回 2 和 CLI_USAGE。realpath 与目录清单确认候选在内容根内，输出及暂存均不存在。
- `node "$PWD/.learning-toolkit/bin/learning-toolkit.mjs" validate --profile "$PWD" --lesson "$PWD/docs/course-v2/toolkit-profile/L02/lesson-source.json" --format json` 退出 0，diagnostics 为空，仅结构通过。
- 工作区 git diff --merge-base b735176 与 git log b735176..HEAD --oneline 为空。git ls-files --others --exclude-standard 仅列 #34 九个输入和候选文件。git diff 对照两提交 internal、integration 无差异，git show 配合 cmp 核对上述五项来源退出 0。通过 cat、grep、sed、diff 核对原文和附件。交接日志与附件 cmp 为 1，两次采集 UTC 分别为 03:16:51、03:44:03，顺序和记录头有别，采用候选明确标识的后一次。
- 使用 Node json-canonicalize 去除 status、review 后计算元数据摘要，原始文件用 SHA-256，find 与 shasum 记录五文件清单。首读及核对后摘要一致。

## Outcome — changes-required

两处表述影响读者推导计数和判断断言覆盖范围。固定来源齐全，未发现伪造执行或前置缺失。

| criterion | outcome | evidence | location | severity | required_action |
|---|---|---|---|---|---|
| 目标与受众 | pass | 从已有闭环知识提出能否重建下一轮输入的问题，要求写出角色、ID 与次数 | content.md 4–12，objectives | informational | none |
| 知识连续性 | pass | L01 v1.0 已发布，K0 到 K1 对应 R0，未声称已有 Provider | 6，prerequisites，学习计划 §4.1，manifest.units[0] | informational | none |
| 核心机制 | pass | 模型提议与工具结果分属不同字段，助手填同值仍非法 | 17、40，model 25–57，protocol 66–81 | informational | none |
| 工程因果与取舍 | pass | 丢来源或仅存提议都会妨碍判断，成对接纳支持下一轮解释，无法证明外部效果 | 6、19–23、43，driver 118–140 | informational | none |
| 对象、调用和所有权 | pass | Run 创建历史并复制参数供 Generate 读取，final 直接接纳并返回，重复 ID 在读前停止，已用集合仅属于本次 Run | 17–23、39–41，driver 60–112、139–140，protocol 85–92 | informational | none |
| 取消与生命周期 | required | “取消或结果检查失败时，尝试已经发生”容易把所有取消都计一次读取。模型内取消和工具内取消均只留下 user，计数分别为 1／0 与 1／1 | 19，driver 83–87、115–122、136–139，tests 313–319，acceptance 49 | required | 区分进入读取前检测到取消和已进入读取后检测到取消，指出本次工具计数是否增加。无需扩讲预算 |
| 版本与一手来源 | pass | 实现及测试固定到 R0，验收文件固定到记录该基线的后续提交，源码链接与本地原件对应 | 17、19、28、30、37，sources.json 全五项，acceptance 7、46–47 | informational | none |
| 图文一致 | pass | 正常序列中 c1 两次出现，图示和文字替代均指向下一请求 | 21、39，trace.mmd 1–4，trace.alt，tests 62–66、88–90 | informational | none |
| 实验预测与对照 | pass | 先写三条预测，再按 security-policy 和 c1 复跑。正常、错误字段、重复 ID 得出 2／1、1／0、2／1，结合停止点可定位偏差 | 8–12、28–43，scenario，tests 18–21、52–99、120–185 | informational | none |
| 实测与设计反例 | pass | 原始记录包含命令、采集人、环境、时间、版本、三个测试通过与退出码。等值 ID 和半组均明确限定为源码判断或推演 | 37、40、43，r0-go-run，r0-go-capture.txt，tests.verification | informational | none |
| 断言覆盖范围 | required | “下列计数和历史来自通过的测试断言”对 X02 范围过宽。X01A 深比较请求和历史。错误 ID 只检查历史长度，重复 ID 另查末条关联 ID。各条角色由实现补足 | 37–41，tests 40–49、84–90、167–185，driver 60、105–106、132–140 | required | 分开描述完整历史断言和长度／末条 ID 断言，注明 X02 的角色序列结合 Driver 推导 |
| 理解与迁移 | pass | 反问次数能否证明接纳，迁移至报表校验失败，能识别将尝试当完成和由提议者自证的误解。末尾独立答案可跳转 | 46–57，acceptance 章节、answers 锚点 | informational | none |
| MAR 交付范围 | pass | 运行机制型正文无完整实现，元数据 draft，仅 L01 正式发布。独立审查不能替代维护者验收 | lesson-source.json，pipeline §2–3，STATUS 与 manifest | informational | none |
| Unverified | unverified | 本次仅静态审阅，未独立执行 Go 测试、实验、模型、MAR 回归、失败与重跑验证、所有者复核。未联网打开链接，未渲染 Mermaid 或检查浏览器 | #34，pipeline §3，TEACHING-GUIDE 门禁 | informational | 操作者另核验工程与流程，维护者复核新摘要。页面与外链可达性留至获准构建和发布前检查 |

## Candidate unchanged

不改候选或发布状态。修订后需重新计算完整摘要并独立复审。本报告仅绑定上述摘要，报告本身的哈希见 review.json。