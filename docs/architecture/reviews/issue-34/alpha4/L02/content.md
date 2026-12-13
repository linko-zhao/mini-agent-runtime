# L02 消息角色、CallID 与完整工具组

<a id="question"></a>
## 问题：第二次模型调用凭什么相信结果？

L01 已区分模型建议与真实读取。现在假设用户问“Agent 安全规范要求什么？”：模型建议读取后，下一次看到的不只是文档文本，还必须知道文本回答了哪个建议。若把工具文本当作普通 assistant 回答，模型就失去来源和因果关系；若只保留建议而丢掉结果，又会留下无法解释的半组。本课只看 R0 的固定只读文档，不假定存在真实 Provider、多工具或持久化。

先不看后文，写下每种情形的模型调用数／工具尝试数，以及第二轮输入或停止时累计接纳的历史：

1. **X01A**：第一次提议 `c1`，读取成功且结果和下一请求均通过检查。第二次模型返回合法的最终回答。它收到哪些角色、ID？最终回答之后历史又多什么？
2. **X02 错结果 ID**：模型返回的 assistant 提议同时填了 `ToolCallID=wrong`。是否先读取再检查？如果填的恰好也是 `c1` 呢？
3. **X02 重复 ID**：第一组 `c1` 成功接纳，第二次模型又提议 `c1`。此前历史会回滚吗？

<a id="mechanism"></a>
## 角色是责任边界，ID 是关联而不是授权

[模型协议](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/model/model.go#L25-L57)中，`Request.Messages` 是输入，`Response` 是模型输出。user 表示请求；assistant 可以提出调用，也可以给最终回答；tool 表示 Runtime 产生的工具结果。assistant 的 `Call.ID` 是提议的标识；tool 的 `Message.ToolCallID` 是结果指向的标识。它们值相同才能关联，但不是同一个字段，也不是执行授权。R0 的模型响应中 assistant 的 `ToolCallID` 必须为空：即使填成 `c1` 也不合法。最终回答必须有内容且不能夹带调用；调用提议不能混入正文。见 [`validateResponse`](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L48-L92)。

Driver 在一次 `Run` 初始化 user 历史；每次 Generate 前复制消息及调用参数，模型收到的是视图，不是可直接修改的权威历史。合法提议还要通过 ID、参数及剩余额度等检查，才能开始固定读取。

工具尝试数和历史长度为什么会分开变化？假设用户在等待文档时取消请求。若 Driver 在读取前的检查中发现取消，工具尝试数不变。通过这道检查后，Driver 先把 `ToolAttempts` 加一，再调用读取函数。从发起读取到接纳本组之前，若读取失败、结果检查失败或 Driver 检测到取消，这次尝试仍计数，历史里却没有新增消息。

读取成功后，Driver 把 assistant 提议和带相同 ID 的 tool 结果放入一份候选历史。它先检查下一次请求的大小，再检查取消信号。两项都通过，才用候选历史更新 `History`，记下已用 ID，进入下一轮。此后检测到取消，也不会撤销这一组。源码见 [`Driver.Run`](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L60-L141)。

[阅读完整组示意图](trace.mmd)：箭头表示消息顺序及其提供给下一次 Generate 的关系，不表示网络传输。图中 `c1` 左侧是模型提出的调用 ID，右侧是 Runtime 绑定的结果 ID。**技术问题：**如果 tool 结果被删去，下一轮还知道提议是否真正完成吗？不能仅凭提议得出完成事实。

这份历史与已用 ID 集合属于单次 Run；新 Run 重新建立，返回的 History 是该次结果，不是跨重启的持久日志。完整组保证下一轮不会看到孤立的已接纳提议，却不证明外部世界没有发生过读取；计数与历史回答的是不同问题。

<a id="experiment"></a>
## 实验：对照三条固定测试路径

假设完整组在下一轮之前整体接纳，非法提议在读取前停止。实验入口是固定 R0 的[集成测试](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go)：[正常读取与替换文档](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L52-L99)、[错结果 ID 与重复 ID](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L120-L185)。参数为固定的 `security-policy` 和提议 `c1`。先记下三条预测，再对照实际结果核查请求、计数、历史和错误。

**复跑。** 在获准使用的隔离目录里，进入固定提交 `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的仓库根目录执行：

```sh
GOTOOLCHAIN=go1.27.4 GOPROXY=off GOSUMDB=sum.golang.org GOFLAGS=-buildvcs=false \
  go test -count=1 -v ./integration -run 'TestR0X(01A|02)'
```

**实测记录。** [本次试产的原始采集记录](r0-go-capture.txt)包含采集者、时间、固定 SHA、`sandbox-exec` 调用、Go 输出和退出码。操作者在 Darwin arm64、Go 1.27.4 的禁网进程中执行，三个顶层测试均通过。日志只列出测试结果。[共同断言 requireOutcome](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L40-L50)核对错误、两项计数和历史长度。X01A 还逐条比对请求与返回历史。这次只复跑指定测试，不代表真实 Provider 或完整 [R0 Gate A](https://github.com/linko-zhao/mini-agent-runtime/blob/b73517648dc0cdcfdf19f0c2617ba2e2bdef3aee/docs/architecture/stages/R0-Acceptance.md) 复验。

1. X01A 为 **2／1**；第二轮是 `user → assistant(Call.ID=c1) → tool(ToolCallID=c1)`，其后最终 assistant 被接纳，完整返回历史共四条。替换 fixture 也改变最终答案。
2. 错结果 ID 为 **1／0**，`protocol` 错误，断言历史长度为 1。沿 Driver 的初始化和拒绝分支可知，留下的只有 user。协议禁止 assistant 的任何非空结果 ID，因此填相同 ID 也不例外。这一相同 ID 的结论来自协议源码，不是该测试变体实测。
3. 重复 ID 为 **2／1**，`protocol` 错误；测试断言历史长度为 3，末条 `ToolCallID` 为 `c1`。结合 Driver 成对接纳、查重后立即返回的顺序，可以推得首次完整组保留，停止时历史为 user、assistant(c1)、tool(c1)，没有第二次读取。

**设计反例，不是上述实测：**假设读取已经成功，但后续下一请求大小检查失败，Driver 不把新组赋给 History；此时可能是 1／1 而历史仍只有 user。不要据此说“没有读取”。另一种假设是系统只保存提议半组：下一轮无法从历史分辨读取是否完成，这正是 R0 成对接纳要避免的歧义，而不是 R0 的观察结果。

<a id="acceptance"></a>
## 理解验收

先回答：为什么 `ToolAttempts=1` 不能证明 History 中已有 tool 消息？如果结果 ID 与提议 ID 的值相同，为什么仍不能让 assistant 填结果字段？

**迁移题（无需写代码）：**一个离线报表系统让规划器提出 `job-7`，执行器生成带 `job-7` 的结果。设计人员想在执行前把规划记录展示为“已完成”，并以执行次数作为完成证明。面对执行后结果校验失败，你会如何修改展示和记录边界？

写下答案后，再看[参考答案](#answers)。

<a id="answers"></a>
## 参考答案

尝试计数在读取前递增，后续失败可以使历史不接纳该组；相同字符串也不能改变字段的责任，结果 ID 由 Runtime 在 tool 消息中填写。迁移题应把“已提议／已尝试”与“结果已校验并接纳”分开展示，保留计划与结果的关联 ID，并在结果可接纳时成对记录；校验失败时只报告已尝试与失败，不凭计数宣称完成。若执行器有外部写副作用，还需要单独设计效果证据与恢复，不能把 R0 内存历史当作保证。
