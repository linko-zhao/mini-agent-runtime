# Daily Engineering Pipeline · 每日工程增量工作流

状态：Issue #29 Design baseline｜适用：R0 后续验收子里的增量与 R1–R7。当前能力和授权以 [STATUS](../../../STATUS.md) 为准；本文件不授予实现、发布、标签或调度权限。

规范来源：[Roadmap](../../refactoring/04-Refactoring-Roadmap.md) · [Runtime Plan](../../refactoring/02-Runtime-Architecture-V2-Plan.md) · [ADR 索引](../adr/README.md) · [R0 规格](../stages/R0.md) · [现有 CI](../../../.github/workflows/r0.yml)。冲突时先停止并记录 Gap，不静默选择较宽松的规则。

## 1. 一次只解决一个工程问题

每个增量有唯一 ID、一个可观察的问题和一种交付类型：

| 类型 | 必需交付 | 不得宣称 |
| --- | --- | --- |
| `design` | 研究来源、影响分析、候选/取舍、已批准 spec 或 ADR、设计审查 | 已实现、已运行或通过 Gate A |
| `theory` | 固定历史/已批准设计证据、无代码推演或理解验收 | 新 Runtime 能力或新工程基线 |
| `implementation` | 真实主链路、完整测试矩阵、固定结果 SHA、验收记录和 STATUS 更新 | 整个阶段 Accepted，除非阶段退出条件另行通过 |

选题时记录开工 main 完整 SHA、前置验收、涉及模块和公共行为缝。一个增量不得实现整阶段，也不得捆绑多项无关能力；发现第二个独立问题时停止并另立增量。纯理论/复盘可以没有代码变更，不得为制造工作量改 Runtime。

## 2. 开工门禁与影响分析

按顺序核对；任一阻断项存在即不实现：

1. **基线与前置**：最新 main、前置增量/阶段的真实验收 SHA，当前源码与证据一致。
2. **详细规格**：批准的 increment/stage spec 给出行为契约、单次范围、非目标和场景；目标架构或 Epic 不是详细规格。
3. **技术决策**：需要的新 ADR 已 Accepted。未授权的 Provider、MCP、Store、接口或协议选型保持未决，不得先建空包冻结。
4. **独立授权**：实现授权明确到 Issue/确认记录；研究、实现、课件、发布、标签和自动化权限互不推导。
5. **可写路径**：列出授权路径和本次实际路径，实际路径必须位于授权路径内。个人工作区与两个历史归档始终禁止写入。

影响分析必须覆盖直接调用者、公共测试缝、现有断言、消息/状态所有权、外部效果和回滚边界。R1+ 仍复用 canonical Runtime；不得从归档恢复代码，不得新增第二套每日 module 或执行 loop。

## 3. 适用不变量

增量规格把下列跨阶段约束转成可观察断言，只要求当前阶段真实具备的能力，不拿未来接口阻断最小实现：

| 不变量 | 最低证据 |
| --- | --- |
| 唯一 Driver、唯一主模型 `Generate` 路径 | 架构回归；新 Host/Scheduler/Recovery 仍从同一入口观察 |
| 单一权威事实与数据所有权 | Driver/当前阶段 State 唯一写入；输入输出无可变别名污染 |
| 完整消息组 | 只有完整、有序的 assistant proposal → tool result 组进入后续模型输入 |
| 权限先于效果 | 可见性、授权、审批、执行分离；非法/拒绝批在任何新增 I/O 前 default deny |
| I/O 与事实接纳分离 | 已发起效果与已接纳历史分别记录；停止不等于撤销 |
| 未知保守停止 | 丢失/未知结果不伪造成功、失败或未执行；无证据不盲重试或重发 |
| 最小阶段能力 | 不提前引入 RunState、ledger、Memory、Scheduler 等未来阶段抽象 |

## 4. 研究 → 设计 → 实现 → 验证

1. 用来源和当前源码确认问题，不从目标图或旧课件反推实现。
2. 在 spec/ADR 中冻结本增量的行为、非目标和测试场景；新技术决策未确认则停在设计。
3. 在预先确认的公共缝做垂直 TDD：一个失败场景 → 最小实现 → 下一场景。Runtime 行为优先从 `Driver.Run` 或真实 CLI 观察，架构约束使用 `integration` 的 AST/import 缝；不用私有状态或假接口冒充主链路。
4. 每次改动同时迁移受影响调用者、测试和 fixtures。失败即停止，不删除边界断言、不绕过错误、不扩大范围。
5. 审查实际 diff 与授权路径，记录 Gap、未验证项和后续依赖。通过日增量不等于通过阶段 Gate A/B。

## 5. 测试矩阵与真实证据

`implementation` 至少覆盖下表六类。命令可按 spec 精确到测试文件，但必须记录实际命令、环境、退出码、完整结果 SHA 和场景证据；`go test ./...` 全绿不能替代缺失的故障场景。

| 类别 | 最低要求 |
| --- | --- |
| `regular` | `go test -count=1 ./...` 或覆盖全部受影响公共行为的等价完整普通套件 |
| `race` | `CGO_ENABLED=1 go test -race -count=1 ./...`，记录平台与 C 工具链 |
| `vet` | `go vet ./...` 无诊断 |
| `build` | 构建真实 `./cmd/runtime` 或 spec 指定的真实产物 |
| `architecture` | 唯一 Generate/Driver、依赖方向、无第二 Runtime 等适用回归 |
| `scenario` | 正常、错误、预算/取消和本增量场景的调用次数、消息组、退出码及副作用证据 |

按变更追加确定性故障验证，例如整批非法/拒绝零 I/O、协议损坏、迟到/部分结果、撤权零写、真重启/ACK/crash window、stale owner、跨租户、背压。不能用单进程模拟冒充真重启，不能把远端 CI 未运行写成本地已通过。

`design`/`theory` 不伪造 Go 检查；它们提供文档检查、固定来源和相应设计/理解证据。现有 [R0 CI](../../../.github/workflows/r0.yml) 是工程回归入口，本工作流不新增并行 CI 或调度。

失败停止规则：任一授权、路径、测试或证据检查失败，不提升 STATUS、不交接为已验收实现；保留已发生效果与日志，修复后在新结果 SHA 重新验证。业务 Unknown 不能用 `git revert` 冒充回滚。

## 6. 机器可检查交接

从 [handoff-template.json](handoff-template.json) 创建一份 JSON。模板字段对应：选题、前置、spec/ADR、授权与实际路径、非目标、不变量、测试矩阵、真实结果、未验证项和交接产物。`results` 只记录已执行项；候选矩阵没有结果时应保持阻断。

零写入的 `theory` 可将 `scope.paths` 和 `authorization.writePaths` 都设为 `[]`，无需实现授权。`authorization.issue` 仍需填写，可引用获批设计或固定历史证据。规格审批、证据结果、固定 SHA 和交接产物仍需核对。实际写入路径仍须获授权；仓库根目录（例如 `.` 或 `./`）不能用作授权路径。

```sh
python3 docs/architecture/engineering/check_handoff.py check <handoff.json>
```

- 退出 `0`：结构完整且计算结果为 `ready`。
- 退出 `1`：记录有效但为 `blocked`，stdout 列出授权、路径、结果或 SHA 阻断项。
- 退出 `2`：JSON/结构/路径格式错误；修正记录后重查。

检查器是只读门禁，不执行矩阵命令、不查询 Issue、不修改 STATUS。它不能证明授权文本真实、命令输出未伪造或范围语义上足够小；人工审查必须回读原始授权、日志和固定 SHA。结果提交先于包含其 SHA 的交接记录，后续审查修正提交可固定前一结果 SHA，不能伪造自引用 SHA。

真实示例：

```sh
python3 docs/architecture/engineering/check_handoff.py check \
  docs/architecture/engineering/examples/r0-accepted.json
# ready，退出 0；历史 R0 Gate A 的正常交接

python3 docs/architecture/engineering/check_handoff.py check \
  docs/architecture/engineering/examples/r1-unapproved.json
# blocked，退出 1；未批准 R1a 不得实现
```

R0 示例只列 [R0-T0](../stages/R0-T0.md) 授权且实际改动的工程路径。门禁矩阵引用固定 Gate A SHA `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的 CI；[Gate A 记录](../stages/R0-Acceptance.md) 中另有本地源码提交 `c2eb890e549a39911880942c13b2cfb328b670f2` 的实测，不与固定 SHA 混用。

初版验证见 [Issue #29 历史记录](../reviews/2026-12-07-issue-29-engineering-pipeline.md)，边界复验见 [Issue #29](https://github.com/linko-zhao/mini-agent-runtime/issues/29)。
