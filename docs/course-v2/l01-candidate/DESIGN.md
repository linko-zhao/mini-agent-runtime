# L01 教学设计｜模型如何通过工具回答文档问题

[#38](https://github.com/linko-zhao/mini-agent-runtime/issues/38) 的作者用设计稿，不是讲义、独立复核记录或发布条目。运行机制型，R0，K0 → K1 → K3 入门。无前置单元；读者能读 Go 接口调用和 JSON 即可。

## 证据核对与范围

- `baseSha`：`49936e21c767e1a827abc4500a914b7e37751a7a`（开工远端 main）。与本地 `a7184188e641c682aa01e95b50c8560b93e15be3` 仅差一份 Markdown 兼容性审查记录。按最新提交隔离运行 `course_map.py check`、`next` 和 `check_handoff.py check docs/architecture/engineering/examples/r0-accepted.json`，分别为 `ok`、`ready / L01`、`ready`。选题依据：[STATUS](../../../STATUS.md)、[现行清单](../manifest.json)、[Learning Plan §2、§4.1、§6–8](../../refactoring/03-Learning-System-V2-Plan.md)、[教学规范](../../../TEACHING-GUIDE.md)、[生产流程](../pipeline.md)。
- `sourceSha`：`78be98ad43752c007767bf1e66d4d8bd3e09ab59`。下文 E1–E8 逐项核对这个提交的实现与测试。[Gate A 环境、命令和行为表](https://github.com/linko-zhao/mini-agent-runtime/blob/49936e21c767e1a827abc4500a914b7e37751a7a/docs/architecture/stages/R0-Acceptance.md#L7-L54)记录固定提交在 Ubuntu 24.04 的 CI；本地 Linux amd64、Go 1.27.4 的 `go test -count=1 ./...`、race、vet、离线 CLI 来自仅差文档的 `c2eb890e549a39911880942c13b2cfb328b670f2`。不把两次验证写成同一次。
- `tested` 只指 Gate A 覆盖的行为。主实验用 R0-X01A/B、R0-X02、R0-X03；R0-X05 只作一次反证，R0-X07 只锚定宿主输出。图和中间快照是据代码推导的 `simulation`，不是日志、实测事件流或模型思维过程。方案比较与迁移题也属推演。

## 学习目标与止点

| 先解决的问题 | 合格的读者产出 | 本课停在哪里 |
| --- | --- | --- |
| K0：谁能让读取发生？ | 从空白画出四方，分别标出谁装配、谁建议、谁决定派发、谁返回文字；指出第一份包含文档正文的模型输入（E1–E4） | 本例的脚本没有读函数；不推论所有模型都不知道这份规范，不讲真实 Provider |
| K1：一个问题为什么能有两次模型调用？ | 写出两次请求与最终历史，解释 `c1` 出现两处的原因；对照直接回答，给出次数及终点（E2–E5） | 只解释这一个完整组；错配、半组和系统性协议检查留给后续，不展开唯一入口的架构证明 |
| K3 入门：给出工具名就能读取吗？ | 分别以工具名、剩余轮次和取消点解释为何没有新增读取或没有新增历史（E6–E8） | 只讲固定只读函数及派发条件；不展开字节矩阵、通用权限、注册表或恢复机制 |
| 综合：什么时候根本不需要循环？ | 同一问题下，按材料是否已给、读取是否必做选择方案，并指出放弃的保证（E1–E6，设计推演） | 不把要求人工审核的文档内容当成已实现的审批或发布能力 |

## 叙事：沿一句话追查来源

1. **先不展示实现。** 给出 `Agent 安全规范要求什么？`，告诉读者文档只在宿主进程内，模型拿到的工具说明只有用途和参数约束。让读者圈出「发布前必须由人工审核」可能从哪条返回路径进入答案，写下怎样排除硬编码。不要先列包名或公布调用次数。（E1、E2、E4）
2. **固定问题，只改变谁有材料、谁定步骤。** 若提问时已附可信原文，一次模型调用可以整理它；只有题目则不能证明查过当前版本。若每次必须查这份文档，宿主先读再交给模型，步骤可预测、也不能省掉读取。若允许直接答或建议读取，才引出 Runtime：宿主限定能力，Driver 解释响应并控制循环，代价是维护历史和停止条件。三者都不因模型输出工具名就获得读取权限。前两种是假设方案；第三种能直接结束正是它**不能保证每次查证**的原因（E5）。
3. **在提案处停住。** 把工具说明、调用建议、工具返回分别写在三张纸上。问「哪张上有原文？此时能给用户哪张？」再揭示 Driver 检查和派发。把手指停在读取已返回、历史尚未更新的时刻，引出“发生过”和“被接纳”两种问题（E2–E4、E8）。
4. **让读者代替第二次调用。** 只给已接纳历史，请读者重建下一份请求，再核对脚本按消息位置和 ID 拼接文字的条件。换掉读取返回值，检查最终句哪部分跟着变。由此只能证明此脚本消费了结果，不能证明语义理解、真实性或通用检索能力（E3、E4）。
5. **回到最初的查证要求。** 给出同一问题的另一种首轮响应，再给两份没有读取的失败记录。要求用不同的停止点解释它们，而不是背诵“两轮一次工具”。最后问：若产品要求每次都有查证依据，哪条合法路径使现方案不够用？（E5–E7）

## 主图设计：一次 Run 的调用与返回

画 R0-X01A `actual` 的生产调用方向；不是包依赖图。先遮住第一次返回以下的部分让读者续画，再按箭头揭示。实线为调用，虚线为返回；Driver 栏内自操作是局部检查或接纳。`M/T` 是累计模型／工具尝试，`H` 是已接纳历史。测试包装器不画成生产节点。

```mermaid
sequenceDiagram
    participant C as 宿主 CLI
    participant D as Driver.Run
    participant M as Scripted.Generate
    participant R as document.Read
    C->>D: 注入依赖后 Run(ctx, 问题)
    Note over D: H=[U]，M/T=0/0
    D->>M: 1/0，Messages=[U]，Tools=[定义]
    M-->>D: tool_call，P(c1)，尚无正文
    D->>D: 检查响应、ID、参数、预算和取消
    D->>R: 1/1，read(ctx, security-policy)
    R-->>D: 正文，H 仍为 [U]
    D->>D: 校验结果和下轮请求，接纳 [U,P,T]
    D->>M: 2/1，Messages=[U,P,T]，Tools=[定义]
    M-->>D: final，F
    D->>D: 校验并接纳 F，设置 Final
    D-->>C: Result，H=[U,P,T,F]，err=nil
```

- `U` 是 user 问题。`P` 是 assistant 的 `Call{ID:c1, Name:read_document, Arguments:{"document_id":"security-policy"}}`（字段示意）；`T` 是 Driver 用返回正文构造的 tool 消息，`ToolCallID=c1`。前者说明请求了什么，后者说明那次请求拿到什么。`F` 是 assistant 的答案消息，`Result.Final` 只取它的文本。`Tools` 不是第五条消息；`Finish` 属于响应，不进入历史（E2–E4）。
- 对照时只在图上指停止位置：第一次返回若为合法 final，直接走接纳 F；不合法或额度不足则在读取前离开；读取中取消则在回到 Driver 时离开。不要把替代响应画成脚本按问题内容自行选择的分支（E5–E8）。

## 源码讲解计划与结论索引

先用图回答问题，再让读者按下表查证。正文保留因果、字段意义和错误边界；以下链接是可选证据，不逐文件通读。所有测试简称均指 `integration/runtime_test.go`，另列的 CLI 和架构测试除外。

| 编号与查证问题 | 要让读者指出的工程事实 | 固定实现与断言 |
| --- | --- | --- |
| E1 谁持有可调用的函数？ | CLI `run` 把脚本、`document.Read` 和限制交给 `New`；Driver 持有依赖，每次 `Run` 新建局部 `Result` 和 `seen`。成功打印 Final，失败走错误分支。两轮复用同一个生产 `Generate` 调用点。 | [main.go:22–38](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/cmd/runtime/main.go#L22-L38)、[driver.go:22–62](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L22-L62)、[架构断言](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/architecture_test.go#L19-L64)、[R0-X07](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/cli_test.go#L16-L47) |
| E2 模型到底收到了什么？ | `Model.Generate` 同步收 `Request`，返回 `Response` 或错误。`newRequest` 附工具定义；Driver 发出前复制消息及参数字节，调用前计数。说明不是函数，模型返回的消息也不自动进入历史。 | [model.go:25–58](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/model/model.go#L25-L58)、[protocol.go:85–103](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L85-L103)、[driver.go:62–94](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L62-L94)、[X01A 请求断言](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L88-L96) |
| E3 谁把文字变成消息？ | `Read` 只接收上下文和固定 ID，返回内存文本或错误。Driver 在 `d.read` 前计数，返回后检查错误、大小、编码，暂组提案与结果；下轮请求大小和取消检查通过才更新 History、seen，再回循环。 | [document.go:9–24](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/document/document.go#L9-L24)、[driver.go:115–141](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L115-L141)、[X01A 历史断言](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L62-L90) |
| E4 答案的哪部分来自文档？ | `Scripted.Generate` 按消息数生成提案或检查角色及关联 ID，固定前缀加 `result.Content`。`changed` 在真实读取成功后由测试包装器替换内容，并未修改文档或提示词。 | [scripted.go:11–42](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/model/scripted.go#L11-L42)、[X01A 两个 fixture](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L52-L98) |
| E5 不读取能否成功？ | 合法 final 直接追加并返回。X01B 注入另一模型函数；不是换 CLI 问句触发，也不验证答案符合事实。 | [driver.go:91–102](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L91-L102)、[X01B](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L101-L118) |
| E6 哪一步能拒绝建议？ | `validateResponse` 检查角色、结束类型与工具名；Driver 另查重复 ID，`documentID` 只收唯一指定字段和值。工具名错误不进入读取；重复 ID 不抹掉上一组。 | [protocol.go:48–83](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L48-L83)、[documentID](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L14-L35)、[driver.go:104–114](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L104-L114)、[X02](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L120-L185) |
| E7 有工具额度为何还不够？ | 返回结果需要再问模型；派发前须同时有工具额度和剩余模型次数。这里检查的是次数，不保证下一轮一定成功。 | [driver.go:112–119](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L112-L119)、[X03](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L187-L218) |
| E8 历史能否代替尝试计数？ | 工具内取消时已进入读函数，返回后 Driver 优先检查上下文，未接纳工具组，返回错误而非继续或自动恢复。 | [driver.go:118–140](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L118-L140)、[X05](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L276-L329) |

## 预测实验设计

先发题面。所有组沿用[固定问题和断言口径](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L18-L50)，默认次数上限 4/2。每次从新 Run 开始，记录「当前组件 → 接收方、在途数据、已接纳 H、M/T、下一动作或停止原因、Final」。第一次按主图逐步填写，之后只标首个不同点并续推。回看只翻动纸面快照，不撤销调用；换输入时清空预测，重新作答。

### 读者题面顺序

1. R0-X01A：脚本和 `security-policy` 不变。第一次返回原文「发布前必须由人工审核；工具建议不是执行授权。」，第二次独立运行时读函数包装器改返回「仅允许从受控环境发布。」哪些请求字段会变？答案会怎样变？
2. R0-X01B：同一问题，首轮收到 assistant、`Finish=final`、内容 `direct answer`。接下来会发生什么？
3. R0-X02：保留 `c1` 和原参数，只将首轮工具名换为 `other`。再独立试一次：连续两次都提议合法的 `read_document`，ID 均为 `c1`。各在哪一步停？
4. R0-X03：模型每轮都建议读取，ID 为与消息数等长的一串 `x`。模型／工具上限分别给 `1/2` 和 `4/1`，逐轮预测。不要沿用脚本的第二轮响应。
5. R0-X05：提案 `c1`，进入读函数后取消上下文，读函数随即返回文本和错误。此时能从历史倒推出实际尝试吗？

### 作者对照表（讲义移至文末答案区）

| 组 | M/T；最终 H | 判定依据与偏差反馈 |
| --- | --- | --- |
| X01A 两次 | 各 2/1；U P T F | 首轮相同，第二轮仅 T 的正文变；F 和 Final 都是「安全规范要求：」接对应正文。若预测首轮改变，回看正文首次进入请求的位置（E2–E4）。 |
| X01B | 1/0；U F | 成功，Final 为 `direct answer`。若仍派发，检查是否把工具定义看成必做步骤（E5）。 |
| X02 两次 | 1/0；U。另一次 2/1；U P T | 均 `ErrProtocol`。第一次工具名不符；第二次已接纳 `c1` 再遇同 ID，零**新增**读取不是累计零次（E6）。 |
| X03 两次 | 1/0；U。另一次 2/1；U P T | 均 `ErrBudget`。前者首轮 `x` 后无法再问；后者 `x` 已执行，`xxx` 时工具额度用尽。若把第二个提案写进 H，回查接纳点（E3、E7）。 |
| X05 | 1/1；U | `ErrCancelled`，还可匹配 `context.Canceled`。若写成 1/0，混淆了已尝试和已接纳；若判工具错误，回看检查顺序（E8）。 |

失败组 `Final` 均为空。复现时在固定 `sourceSha` 的隔离副本根目录运行 `go test -count=1 -v ./integration -run '^TestR0(X01A_ReadDocument|X01B_DirectFinal|X02_InvalidProposal|X02_DuplicateID|X03_CallBudgets|X05_Cancellation)$'`。以子测试及断言对照，不声称 `-v` 会打印中间历史。若后续制作回放附件，先取得同输入 Go golden 记录再比对；现在只设计静态推演，不交付模拟器。

## 理解验收设计

合上源码，先答后查。讲义题目旁只链接文末唯一答案区；下列判据供作者编排，不在题面展示。

| 无代码任务 | 合格证据与误区定位 |
| --- | --- |
| 口述并画图：同事说“模型调用了文档库”。用 2 分钟解释这句话省略了什么。 | 四方职责、调用方向和正文来源正确；能指出宿主注入函数、Driver 持有运行历史。画出模型直连工具则回到 E1–E3。 |
| 给出读取刚返回的瞬间，写出此刻 H、下一轮请求和成功返回值的区别。 | 此刻 1/1、H 仍只有 U；检查通过才形成带同一 ID 的三条消息和独立工具定义；F 尚不属于第二轮输入。若提前写入 F，回到 E2–E4。 |
| 两次失败都只剩 U，能断言都未读吗？还需查看什么？ | 至少用 X02 与 X05 对举，给出尝试数和错误类别；能再以 X03 说明相同次数也未必同因（E6–E8）。 |
| 迁移：换成库存问答。已附可信库存快照、每次必须查实时库存、允许回答一般规则且按需查库存，各选什么方案？ | 分别说明单次整理的时效边界、固定必查的成本、可选循环的控制与终止代价。接受其他能保证约束的设计；必须用 X01B 反驳“只要提供工具就保证查过”。这是推演，不是 R0 库存功能（E1、E5、E7）。 |

按 Learning Plan §8：只认出术语为 1；能独立解释并重建主链为 2；还能定位失败、迁移并说明取舍才达到本单元目标 3。未达标就从首个错误箭头换输入重推。工程复现、读者掌握和正式发布分别记录；本设计不认定任何读者已通过。
