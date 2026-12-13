# L02 独立教学审查

mini-agent-runtime / L02 · /private/tmp/mar34-review.ftkcABke/project/docs/course-v2/toolkit-profile/L02  
Profile v1，Lesson Source 与 Review Report v1.0。MAR 规范基线 b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee，R0 源码 78be98ad43752c007767bf1e66d4d8bd3e09ab59。隔离输入按下列文件摘要识别。  
Codex GPT-6 (/root/rereview)，调用方确认独立于作者的新上下文。UTC 2026-12-13T07:51:47.281Z，Darwin arm64，Node v24.13.0，Toolkit 0.1.0-alpha.2（2e499b98c534b8b756ab88b18ae2476043e27c752fa7030c478c5c0c0a001710）。

## 候选摘要

```json
{
  "metadata_sha256": "763e75b49c0da31c82562f54e552fcb7671acfe8b483a33231143778147dace5",
  "body_sha256": "dbfdbec73e28537dd0ab690309dc93ec4b5f3859f6319378c412118e554f972d",
  "sources_sha256": "ee9135b3b983deb17698f3b8800d4f9183ac2893e0440f192c055c90976238de",
  "resources": {
    "trace": "e5305572832936ad070f8008e806f3a9cced9016de15f402f3722704fe70220f",
    "scenario": "d5b631fd992c16a853255306ab81bf4092928f40bffa928cbb32055a9c5766d1",
    "r0-go-run": "b5cf98648c0f28594f9d2c4b37a3545d2cd185a3f203f1cbb40995aed5715b50"
  }
}
```

## 读取清单

候选五文件为 lesson-source.json、content.md、sources.json、trace.mmd（trace）、r0-go-capture.txt（r0-go-run）。另有外部资源 integration/runtime_test.go（scenario）。  
固定 R0 来源为 model → internal/model/model.go、driver → internal/runtime/driver.go、protocol → internal/runtime/protocol.go、tests → integration/runtime_test.go，另查 internal/model/scripted.go 与 internal/document/document.go。基线来源为 acceptance → docs/architecture/stages/R0-Acceptance.md，另查 docs/architecture/engineering/examples/r0-accepted.json。对照 docs/course-v2/toolkit-profile/r0-l02-go.txt 与 docs/course-v2/l01/index.html 的前置内容。读取已安装 lesson-review 技能及 reviewing.md、上述两份 Toolkit 规范、review.schema.json 和锁文件版本。项目文档及 SHA-256 如下。

```
74e1f04f8bdf5f4439ab9a16c925f6761ada7276d68fe097ff8302bb014f3d4b  learning.yaml
bb95f7d2cc49468e8e4224a89625193c7cbc678fe3005d124457a9a80b7d18a4  AGENTS.md
01bba3eeb27b66110eba954caf3027fd67d44e2cb1670e9c3f3ab1610370bee8  STATUS.md
25ccdf1eab176a3d2509507abb8bd75f1b450899b30fc6b9174591763008c4e1  TEACHING-GUIDE.md
53a790915089a98558db2b6e5c9be8127207d5cfa2792e53c8243d88227e8b19  DESIGN.md
66053684df0c3467dc193323e46085c1a24dda96e1d35153997c395627a7d9a3  docs/refactoring/02-Runtime-Architecture-V2-Plan.md
d9fc213cfff00fc8ccd0cb8598a200b4be72756d7d13f731326b36fab67c7175  docs/refactoring/03-Learning-System-V2-Plan.md
8a0a78f023cf3c4533b91db295ac36c8ab30794cf0db42df27a9176c55094d01  docs/refactoring/04-Refactoring-Roadmap.md
587d16a5d150b8fff4017d25028e2f72d69c4f889e9e8528f63c0e1feef80ae1  docs/course-v2/knowledge-map.json
76353de9ad7faa6b60ba170e572d66b1d434ec0be0a04d39428c44c2048bdb8c  docs/course-v2/manifest.json
50dad5b064a142822d9015ff30fa044ab388b96ff5f63bb8f75c06200fa21140  docs/course-v2/pipeline.md
3bd2276ad71c60c7cd41dd45cdec8fcec3d07f5e3b1c0dcad869b9393e164c1e  docs/course-v2/R0-Gate-B.md
dbac7464be328feb5365ff576812211a30826219eaa058481867c05fcf8f9a45  docs/course-v2/toolkit-profile/README.md
ead8cf9afecbd8d39e5bcdeafe7d05e84d52be1ac4c92471d86f8c1a2ccc5016  docs/course-v2/toolkit-profile/issue34-handoff.md
```

## Actually run

下表时间均为 2026-12-13 UTC，环境同上。P 为 /private/tmp/mar34-review.ftkcABke/project，从该根目录运行。

- 07:49–07:50，读取技能、Profile、进度和规范，检查路径与版本。realpath 确认候选在内容根，ls 检查两个输出目录均报不存在，符合预期。node --input-type=module 按技能调用 loadProjectProfile(P)，退出 0，返回本项目、无扩展、仅 Markdown、关闭发布。无参 node "$PWD/.learning-toolkit/bin/learning-toolkit.mjs" 退出 2，CLI_USAGE。
- 07:50:05，`node "$PWD/.learning-toolkit/bin/learning-toolkit.mjs" validate --profile "$PWD" --lesson "$PWD/docs/course-v2/toolkit-profile/L02/lesson-source.json" --format json` 退出 0，diagnostics 为 []，只确认结构。
- 07:50 至签署时，按 reviewing.md 的 Node 脚本计算摘要，find 和 shasum -a 256 检查清单与原始字节，初次与完整读取后结果相同。cat、grep 读取候选、资源、代码、前置与验收原件成功。07:50:32 用本地 git --no-lazy-fetch cat-file blob 与 cmp 比对以上六份源码和两份工程文档，各自与相应固定提交逐字节一致，退出 0。

## Unverified

本次只读审查未执行课程或发布程序，以下工作须分别验收。

| criterion | outcome | evidence | location | severity | required_action |
|---|---|---|---|---|---|
| Go、实验与模型 | unverified | 审查权限只允许核读操作者采集结果，未自行复跑 Go、脚本模型、fixture、race、vet 或完整 Gate A | 正文32–45，r0-go-run | informational | MAR 专业复核确认隔离复跑及工程基线，真实 Provider 不在 R0 范围 |
| 页面与外链 | unverified | Markdown 范围未启动浏览器、渲染 Mermaid 或联网检查可达性 | trace、sources.json | informational | 有发布授权并构建页面后检查链接、离线、桌面、390px、键盘及无脚本体验 |
| 项目回归和所有者验收 | unverified | 独立审查不运行选择器、前置失败与重跑验证、#31 或审批 | pipeline.md §3 | informational | 操作者单独记录回归及负例，所有者核对同一摘要和 Reviewed 结果后决定是否接纳 |

## Findings

正文行号指 content.md，来源简称对应读取清单。

| criterion | outcome | evidence | location | severity | required_action |
|---|---|---|---|---|---|
| 目标与受众 | pass | 从已理解建议与执行的读者出发，要求写第二轮输入、调用次数及停止时历史，答案可比对 | 正文6–12，metadata.objectives | informational | none |
| 知识连续性 | pass | L01 v1.0 已发布且讲过完整组，K0 后以错填字段和重用 ID 深化 K1，符合 R0 运行机制型增量 | prerequisites，Learning Plan L02，manifest，L01:624–632，交接简报 | informational | none |
| 工程因果及可读性 | pass | 同一问题下，普通回答会混淆来源，半组无法证明完成。成对接纳解决歧义，代价是历史不能单独说明读取尝试。无需打开源码就能推导失败 | 正文6、17–25、45、59，driver:118–140 | informational | none |
| 对象与协议 | pass | Request 输入与 Response 输出分工明确。提议 ID 与结果字段各有所有者，assistant 自填同值同样非法，调用与最终回答互斥 | 正文17，model:25–57，protocol:66–82 | informational | none |
| 调用和生命周期 | pass | Run 初始化 user 与 seen，复制消息和参数交给 Generate，final 接纳后返回，工具组通过检查后入历史并登记 ID。无跨运行恢复承诺 | 正文19–25、41，driver:60–106、132–140，protocol:85–92 | informational | none |
| 取消与失败 | pass | 读取前检查发现取消不增工具次数，读取后至本组接纳前发现取消保留尝试，不接纳该组。已接纳组在下一轮停止时仍保留 | 正文21、25、43，driver:63–65、115–140，tests:276–329 | informational | none |
| 取消表述 | suggestion | “此后”依靠下一句限定范围。若直到新一轮才观察到取消，前一组已接纳 | 正文21，driver:136–140、63–65 | advisory | 可把“此后”限定为“从发起读取到本组接纳之前”，便于区分取消发生和发现的时间 |
| 版本和一手来源 | pass | 源码与最终验收文档分别固定到 R0 和基线，验收记录指回相同 R0。正文链接可在原件定位，无整段实现 | 正文17、21、30–39，sources.json 全五项，acceptance 基线与行为证据 | informational | none |
| 图文关系 | pass | 图示 user、提议、结果和下轮消息顺序，文字解释箭头及删去结果的后果，未表示网络或持久化 | 正文23，trace.mmd:1–4，metadata.resources.trace.alt | informational | none |
| 实验假设、参数及步骤 | pass | 先预测三种输入，再用 security-policy、c1 对照 R0-X01A/X02，隔离命令可重复执行。替换文档检验答案依赖 | 正文8–12、30–41，scenario，tests:18–33、52–99 | informational | none |
| 观察与解释 | pass | 正常 2/1，逐条核对请求消息与四条历史。错字段 1/0 且长度 1，重复 2/1 且长度 3、末条 ID 为 c1。两条异常的完整历史由源码推导 | 正文39–43，tests:40–50、81–95、133、167–185，driver:60、91–107、139 | informational | none |
| 证据边界 | pass | 采集附件含操作者、UTC、版本、环境、命令、三项顶层 PASS 和退出 0。与简报早一次采集区分。相同 ID、下一请求超限、半组均未冒充该次输出 | 正文39–45，r0-go-run 全文，tests:220–265，protocol:66–68 | informational | none |
| 理解验收 | pass | 可排除计数等于完成、同值即可越权填写两种误解。离线报表题要求迁移至结果失败及外部效果，答案仅末尾一份 | 正文48–59，acceptance 数组 | informational | none |
| 项目边界 | pass | 单一 draft 包，未列入仅含 L01 的发布记录。R0 只读、无真实 Provider 与持久化，未把后续能力提前当实测 | 正文6、25、39，status，STATUS、manifest、r0-accepted.json | informational | none |

## Outcome

**pass**。结论限上述 Markdown 候选，未授予 Content Ready、构建、发布或调度权限。正文、内容元数据、来源、资源、前置或基线变化时须重新绑定并独立复审。报告字节由 review.json 锁定，报告或记录变更须以新时间重新审查。
