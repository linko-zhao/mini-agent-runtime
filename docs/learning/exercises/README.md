# Day 01–15：图解与 TDD 学习材料

V1 历史页面按“具体问题 → 概念 → 两张图 → 设计理由 → 行为契约 → 完整骨架 → 完整测试 → 分步实现 → 复盘 → 折叠答案”组织。正文、图示、代码和测试可离线阅读；官方源码链接需要联网。

| 日期 | 练习模块 | 练习目标 |
| --- | --- | --- |
| [Day 01](../agent-runtime-day-01.html) | 最小 Loop 与脚本模型 | 模型/工具职责、消息往返、步数及基础错误 |
| [Day 02](../agent-runtime-day-02.html) | HTTP 模型适配 | 请求/历史编码、响应规范化、错误分类与注入传输 |
| [Day 03](../agent-runtime-day-03.html) | 工具说明绑定 | 不可变绑定、schema、一次装配与稳定排序 |
| [Day 04](../agent-runtime-day-04.html) | 生命周期 | 取消前后边界、单工具超时与不回滚副作用 |
| [Day 05](../agent-runtime-day-05.html) | 同步事件 | 正常顺序、错误/取消/预算的唯一终态 |
| [Day 06](../agent-runtime-day-06.html) | 共享 Sink | 唯一包装器互斥、原样转发与取消后观察 |
| [Day 07](../agent-runtime-day-07.html) | 第一周装配 | BuildWeek01 与七场景集成矩阵 |
| [Day 08](../agent-runtime-day-08.html) | 工具契约与注册表 | Meta/Invoke、快照、可见集合与旧接口桥接 |
| [Day 09](../agent-runtime-day-09.html) | 批次执行 | 整批预检查、顺序调用、原 ID 回填与取消 |
| [Day 10](../agent-runtime-day-10.html) | 执行策略包装 | 总超时、显式只读重试、参数副本和结果预算 |
| [Day 11](../agent-runtime-day-11.html) | 工具级授权 | 可信主体、不可变能力快照、整批授权与审计 |
| [Day 12](../agent-runtime-day-12.html) | MCP Client | 握手、能力门禁、JSON-RPC、发现/调用与失败会话 |
| [Day 13](../agent-runtime-day-13.html) | MCP Tool 适配 | 别名、完整目录发现、结果投影与安全错误 |
| [Day 14](../agent-runtime-day-14.html) | 宿主 Build 装配 | 复盘各层职责，用七场景矩阵检查真正接通 |
| [Day 15](../agent-runtime-day-15.html) | 纯内存状态机 | 明确阶段、合法事件、消息快照与终态 |

## 怎样开始

在原仓库根运行，例如：

```sh
python3 docs/learning/exercises/prepare.py 09
```

脚本会打印新练习副本的绝对路径。进入该目录后，使用页面给出的路径编辑、运行目标测试。要求 Python 3.9+、Go ≥ 1.22.2；不需要 API Key。

脚本不读学习者实现来判断进度，也不修改原仓库 internal/cmd。它在仓库外创建完整副本。Day01–07 按日序依次叠加前序 reference/support/tests，只准备已经介绍的 internal 依赖；Day09–15 继续用 baseline/ 中固定版本的同一累计模块提供前置依赖及配套命令入口，再把当天目标替换成 TODO 骨架；测试 import 指向副本 internal。仍使用原 go.mod，没有新的每日 Module。

可用 `--output /一个尚不存在的新目录` 指定副本位置。脚本拒绝原仓库、仓库内部、父目录和任何已存在目录，不自动清理或覆盖旧副本。

如果自己的累计实现已经兼容，可以只应用页面完整测试，保留已完成的方法；不必为了制造红灯挖空重做。手工保存时，按真实目标 `.go` 路径命名，不在同一包重复定义旧类型/方法。

附件采用 `.go.txt`，避免未实现骨架被仓库普通回归自动编译。HTML 内嵌内容与附件逐字一致，均可下载；参考答案默认折叠。V2 样板复用原样材料与 manifest，不调整测试语义；主阅读区仅展示核心代码，附件全文默认折叠。`manifest.json` 记录每一天的目标、依赖、测试和参考映射。

## 前后章节怎样组合

所有练习共享原 model.Message/ToolCall/Response、工具接口、Agent.New/Run。练习使用 internal，答案使用 examples/internal，不能跨两套 model 包混用类型。

Day 09 的执行器保留 authorizeBatch 插槽。Day 11 单独实现该私有方法及 access.go；它仍处于协议校验之后、Execute 之前。旧版本需要把授权循环移到插槽中，不能重复授权。其他公共接口没有破坏性迁移。

Day 14 的 Build 是宿主装配函数，不是新 Runtime 协议。Day 15 的 runstate 是纯状态转换，未接入旧 Agent.Run，也没有实现 Checkpoint 或自动恢复。每页都明确新增、修改和复用范围。

## Day01–07 发布验证与阶段衔接

日期：2026-11-10（Asia/Shanghai）。原样骨架、完整测试与兼容参考在仓库外隔离副本验证，使用官方 Go 1.22.2。结果见 [第一周红绿与累计验证](week01-verification.json)、[离线浏览器验证](week01-browser-verification.json)。每页的状态区区分材料验证与学习者实现状态。

```sh
python3 docs/learning/exercises/prepare.py 01
python3 docs/learning/exercises/verify.py --go /你的Go工具链/bin/go --days 1 2 3 4 5 6 7 --report /tmp/week01-verification.json
```

Day01 建立核心 Message/ToolCall/Model/Tool/New/Run；Day02 扩展 Response，预先提供后续绑定类型声明；Day03 才实现绑定；Day04 给 New 增加兼容的可变选项并将 Run 移到 run.go；Day05 加同步事件；Day06 只加共享 Sink 包装器；Day07 加宿主装配。每个本日测试文件自带独立命名的 fake/fixture，不依赖另一天的测试辅助函数。HTML 全文与附件逐字一致。

第一周的参考附件按当日范围裁剪，与最新 examples 的公开接口连续；不提前引入授权、状态快照等算法。Day01–08 工具错误暂时终止 Run，Day09 才在 executor 边界迁移为受控错误回填并加整批 ID 校验，后续依赖快照已包含该增量。Day08 的工具注册与旧接口桥接可直接使用 Day07 的 model/tool 类型；Day08 练习与验证入口继续沿用该页独立说明，不属于 prepare.py 的日期范围。

本批额外重跑 Day09–15 红绿验证，确认 prepare.py 扩展未破坏原流程；最新 examples 普通/race 累计回归也独立执行。真实模型、真实网络后端与学习者原实现未验证。Eino 阅读路径 components/model/interface.go、components/tool/interface.go、adk/runner.go、adk/interface.go、callbacks/interface.go 已通过 GitHub 读取确认符号；当前 BaseChatModel、Runner、AgentEvent 和 Handler 包含兼容别名，框架不是本课程运行依赖。

## Day09–15 历史发布验证与限制

日期：2026-11-09（Asia/Shanghai）。使用官方 Go 1.22.2 linux/amd64；验证在临时副本中进行，未修改学习者实现。

每一天都已验证：

1. 原样骨架与完整测试可编译。
2. 目标测试确实执行，在当天 TODO 方法处按预期失败。
3. 同一套测试不改断言、不绕到 examples，换入兼容参考实现后通过，包括 race。
4. Chromium 断网模式下注入本地 HTML，1280px 与 390px 无正文横向溢出；全部代码块与附件逐字一致。
5. 一键复制、键盘展开/收起、清单刷新后保存正常，无脚本错误或外部资源请求。

原始输出见 [红绿测试记录](verification.json) 与 [浏览器记录](browser-verification.json)。当前参考示例的普通/race 累计回归也通过；兼容参考副本的累计回归记录在 verification.json 的 cumulative 字段。

重跑代码交付验证：

```sh
python3 docs/learning/exercises/verify.py --go /你的Go工具链/bin/go --report /tmp/learning-verification.json
```

`--go` 可省略，默认使用 PATH 中的 `go`。脚本只在临时副本编译测试；`--report` 写入指定报告，不写入原实现。报告原样保留每次编译、红灯和绿灯输出。

这些证据说明材料相互兼容，不证明学习者已完成练习、真实模型会选对工具、生产网络协议/认证已验证或跨进程恢复可靠。清单只保存自评进度，不能替代设计讲解与实际测试结果。

## 与最新 main 的衔接

main 在本批讲义准备期间新增了 agent.RunWithState、RunSnapshot 与调用状态记录，相关实现及测试全部保留。旧版 Day 15 的运行快照说明另存为 [观测快照参考](../agent-runtime-day-15-snapshot-reference.html)。新版 Day 15 先练习纯转换；该转换模型与实际运行观测属于不同层次，不互相替换，也不代表恢复协议。

`baseline/` 是全课程共用的教学依赖快照，基于 01c9ca6 及本批授权插槽、装配与纯状态模块增量；包路径均已映射为 internal。它固定早期练习的 New/Run/executeBatch 契约，防止后续 main 的可选观测接口让旧骨架无法编译。Day09–15 复用这份基线；Day01–07 使用同一模块按阶段裁剪的前序依赖，所有日期共享原 go.mod，没有每日独立 Module。升级教学基线时必须同时迁移骨架、调用点与完整测试，再重新执行红绿验证；不得用它覆盖真实项目。

## Day16：运行上下文与状态更新

[Day16 页面](../agent-runtime-day-16.html) 与 day16/ 中的完整骨架/测试/支持/参考逐字一致。继续复用 Day15 State/Event/New/Advance；新增 internal/runstate/run.go，未接入旧 Agent.RunWithState。共享原 go.mod，固定 baseline 不变，Day15 state.go 作为显式 support 提供。

在原仓库根运行 `python3 docs/learning/exercises/prepare.py 16`，进入打印的仓库外副本。编译 `go test ./internal/runstate -run '^$'`；目标 `go test ./internal/runstate -run '^TestDay16' -count=1 -v`。骨架预期在 TODO 处失败，参考通过含 race；不触碰原 internal/cmd。

重跑材料验证：`python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 16 --report /tmp/day16-verification.json`。本日原始报告见 [day16/verification.json](day16/verification.json)。当前累计 examples 普通/race 也实际通过；不据此判断学习者已完成或跨进程恢复可靠。

## Day17：Checkpoint边界与快照

[Day17页面](../agent-runtime-day-17.html) 与day17/的完整骨架、测试、支持和参考保持逐字一致。新增练习internal/runstate/checkpoint.go；支持文件复用Day15 state.go及Day16 run.go，共享固定baseline和根go.mod，没有每日独立module。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 17`，进入打印的仓库外副本。先编译 `go test ./internal/runstate -run '^$'`，再执行 `go test ./internal/runstate -run '^TestDay17' -count=1 -v`；目标应在TODO处失败。兼容参考使用同一测试和internal路径通过含race，不绕到examples。

重跑：`python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 17 --report /tmp/day17-verification.json`。本日 [红绿/累计记录](day17/verification.json)、[离线浏览器记录](day17/browser-verification.json)。当前examples普通/race也实际通过；原学习者实现未读取或覆盖，真实网络与持久恢复未验证。

## Day18：Checkpoint存储与版本控制

[Day18页面](../agent-runtime-day-18.html) 与day18/完整骨架、测试、支持和参考逐字一致。新增练习internal/runstate/store.go，复用Day15–17三个支持文件；参考位于examples/internal/runstate，全部共用根go.mod。

原仓库根执行 `python3 docs/learning/exercises/prepare.py 18`，进入打印的仓库外副本。编译 `go test ./internal/runstate -run '^$'`；红灯目标 `go test ./internal/runstate -run '^TestDay18' -count=1 -v`。原样骨架因TODO失败，相同测试在internal兼容参考通过含race，不绕到examples。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 18 --report /tmp/day18-verification.json`。本日[原始测试记录](day18/verification.json)、[离线浏览器记录](day18/browser-verification.json)。内存Store只验证CAS与副本语义，不代表持久恢复；学习者原实现不读取、不覆盖。

## Day19：恢复位置与待确认调用

[Day19页面](../agent-runtime-day-19.html) 内嵌原样骨架、完整测试与Day15–18四个支持文件；参考位于examples/internal。共享根go.mod，不建立每日module或覆盖学习者实现。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 19`，进入打印的仓库外副本。先编译 `go test ./internal/runstate -run '^$'`，红灯目标 `go test ./internal/runstate -run '^TestDay19' -count=1 -v`；骨架应因TODO失败，兼容参考同一测试含race通过。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 19 --report /tmp/day19-verification.json`。见[原始验证](day19/verification.json)与[离线页面记录](day19/browser-verification.json)。PlanRecovery只读一次并返回位置，不代表恢复执行、持久性或调用幂等确认已实现。

## Day20：重放与幂等边界

[Day20页面](../agent-runtime-day-20.html) 包含完整TODO、测试与Day15–19五个支持文件。PlanReplay仅生成整批决策，证据来源与后端幂等性不由本函数证明；没有工具执行或键传输适配。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 20`，进入打印的仓库外副本。编译 `go test ./internal/runstate -run '^$'`；红灯 `go test ./internal/runstate -run '^TestDay20' -count=1 -v`。参考仍位于examples/internal，骨架与附件测试使用根internal，不混用包类型，全部共享原go.mod。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 20 --report /tmp/day20-verification.json`。见[最终红绿/累计验证](day20/verification.json)和[离线页面检查](day20/browser-verification.json)。学习者原实现不读不改，真实后端去重与自动恢复未验证。

## Day21：第三周集成复盘

[Day21页面](../agent-runtime-day-21.html) 提供宿主ReviewWeek03完整骨架、8场景矩阵及依赖/取消/所有权测试，六个支持文件复用Day15–20。全部共享根go.mod；参考位于examples/internal，练习测试指向根internal。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 21`，进入打印的仓库外副本。编译 `go test ./internal/assembly -run '^$'`；目标红灯 `go test ./internal/assembly -run '^TestDay21' -count=1 -v`。不覆盖学习者原internal/cmd。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 21 --report /tmp/day21-verification.json`。见[原始红绿/累计记录](day21/verification.json)和[离线浏览器记录](day21/browser-verification.json)。这是状态审查装配，不代表持久恢复、真实证据服务或工具执行已经实现。

## Day22：工具开始前的暂停门禁

[Day22页面](../agent-runtime-day-22.html) 内嵌完整TODO、公开行为测试、四个复用支持文件与末尾折叠答案。新增 internal/runstate/pause.go；共享原 go.mod 与既有类型，参考位于 examples/internal。

原仓库根执行 `python3 docs/learning/exercises/prepare.py 22`，进入打印的仓库外副本，再运行 `go test ./internal/runstate -run '^$'` 和 `go test ./internal/runstate -run '^TestDay22' -count=1 -v`。原样骨架应在TODO失败；同一测试在兼容参考含race通过。不会覆盖原 internal/cmd。

重跑：`python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 22 --report /tmp/day22-verification.json`。原始[红绿/累计记录](day22/verification.json)、[离线浏览器记录](day22/browser-verification.json)。门禁以宿主独占写入为前提，没有暂停持久化、批准、恢复或真实工具执行证明。

## Day23：审批决定与请求关联

[Day23页面](../agent-runtime-day-23.html)完整内嵌approval.go TODO、独立fixture测试、四个支持文件与末尾折叠答案。复用同一个根go.mod；参考位于examples/internal，练习副本位于internal。pause.go仅增加决定字段与终态清理，页面给出精确迁移步骤。

在原仓库根执行 `python3 docs/learning/exercises/prepare.py 23`，进入打印的仓库外副本；先 `go test ./internal/runstate -run '^$'`，再 `go test ./internal/runstate -run '^TestDay23' -count=1 -v`。材料不覆盖原internal/cmd。

重跑：`python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 23 --report /tmp/day23-verification.json`。原始[红绿/累计记录](day23/verification.json)、[离线页面记录](day23/browser-verification.json)。决定只有内存记录语义，不自动恢复/执行，不验证身份权限。

## Day24：人工决定与继续路径

[Day24页面](../agent-runtime-day-24.html)提供resolve.go完整TODO、七组公开行为测试、五个原样支持文件及末尾折叠参考。只新增一个消费方法与错误，所有文件共享根go.mod，reference import映射examples/internal→internal。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 24`，进入打印的仓库外副本；先 `go test ./internal/runstate -run '^$'`，再 `go test ./internal/runstate -run '^TestDay24' -count=1 -v`。骨架应在TODO红灯，学习者完成后再跑目标/race和累计回归，不覆盖原internal/cmd。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 24 --report /tmp/day24-verification.json`。见[原始红绿/累计记录](day24/verification.json)、[离线浏览器记录](day24/browser-verification.json)。只有本次成功且ToolsRunning才允许宿主工具调用；材料未验证真实身份权限、工具后端、持久恢复或学习者实现。

## Day25：中断状态与保存边界

[Day25页面](../agent-runtime-day-25.html)包含pause_snapshot.go完整TODO、八组公开行为测试、七份前序支持文件及末尾折叠参考。共享根go.mod；只新增候选/捕获/编解码，不改旧公开接口。练习import映射examples/internal→internal且不改行为断言。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 25`，进入打印的仓库外副本，再运行 `go test ./internal/runstate -run '^$'` 和 `go test ./internal/runstate -run '^TestDay25' -count=1 -v`。材料不覆盖或验证学习者原internal/cmd。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 25 --report /tmp/day25-verification.json`。见[原始红绿/累计记录](day25/verification.json)、[离线浏览器记录](day25/browser-verification.json)。编码成功不是存储确认，解码不重建Run或允许工具执行。

## Day26：故障与外部执行确认

[Day26页面](../agent-runtime-day-26.html)内嵌outcome.go完整TODO、七组公开行为测试和九份前序支持文件。新增只读ToolOutcomeSource与InspectToolOutcomes，复用ReplayEvidence；共享根go.mod，不改旧接口，参考在examples/internal，练习在internal。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 26`，进入打印的仓库外副本，再执行 `go test ./internal/runstate -run '^$'` 和 `go test ./internal/runstate -run '^TestDay26' -count=1 -v`。材料不覆盖或验证原internal/cmd。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 26 --report /tmp/day26-verification.json`。见[原始红绿/累计记录](day26/verification.json)、[离线浏览器记录](day26/browser-verification.json)。报告不代表可自动重试、当前运行可推进或外部来源已验证。

## Day27：恢复编排与竞争边界

[Day27页面](../agent-runtime-day-27.html)内嵌reconcile.go完整TODO、八组公开行为测试、十份原样支持文件与末尾折叠参考。新入口只编排同一Run的核验与条件提交，旧接口保持；全部共享根go.mod。

原仓库根执行 `python3 docs/learning/exercises/prepare.py 27`，进入打印的仓库外副本，再运行 `go test ./internal/runstate -run '^$'` 与 `go test ./internal/runstate -run '^TestDay27' -count=1 -v`。材料不覆盖或验证原internal/cmd，测试import只映射examples/internal→internal。

重跑 `python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 27 --report /tmp/day27-verification.json`。见[原始红绿/累计记录](day27/verification.json)、[离线浏览器记录](day27/browser-verification.json)。channel确定竞争顺序，3秒timer只作死锁防护；本地一次提交不代表跨进程恢复或外部副作用exactly-once。

## Day28：第四周集成复盘

[Day28页面](../agent-runtime-day-28.html)内嵌week04.go完整装配TODO、九场景矩阵及额外边界测试、十二份runstate支持文件和末尾参考。共享根go.mod，练习internal/assembly、参考examples/internal/assembly，不修改旧接口或学习者代码。

原仓库根运行 `python3 docs/learning/exercises/prepare.py 28`，进入打印的仓库外副本，再执行 `go test ./internal/assembly -run '^$'`、`go test ./internal/assembly -run '^TestDay28' -count=1 -v`。重跑材料验证：`python3 docs/learning/exercises/verify.py --go /你的Go/bin/go --days 28 --report /tmp/day28-verification.json`。见[原始红绿/累计记录](day28/verification.json)、[离线浏览器记录](day28/browser-verification.json)。

## Day29：模型输入视图

目标 internal/contextview/builder.go，参考 examples/internal/contextview/builder.go。新增本包，不覆盖既有学习者文件；support只复用原model/model.go，无每日新module。隔离副本使用固定baseline，模型类型仅映射examples/internal→internal。

运行 python3 docs/learning/exercises/prepare.py 29，进入输出目录后先 go test ./internal/contextview -run '^$'，再 go test ./internal/contextview -run '^TestDay29' -count=1 -v。完整测试验证角色/顺序/关联、深拷贝、非法历史零调用、下游错误/空响应、取消优先与16路独立输出。参考验证：python3 docs/learning/exercises/verify.py --days 29 --report /tmp/day29-verification.json。

发布材料的真实结果见 [Day29验证](day29/verification.json)；原学习者实现未验证。Build不改写历史，Generate不实现Model/ToolBinder，工具绑定仍由宿主先完成。

## Day30：完整用户轮次窗口

目标internal/contextview/window.go，参考examples/internal/contextview/window.go；新增文件，不覆盖前序Builder。support为Day29 builder.go及原model/model.go，沿用根go.mod和固定baseline，无每日独立module。

从仓库根执行 python3 docs/learning/exercises/prepare.py 30，进入输出的隔离副本后依次运行 go test ./internal/contextview -run '^$'、go test ./internal/contextview -run '^TestDay30' -count=1 -v、go test -race ./internal/contextview -run '^TestDay30' -count=1 -v。完整测试覆盖构造、连续后缀、system计数、最新轮次超预算、旧前缀非法、所有权、模型错误/取消和16路共享读取。

发布验证由 python3 docs/learning/exercises/verify.py --days 30 --report /tmp/day30-verification.json 生成；[原始记录](day30/verification.json)。学习者原实现、真实模型/Tokenizer与长期Memory未验证。

## Day31：旧前缀摘要压缩

目标internal/contextview/compressor.go，参考examples/internal/contextview/compressor.go。support只复用builder.go、window.go及model.go，共享根go.mod；不覆盖学习者已有文件。

从仓库根运行python3 docs/learning/exercises/prepare.py 31，进入输出的隔离副本，运行go test ./internal/contextview -run '^$'、go test ./internal/contextview -run '^TestDay31' -count=1 -v、go test -race ./internal/contextview -run '^TestDay31' -count=1 -v。骨架应编译且行为在TODO处失败，原样测试对兼容参考变绿。

测试覆盖不压缩快路径、预留摘要槽、完整前缀/尾部与所有权、非法/预算/摘要依赖失败、原ctx、摘要和主模型两个取消边界、无缓存与16路共享读取。[真实材料记录](day31/verification.json)；学习者原实现、真实摘要质量/Provider、Tokenizer与Memory未验证。

## Day32：Memory来源与存取

新增目标internal/memory/store.go，参考examples/internal/memory/store.go。support复用Day29–31 contextview与原model；沿用根go.mod，不覆盖学习者已有实现。

从仓库根运行python3 docs/learning/exercises/prepare.py 32，进入输出的隔离副本后运行go test ./internal/memory -run '^$'、go test ./internal/memory -run '^TestDay32' -count=1 -v、go test -race ./internal/memory -run '^TestDay32' -count=1 -v。骨架编译、目标TODO红灯和原样测试对参考绿灯分别验证。

测试覆盖来源范围、计数、精确作用域键、替换/未命中、值副本、SaveSummary端口错误与调用次数、真实Compressor衔接、写后取消仍可读回、16路同键/异键并发。[真实记录](day32/verification.json)；学习者实现、真实后端持久性、摘要事实和权限未验证。

## Day33
Memory读取选择与模型输入：`python3 docs/learning/exercises/prepare.py 33`。目标为 internal/memory/recall.go；复用5份support及原模块，完整附件/测试在 day33/，参考实现仍在 examples/internal/memory。

## Day34 · Memory 条件更新与失效

运行 `python3 docs/learning/exercises/prepare.py 34`，进入打印的隔离副本；新增目标 `internal/memory/update.go`，支持 Day29–33 六份参考文件，沿用 module。先运行 `go test ./internal/memory -run '^$'`，再运行 `go test ./internal/memory -run '^TestDay34' -count=1 -v`，实现后运行 `go test -race ./internal/memory -run '^TestDay34' -count=1 -v`。生成者使用 `python3 docs/learning/exercises/verify.py --days 34`；[实际记录](day34/verification.json)。学习者原实现不变。
