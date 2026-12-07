# Issue #29 · 每日工程增量工作流验证记录

日期：2026-12-07｜类型：工作流设计与只读检查入口，不是 Runtime/阶段 Gate A/B｜Issue：[#29](https://github.com/linko-zhao/mini-agent-runtime/issues/29)

## 基线、范围与结论

| 项目 | 事实 |
| --- | --- |
| 开工 main | `aecb602fa768b43aefa56b147d738ab00be69ec7` |
| 固定 R0 Gate A | `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，历史证据不变 |
| 本次范围 | Engineering Pipeline、JSON 任务/交接模板、只读检查器及测试、R0/R1 示例、STATUS 索引 |
| 非范围 | R1–R7 实现、Go/CI 行为变更、HTML、发布、标签、个人工作区、归档和调度 |
| 结论 | R0 历史交接可复验为 `ready`；未批准的 R1a 候选被阻断，不取得任何实现授权 |

工作流引用现有 [Roadmap](../../refactoring/04-Refactoring-Roadmap.md)、[ADR](../adr/README.md)、[R0 规格](../stages/R0.md) 和 [R0 CI](../../../.github/workflows/r0.yml)，没有建立第二套治理或 Runtime。

## 最小交接契约

[Pipeline](../engineering/pipeline.md) 规定单问题选题、影响分析、详细 spec/ADR、独立实现授权、可写路径、适用不变量、六类实现证据、失败停止、固定 SHA、未验证项和交接产物。[模板](../engineering/handoff-template.json) 将这些字段变成一份可复用 JSON；候选任务没有真实结果时不能交接。

[检查器](../engineering/check_handoff.py) 只验证结构、授权路径包含关系、实现所需 `regular/race/vet/build/architecture/scenario` 类别、成功结果与交接 SHA 一致。它不执行测试、不查询授权服务，也不替代人工判断范围是否语义上足够小。退出 `0/1/2` 分别表示 ready、预期 blocked、记录格式错误。

## R0 正常交接演示

输入 [r0-accepted.json](../engineering/examples/r0-accepted.json)，事实来源为固定 [R0 Gate A](../stages/R0-Acceptance.md)。矩阵记录普通、race、vet、build、架构与 R0-X01A/B、X02–X07 场景证据，结果 SHA 均为上述 Gate A 完整 SHA。

```sh
python3 docs/architecture/engineering/check_handoff.py check \
  docs/architecture/engineering/examples/r0-accepted.json
```

真实结果：退出 `0`，输出 `status: ready`、`id: R0-minimal-agent`，`blockers` 为空。这只是把历史证据转换为当前交接格式，不重新宣称或移动 R0 基线。

## 未批准 R1 阻断演示

输入 [r1-unapproved.json](../engineering/examples/r1-unapproved.json)。[Issue #23](https://github.com/linko-zhao/mini-agent-runtime/issues/23) 明确只是 Epic 跟踪；STATUS 显示 R1a 无批准详细规格、无实现授权。候选范围仅用于证明阻断，没有创建 `internal/tool` 或修改 Driver。

```sh
python3 docs/architecture/engineering/check_handoff.py check \
  docs/architecture/engineering/examples/r1-unapproved.json
```

真实结果：退出 `1`，输出 `status: blocked`。阻断项包括 `spec is not approved`、`implementation is not authorized`、`no authorized write paths`、三个越界候选路径、六类结果缺失、无交接 SHA/产物。没有执行候选 R1 测试或产生工具 I/O。

## TDD 与真实验证

公共测试缝是检查器 CLI，不调用其内部函数。先在检查器不存在时运行测试，真实结果为 5 个测试方法、10 个失败/子测试失败，原因是 CLI 文件不存在；随后最小实现并通过下列检查。

平台：Linux amd64；Python `3.14.4`；本地 Go 命令报告 `go1.27.0 linux/amd64`。本记录不把文档检查写成远端 CI 结果。

| 命令 | 真实结果 |
| --- | --- |
| `python3 -m unittest docs/architecture/engineering/check_handoff_test.py` | 5 个测试通过；覆盖 ready、未授权阻断、六类证据缺失、越界路径、结果 SHA 不一致 |
| R0 示例检查命令 | 退出 `0`，`ready` |
| R1 示例检查命令 | 退出 `1`，`blocked`，阻断原因符合未批准状态 |

## 双轴审查

固定点为开工 SHA `aecb602fa768b43aefa56b147d738ab00be69ec7`，审查提交为 `5fc979276ec3c1cbeacfce2717cbaf47d39f1dcc`。Standards 轴未发现 AGENTS 规范违例或可操作 smell；Spec 轴未发现缺失、scope creep 或错误实现，两轴均为 0 findings。审查后修正示例的 R0 开工 SHA 为历史记录中的 `b9e879d1bfd5b1c9a91aa9d0d9f37cd6dca1e78d`，并在 STATUS 和本记录固定验证结果提交；R0 验收 SHA 保持不变。

## Gap、未验证项与后续依赖

- 检查器只验证交接记录内部一致性；授权真实性、原始测试日志和单问题语义仍需人工回读。
- 本次没有运行远端 CI，没有新增 macOS/Windows 证据，也没有重新执行固定 R0 的全部历史场景。
- R1a 后续仍需独立详细规格、Registry/授权/错误与重试等必要 ADR、明确实现授权、真实测试矩阵和验收；R1b 另需 Provider/MCP 选型。
- 日增量通过不等于阶段 Gate A；纯理论/复盘按固定证据交付，不强制改代码。课程、发布、标签和自动化仍需各自授权。
- Go、`go.mod`、CI、课程、个人工作区、两个历史归档和旧调度均未修改。

## 改动文件与交付

- `docs/architecture/engineering/pipeline.md`
- `docs/architecture/engineering/handoff-template.json`
- `docs/architecture/engineering/check_handoff.py`
- `docs/architecture/engineering/check_handoff_test.py`
- `docs/architecture/engineering/examples/r0-accepted.json`
- `docs/architecture/engineering/examples/r1-unapproved.json`
- `docs/architecture/reviews/2026-12-07-issue-29-engineering-pipeline.md`（本记录）
- `STATUS.md`（仅新增工作流证据索引，实现状态仍为仅 R0 Accepted）

| 项目 | 完整 SHA |
| --- | --- |
| 开工基线 | `aecb602fa768b43aefa56b147d738ab00be69ec7` |
| 验证结果提交 | `5fc979276ec3c1cbeacfce2717cbaf47d39f1dcc` |

后续审查修正只固定证据、处理审查发现并完成最终验证，不改变 R0/R1 演示结论。本 Issue 不代替后续工程、发布或调度授权。
