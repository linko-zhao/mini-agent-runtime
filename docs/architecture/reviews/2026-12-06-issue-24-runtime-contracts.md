# Issue #24 · Runtime 核心契约蓝图设计审查记录

日期：2026-12-06｜类型：设计审查，不是阶段 Gate A/B｜Issue：[#24](https://github.com/linko-zhao/mini-agent-runtime/issues/24)

## 审查基线与范围

| 项目 | 事实 |
| --- | --- |
| 开工 main | `827bcf263a7dd33a4b236263eecf982d3054a08f`，包含 Issue #21 的目标架构与审查修正 |
| R0 Gate A 基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| R0 源码一致性 | 开工时 `go.mod`、`cmd`、`internal`、`integration` 相对 R0 Gate A 基线无差异 |
| 设计文件 | [Runtime Architecture V2 Plan](../../refactoring/02-Runtime-Architecture-V2-Plan.md) §4–7，阶段决策点见 §8.2 |
| 本次范围 | 核心类型关系、模块输入/输出、错误/Unknown、控制权、依赖注入、预算、并发与事实所有权 |
| 非范围 | Go 源码、R1–R7 实现、完整结构体/占位接口、Provider/MCP/Store 选型、课件、标签、发布和调度 |

## 验收覆盖矩阵

| Issue #24 验收项 | 设计位置 | 审查结论 |
| --- | --- | --- |
| 类型关系图覆盖指定模块，区分实现与候选 | Plan §4.1–4.2 | R0 图链接实际 Message/Call/Model/Driver/Result/document.Read；目标图覆盖 Tool、RunState、Lifecycle、Context/Memory、Scheduler，并明确候选状态 |
| 正常、失败、取消、暂停/恢复的控制权；建议、I/O、接纳、外部事实分离 | Plan §5.1–6.2 | 控制权矩阵逐场景列出转移、I/O、接纳和禁止行为；只有 Driver 接纳控制事实，Unknown 不伪造外部结果 |
| 模块 I/O、错误/Unknown、扩展 Seam、DI、预算、并发所有权；未决决策点 | Plan §4.3–4.4、§5.3–7、§8.2 | 八类模块有输入/输出/错误/所有权/扩展约束；DI、预算、并发独立列出；接口和选型按 R1a–R7 决策 |
| ADR-001–004、R0 实际代码、目标设计与 Gap | Plan §3.4、§4.1、§9；本文对照 | R0 固定基线不变；候选能力均标阶段，不冒充已有 API；未出现需要新 ADR 的决策冲突 |

## ADR 与 R0 实际契约对照

| 项目 | R0 实际事实 | 目标蓝图及 Gap | 结论 |
| --- | --- | --- | --- |
| ADR-001 / Driver | [`Driver.Run`](../../../internal/runtime/driver.go) 是唯一 loop 和主 Generate 调用点，私有 history/计数为局部事实 | R2 才物化 RunState；Resume/Scheduler/Recovery 复用同一 Driver；当前没有显式 State/Store | 一致，无第二执行核心或在线事实源 |
| ADR-002 / Model、Message、Call | [`model.go`](../../../internal/model/model.go) 已定义中立 Request/Response/Message/Call；[`Scripted`](../../../internal/model/scripted.go) 不访问 Tool | R1b Provider Adapter 翻译 wire，不渗透历史；候选 Usage/批调用等字段尚未冻结 | 一致，无厂商 DTO 或第二消息协议 |
| ADR-003 / 依赖与类型粒度 | 根 module、stdlib-only；只有具体 document.Read，没有通用 Tool Interface | R1a/R1b/R4 等按真实调用者引入 Registry、MCP、Store 和依赖；本章不创建占位接口 | 一致，未新增 Go 依赖或选型 |
| ADR-004 / canonical 基线 | R0 Gate A SHA 和现有源码保持不动；L01 使用固定 R0 SHA | 后续从已验收 main 增量演进，个人实践与归档隔离；候选图不是新分支实现 | 一致，无平行 Runtime 或基线移动 |
| Tool / 外部事实 | 固定进程内只读读取；错误即 terminal，无写效果 | R1a 引入 PreparedBatch/Outcome；R1b 区分 MCP 结果；R4b 才处理持久 intent/receipt/Unknown 恢复 | Gap 已标阶段，不把 R0 只读语义外推为写恢复能力 |
| Lifecycle / Context / Memory / Scheduler | 均不存在；R0 只有同步 Run、完整 history、字节/次数/时间预算和 context 取消 | R3/R4、R5a/R5b、R6 分别引入；等待、恢复、摘要、长期数据和排队均非当前 API | Gap 明确，未虚构现有类型 |
| 错误与并发 | typed terminal error 保留原因和实际 attempts；独立并发 Run 已有 race 证据 | R1+ 增加 Outcome/Unknown；R4c stale owner；R6 bounded workers/稳定归并 | 当前事实与候选约束分离 |

本设计没有改变 Accepted 决策，不新增 ADR。具体接口字段、State/Event schema、Store、Provider、MCP transport/SDK、预算单位和 Scheduler 资源参数仍按 [Plan §8.2](../../refactoring/02-Runtime-Architecture-V2-Plan.md) 在对应阶段决策。

## 后续依赖

1. [Issue #25](https://github.com/linko-zhao/mini-agent-runtime/issues/25)：统一工程状态与每日增量治理；本蓝图不替代其授权规则。
2. [Issue #26](https://github.com/linko-zhao/mini-agent-runtime/issues/26)：在 #21/#24/#25 后审查现有 Go 骨架；没有真实需求不得创建本蓝图中的候选包。
3. [Issue #23](https://github.com/linko-zhao/mini-agent-runtime/issues/23)：R1–R7 长期增量跟踪；每个实现增量仍需独立 stage spec、ADR、授权和真实 Gate A 证据。
4. 最近的工程前置为 R1a：多 Tool/Call 形态、Registry/Executor、整批预检、Outcome/Unknown 与预算契约必须先细化，不能在 R0 直接落地成熟 RunState/Store。

## 改动文件

- `docs/refactoring/02-Runtime-Architecture-V2-Plan.md`
- `docs/architecture/reviews/2026-12-06-issue-24-runtime-contracts.md`

## 验证与未验证项

| 检查 | 真实结果 |
| --- | --- |
| R0 源码基线比较 | `git diff --exit-code 78be98ad43752c007767bf1e66d4d8bd3e09ab59 HEAD -- go.mod cmd internal integration` 退出 0，开工时实现路径与验收基线一致 |
| Whitespace | `git diff --check` 退出 0 |
| 文档静态检查 | 对两份改动文件执行本地链接存在性、Mermaid 状态/fence、Markdown 表格列数、指定类型/生命周期/所有权覆盖及阶段语义断言；初次检出本记录 3 个源码相对链接错误，修正后重跑退出 0 |
| Go 全量测试 | 本 Issue 无 Go 改动，未重复启动；同一工作区在 Issue #24 开工前已实测 `GOTOOLCHAIN=local go test -count=1 ./...` 因本机 Go 1.25.14 低于 `go.mod` 的 ≥1.27.0 而在编译前退出 1。本次不宣称新的回归证据 |

Mermaid 仅检查状态标注与 fence，未用特定渲染器渲染。R1–R7 类型均为候选设计，未编译、未运行；真实 Provider/MCP/Store、持久恢复和多 worker 并发没有实现证据。本次只有文档变化，既有 R0 Gate A 证据保持原样。

最终提交完整 SHA 在 Issue #24 完成回复中记录。
