# L02 独立教学与 MAR 专业审查

**pass**。本次审查只覆盖 mini-agent-runtime 的 docs/course-v2/toolkit-profile/L02 Markdown 草稿。未批准 Content Ready 或发布。候选、前置或证据改变须重新独立审查。

项目基线 b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee，R0 来源 78be98ad43752c007767bf1e66d4d8bd3e09ab59。隔离 Profile v1 及交接文件以 host.json 锁定。使用 Toolkit v0.1.0-alpha.4 的 Source / Review Report / Workflow v1 和 Node v24.13.0。

独立审查员 Codex (GPT-6) /root/mar34_alpha4_review，UTC 2026-12-13T09:49:14.676Z。

## 候选摘要与原始文件清单

```text
{"metadata_sha256":"763e75b49c0da31c82562f54e552fcb7671acfe8b483a33231143778147dace5","body_sha256":"0a6473c1ea702a082996799341f83b9cd85fc98235fd359b7993a350a3902b9c","sources_sha256":"ee9135b3b983deb17698f3b8800d4f9183ac2893e0440f192c055c90976238de","resources":{"trace":"e5305572832936ad070f8008e806f3a9cced9016de15f402f3722704fe70220f","scenario":"d5b631fd992c16a853255306ab81bf4092928f40bffa928cbb32055a9c5766d1","r0-go-run":"b5cf98648c0f28594f9d2c4b37a3545d2cd185a3f203f1cbb40995aed5715b50"}}
[
  [
    'content.md',
    '0a6473c1ea702a082996799341f83b9cd85fc98235fd359b7993a350a3902b9c'
  ],
  [
    'lesson-source.json',
    '936fae4a34c9480aea81a11c927fc47bf8399a1b1bd161e9af6baacf672ac65f'
  ],
  [
    'r0-go-capture.txt',
    'b5cf98648c0f28594f9d2c4b37a3545d2cd185a3f203f1cbb40995aed5715b50'
  ],
  [
    'sources.json',
    'ee9135b3b983deb17698f3b8800d4f9183ac2893e0440f192c055c90976238de'
  ],
  [
    'trace.mmd',
    'e5305572832936ad070f8008e806f3a9cced9016de15f402f3722704fe70220f'
  ]
]
```

## 阅读范围

读取 learning.yaml、AGENTS.md、STATUS.md、TEACHING-GUIDE.md、DESIGN.md、docs/refactoring 下 02/03/04 的相关章节，以及 docs/course-v2 下的 knowledge-map.json、manifest.json、R0-Gate-B.md、l01/index.html 前置讲解、pipeline.md 与 toolkit-profile 下的 README.md、issue34-handoff.md 和 r0-l02-go.txt。

通读以上候选五文件和外部资源 integration/runtime_test.go。下文正文行号指 content.md。来源 model、driver、protocol、tests 依次对应 internal/model/model.go、internal/runtime/driver.go、internal/runtime/protocol.go、integration/runtime_test.go。另查 internal/model/scripted.go、internal/document/document.go。acceptance 对应项目基线 docs/architecture/stages/R0-Acceptance.md，另查 docs/architecture/engineering/examples/r0-accepted.json。

## Workflow evidence v1
```json
{
  "invocation": "2621c740-18db-47d9-984d-8fe1a8d135c4",
  "context": "/root/mar34_alpha4_review",
  "provenance": {
    "model": "Codex (GPT-6)",
    "tool_version": "Learning Toolkit v0.1.0-alpha.4, Node v24.13.0, Git 2.54.0 (Apple Git-157), Codex exec_command（宿主未提供构建号）",
    "native_permissions": "Darwin arm64，workspace-write，网络受限。宿主授权只读指定材料，仅写指定审查目录。推理服务 https://chatgpt.com，未访问外网或提权。",
    "limitations": "调用方确认新上下文，与作者分离。宿主共享文件系统，任务范围靠逻辑约束，无独立 OS 只读隔离。"
  },
  "actually_run": [
    "2026-12-13 09:47–09:48 UTC，Darwin arm64，Node v24.13.0。按技能用 node --input-type=module 导入 .learning-toolkit/src/profile.js 调用 loadProjectProfile($PWD)，返回 Profile v1。node .learning-toolkit/bin/learning-toolkit.mjs 退出 2，CLI_USAGE 符合预期。ls 与 realpath 确认输出和 staging 均不存在，父目录在项目之外。",
    "同一时段和环境，node .learning-toolkit/bin/learning-toolkit.mjs validate --profile \"$PWD\" --lesson \"$PWD/docs/course-v2/toolkit-profile/L02/lesson-source.json\" --format json 退出 0，diagnostics=[]，仅证明结构有效。",
    "同一时段和环境，git rev-parse HEAD、git show 与 Node SHA-256 对照退出 0，固定源码、验收及清单输入匹配（旧 L02 评审排除）。cat、nl、sed、rg 读取下列材料。diff -u 比较两份采集记录返回差异，采集时间、命令头尾、子测试顺序和耗时不同，通过集合相同。",
    "同一时段和环境，Node json-canonicalize 与 crypto 计算 Source v1 摘要及逐文件原始哈希，通读前后相同。"
  ],
  "unverified": [
    "受只读任务限制，未运行 Go、实验、真实模型、race、vet 或 Gate A。实测归属原采集者。工程复验需另行授权在对应提交隔离执行。",
    "未执行项目脚本和 Profile argv。由维护者另核 #31 回归、选题和正式清单一致性。本次不作内容批准。",
    "未联网验证 GitHub 可用性，已核本地 Git 原文。未执行 Mermaid、HTML、浏览器、无障碍或读者验收，构建后发布前另测链接、桌面、390px、键盘、离线和无 JS。"
  ],
  "findings": [
    {
      "criterion": "objectives",
      "outcome": "pass",
      "evidence": "从安全规范提问，让已学 L01 的读者预写三种调用计数、角色、ID 与终态，能检验第二轮推演能力。",
      "location": "content.md:4–12，lesson-source.json objectives",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "continuity",
      "outcome": "pass",
      "evidence": "L01 已介绍模型建议与执行的分工。K0 支撑 K1，目标收窄至两轮关联和半组，符合 L02 运行机制型安排。",
      "location": "正文 6–12，prerequisites，Learning Plan:67,122–125，knowledge-map.json:10–21，L01 Gate B",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "mechanism",
      "outcome": "pass",
      "evidence": "assistant 的结果字段必须为空。同值也不能绕过角色校验。已用集合仅在本次 Run 接纳后更新，重复时保留首组。",
      "location": "正文 17–27,44–45，protocol:66–82，driver:60–61,104–107,132–140",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "engineering",
      "outcome": "pass",
      "evidence": "把工具文本当成回答会丢失来源，只存提议也无法确认完成。成对接纳保留关联，代价是已发生的尝试可能不在历史中。下一请求超限反例可由赋值前返回推出。",
      "location": "正文 6,21–27,47，driver:115–140，tests:214–266",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "source-code",
      "outcome": "pass",
      "evidence": "Driver 建立 user 历史，复制 Call 和参数，计数后调用 Generate。合法 final 接纳即返回。工具调用前检查额度和取消，读取后还需通过结果、请求大小和取消检查。",
      "location": "正文 17–23,43，model:25–57，protocol:85–103，driver:60–141",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "primary-sources",
      "outcome": "pass",
      "evidence": "四份 Go 来源逐一对应 R0 Git 原件。验收文档取项目基线，文档列出的验收 SHA 与代码一致。脚本按关联 ID 取结果，固定文档核对 security-policy。",
      "location": "sources.json model/driver/protocol/tests/acceptance，R0-Acceptance.md:3–13，scripted.go:16–41，document.go:9–24",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "diagrams",
      "outcome": "pass",
      "evidence": "图按 user、assistant 提议、tool 结果顺序指向下一次 Generate。两个 c1 字段不同，正文说明箭头语义，替代文字包含完整序列。",
      "location": "trace.mmd:1–4，正文 25,43，trace.alt，tests:62–66,88–90",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "experiments",
      "outcome": "pass",
      "evidence": "预测先于观察。固定文档及 c1、隔离复跑命令和结果齐全。正常为 2/1、历史 4，替换内容改变回答。非法字段为 1/0、历史 1，重复为 2/1、历史 3，后两者均为协议错误。",
      "location": "正文 8–12,32–47，scenario，tests:40–99,120–143,167–185",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "evidence",
      "outcome": "pass",
      "evidence": "03:44:03Z 的独立附件记录采集者、环境、SHA、命令和退出 0，三个顶层测试通过。03:16:51Z 的交接文件是另一次记录。正文区分 PASS、断言、同值字段推论及半组假设。",
      "location": "正文 41–47，r0-go-run，r0-go-capture.txt，toolkit-profile/r0-l02-go.txt，tests:133,167–185",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "acceptance",
      "outcome": "pass",
      "evidence": "先问尝试与接纳、同值与权限，再用 job-7 校验失败检验迁移。末尾答案拒绝用执行次数证明完成，并指出外部写效果另需证据。",
      "location": "正文 49–61，#answers",
      "severity": "informational",
      "required_action": "none"
    },
    {
      "criterion": "project-contract",
      "outcome": "pass",
      "evidence": "MAR 专业判断通过。无需打开源码就能推出取消前后计数和历史，正常及两条异常与 R0-X01A、R0-X02 相合。固定只读范围明确，未把恢复或真实 Provider 当作实现。清单只有 L01，L02 仍为隔离草稿。",
      "location": "正文 6,19–27,41–47,61，STATUS.md:38，manifest.json，pipeline.md:48–69，r0-accepted.json invariants",
      "severity": "informational",
      "required_action": "none"
    }
  ]
}
```
