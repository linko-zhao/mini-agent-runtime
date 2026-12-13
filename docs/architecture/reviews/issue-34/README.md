# #34 · L02 Markdown 独立审查

[alpha.4 阅读验收与 Content Ready 凭证](alpha4/README.md) · 下文保留 alpha.2 阶段的审查记录。

[阅读修订稿](L02/content.md) · [来源](L02/sources.json) · [原始实验记录](L02/r0-go-capture.txt) · [制作交接](issue34-handoff.md)

2026-12-13，Darwin arm64。开工时本地与远端 main 均为 `b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee`。选择器只认 L01 已发布，K0 → K1，L02 ready。沿用 #34 单独制作的 Markdown 草稿。历史 [L02 HTML 试点](../../../course-v2/l02-candidate/REVIEW.md) 仍保留原状态。

## 审查与修订

[首审](v4-review/review.md) 对 [v4](https://github.com/linko-zhao/mini-agent-runtime/tree/66e740987e170561951ba72694184a2645e1e94d/docs/architecture/reviews/issue-34/L02) 提出两项必改，见[摘要](v4-review/review.json)。v5 仅修订正文，补足 X01A 第二轮返回条件，并按以下证据收窄结论。

- Driver.Run 在读取前发现取消时不增加工具计数。进入读取后才发现取消，尝试已计数，新组未接纳。见固定 R0 的 `internal/runtime/driver.go:115–140`。
- X01A 比对完整请求和历史。X02 错 ID 只就历史检查长度，重复 ID 还检查末条关联 ID。完整角色序列结合 Driver 推导。见 `integration/runtime_test.go:40–49,84–90,167–185`。

[v5 独立复审](v5-review/review.md) 通过，见[完整候选摘要与报告绑定](v5-review/review.json)。两轮报告均以安装包的 Review Schema、报告原始字节及 candidateDigest 复核。无未解决的必改项。复审建议进一步限定取消窗口，阅读时以本次读取开始至本组接纳前为界，接纳后取消不会撤销已接纳的组。保留通过复审的原文供所有者核对。

## 复现与隔离

[输入清单](approved-inputs.json) 锁定 Profile、规范、进度、七项工程原件及 Toolkit 清单。Go 来源为 R0 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，验收记录取开工 main。两提交的 go.mod、cmd、internal、integration 无差异。固定 Toolkit `0.1.0-alpha.2`，提交 `2e499b98c534b8b756ab88b18ae2476043e27c752fa7030c478c5c0c0a001710`，Node v24.13.0，Profile、Source 和 Review v1。仅供隔离复验，原 MAR 流程继续有效。

在空目录 P 解开开工 main 的 git archive。将本目录 learning.yaml 放到 P 根，将 L02、issue34-handoff.md、r0-l02-go.txt 放到 P 的 docs/course-v2/toolkit-profile 下。后者是交接时的早期输出，课内另附带完整命令的采集记录。核对原件与清单后，用固定离线包 B 执行以下命令。安装、核验和 v4、v5 各两次校验均退出 0，零诊断。

```sh
node "$B/bin/learning-toolkit.mjs" install --package "$B" --project "$P" --format json
cli="$P/.learning-toolkit/bin/learning-toolkit.mjs"
node "$cli" verify --project "$P" --format json
node "$cli" validate --profile "$P" --lesson "$P/docs/course-v2/toolkit-profile/L02/lesson-source.json" --format json
```

| 操作者复验 | 结果 |
| --- | --- |
| `python3 docs/course-v2/course_map.py check`、同入口 `next`、`python3 docs/architecture/engineering/check_handoff.py check docs/architecture/engineering/examples/r0-accepted.json` | 退出 0，15 个知识主题，L02 与 R0 交接均 ready |
| `python3 scripts/check-course-structure.py`、`python3 -m unittest discover -s scripts -p 'test_*.py'` | 退出 0，正式 L01 结构通过，11 项测试通过 |
| 在 P 以 Go 1.27.4、GOPROXY=off、GOFLAGS=-buildvcs=false 运行 `go test -count=1 ./integration -run 'TestR0X(01A\|02)'`、`go test -count=1 ./...`、`go vet ./...`、`go test -race -count=1 ./...` | 均退出 0 |
| 另一份不含候选的快照中用 `lesson-run --project P --plan PLAN --output OUT --format json` 验证预检 | L03 依赖未批准的 L02，两次新输出均退出 1，PREREQUISITE_INCOMPLETE。复用首个输出退出 1，WORKFLOW_CONFLICT。移出 R0-Acceptance.md 后以 L02 计划运行退出 1，WORKFLOW_ENGINEERING |
| 比对两份快照与工作树的 STATUS、manifest、正式 L01 页面 | 逐字节相同 |

负例计划只取输入清单的 id、content_root、package_manifest、prerequisites、engineering，附 version 1、author 为 /usr/bin/false、reviewer 为 /usr/bin/true。前置负例改成 L03 依赖 L02。仅检查启动前阻断，未运行生产 worker。

本次直接使用独立 lesson-review，未跑完整正向 lesson-run，无可供 lesson-approve 的 result_sha256。所有者复核待完成，源包保持 Draft。未构建 HTML、验证浏览器、发布、启用根 Profile 或调度，也未重新验收整个 R0。
