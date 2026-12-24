# L02｜第二轮请求里，为什么有两个 c1？

用户问「Agent 安全规范要求什么？」同事在准备发给模型的第二轮消息里搜到两处 `c1`，打算按编号去重，删去其中一条。先想想，你需要看哪几个字段才能决定？删前一条和删后一条，各会丢掉什么？

沿用 L01 的分工，模型提出建议，宿主负责执行。本课跟着 R0 的一次同步运行，学会从问题和读取结果写出两轮请求，再拿一份陌生记录，指出它最早在哪里与这次运行矛盾。这是 K1 中的消息协议问题。

## 从四条消息找出两次交接

先从结束时往回看。R0-X01A 的 `actual` 用例把一个按固定规则作答的脚本模型和一个内存文档读取函数交给宿主中的 Driver。Driver 组织这一轮轮交接，把已经接纳的消息按序放在 `Result.History` 里，下面简称 H。四个字母只供我们在纸上标记。

|消息与创建者|Role（角色）|Content（正文）|Call（调用提案）|ToolCallID（回指）|
|---|---|---|---|---|
|U · Driver 封装用户输入|user|Agent 安全规范要求什么？|无|无|
|P · 模型|assistant|无|编号 c1，调用 read_document 读 security-policy|无|
|T · Driver 封装读取结果|tool|发布前必须由人工审核；工具建议不是执行授权。|无|c1|
|F · 模型|assistant|安全规范要求：发布前必须由人工审核；工具建议不是执行授权。|无|无|

**第一次交接，模型把想做的事交给 Driver。** P 的 `Call.Name` 选动作，`Call.Arguments` 里的 `document_id` 选材料，`Call.ID` 给这次申请取号，Driver 要求这个编号非空。即使连续两次读同一份规范，动作和材料都相同，两次申请也得分得开。

**第二次交接，Driver 把读到的内容送回模型。** 读取函数只收到上下文和文档编号，交回字符串和错误。它连 `c1` 都没收到。知道这段文字答复了哪次申请的是 Driver，所以由它把 P 的 `Call.ID` 写到 T 的 `ToolCallID`。说「核对 CallID」，就是跨这两个位置比较。相邻的 P 和 T 合起来才是一组完整的工具消息。

为什么 P 和 F 都写着 `assistant`？角色只说明消息来自谁。模型每次交回一个响应（Response），其中的 `Finish` 说明如何处理随附的消息（Message）。`tool_call` 要有调用、没有正文，`final` 要有非空正文、没有调用。两者都必须是 `assistant`，回指都要留空。进入 H 的只有消息，`Finish` 留在响应上。

以下源码链接都是 R0 验收版本 `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的完整原件。对照 [internal/model/model.go](./snippets/testdata/model.go) 第 9–58 行的 Role、Finish、Call、Message、ToolDefinition、Request、Response 和 Model.Generate，可看到字段如何分层。

## 亲手装出第二轮请求

拿一张纸，左边记 H，右边记累计的「模型尝试次数 / 工具尝试次数」。每次都在**调用前**给相应一栏加一。先把上表遮住，推到读取刚返回、消息接纳、第二次发出请求和运行结束四处，各停一次。试着写出两次输入，尤其留意哪一次才有文档正文。

### 第一次发给模型的是什么

宿主将模型、读取函数和默认限制交给 Driver，开始一次 `Run`。本例上下文有效，问题是非空的合法 UTF-8 文本。Driver 设好超时，建出 H = [U]，另建一个空集合 `seen` 记本次运行已接纳的调用号。此时是 0/0。

每轮开始都检查上下文、模型次数和请求大小。Driver 把 H 逐条复制进请求的 `Messages`，连嵌套的调用和参数字节都另拷一份，避免模型通过共享的内存改写历史。`Tools` 另列可用工具及参数约束。它告诉模型可以申请什么，占请求字节，却不占一条消息。

下面两份 JSON 按本例的 Request 字段完整展开，空的可省字段按编码规则省去，缩进只为阅读。第一次调用 `Generate` 时计数为 1/0。

```json
{
  "messages": [
    {"role": "user", "content": "Agent 安全规范要求什么？"}
  ],
  "tools": [{
    "name": "read_document",
    "description": "Read the security policy document.",
    "parameters": {
      "type": "object",
      "properties": {"document_id": {"const": "security-policy"}},
      "required": ["document_id"],
      "additionalProperties": false
    }
  }]
}
```

脚本见到一条消息，便按预设返回 `tool_call` 和 P，编号为 `c1`。它没有分析问题来选择文档。Driver 先查上下文和模型错误，核对响应的大小、编码和字段组合，复制消息。接着查 `seen` 排除重复申请，解析参数。这里只准调用 `read_document`，参数必须是仅有一个 `document_id` 的对象，值为 `security-policy`。多给一个同名字段，即使值相同也会被拒绝。

还得留有一次工具额度和下一次模型额度，否则即使读出来，也没有机会让模型利用结果。上下文仍有效，Driver 把次数记为 1/1，调用读取函数。函数成功交回「发布前必须由人工审核；工具建议不是执行授权。」**此刻 H 仍是 [U]。**

可对照 [internal/document/document.go](./snippets/testdata/document.go) 第 9–24 行的常量和 Read，以及 [internal/runtime/protocol.go](./snippets/testdata/protocol.go) 第 14–103 行的 documentID、checkJSONSize、validateResponse、cloneMessage 和 newRequest。参数为何要逐项解析，可看 [internal/runtime/protocol_test.go](./snippets/testdata/protocol_test.go) 第 11–31 行 TestDocumentID 对转义键、重复键和尾随内容的测试。

### 读到了，什么时候才能写进去

Driver 检查上下文、读取错误、结果字节数和 UTF-8 编码。通过后，先在临时历史里把 P 和新建的 T 一起接到 U 后面。现在才知道带上结果的完整请求有多大。Driver 用它和工具定义试算下一轮请求的 JSON 字节数，再查一次上下文，才更新 H 并把 `c1` 加入 `seen`。

下图是 R0-X01A 的消息推演。实线沿时间向下，虚线向上读出数据关联。框内是发出的副本。

```mermaid
flowchart TB
  A["读完 1/1 · H 只有 U"] --> B["暂存 U、P、T · H 仍只有 U"]
  B --> C["检查通过 1/1 · H 接纳 P、T"]
  C --> D["再次发送 2/1"]
  subgraph R["第二轮 Request"]
    direction TB
    subgraph M["Messages"]
      direction TB
      U["U · 用户问题"] --> P["P · Call.ID = c1"]
      P --> T["T · ToolCallID = c1"]
      T -. 回指 .-> P
    end
    K["Tools · 读取工具定义"]
  end
  D --> R
  R --> E["模型返回 final 和 F"]
  E --> G["接纳 F · H 共四条 2/1"]
```

从图顶往下推，读完和暂存时都只有 U 被接纳，次数都是 1/1。检查通过才有 H = [U, P(c1), T(c1)]，次数仍是 1/1。回到循环顶部，重新检查并复制这三条，带上原来的工具定义，发给模型才到 2/1。第三条指向第二条。第四条 F 要等模型回应并通过检查才会进入 H，所以第二份请求到 T 为止。

```json
{
  "messages": [
    {"role": "user", "content": "Agent 安全规范要求什么？"},
    {
      "role": "assistant",
      "call": {
        "id": "c1",
        "name": "read_document",
        "arguments": {"document_id": "security-policy"}
      }
    },
    {
      "role": "tool",
      "content": "发布前必须由人工审核；工具建议不是执行授权。",
      "tool_call_id": "c1"
    }
  ],
  "tools": [{
    "name": "read_document",
    "description": "Read the security policy document.",
    "parameters": {
      "type": "object",
      "properties": {"document_id": {"const": "security-policy"}},
      "required": ["document_id"],
      "additionalProperties": false
    }
  }]
}
```

### 哪一条结束运行

在有效上下文中，脚本看见三条消息，就检查第二条是带调用的 assistant，第三条是 tool，且回指等于调用号。满足时，它给第三条正文加上「安全规范要求：」，交回 `final` 和 F。除了一条消息时提案、三条满足条件时作答，其他历史都走脚本的错误分支。

Driver 验证响应，复制消息，再查上下文，追加 F 后返回。此时 `Result.History` 是 [U, P, T, F]，`ModelAttempts` 为 2，`ToolAttempts` 为 1。`Result.Final` 只取 F 的正文，即「安全规范要求：发布前必须由人工审核；工具建议不是执行授权。」

结束取决于收到什么响应。R0-X01B 换用首轮直接返回合法 `final` 的模型，得到 [U, F] 和 1/0。R0-X02 首轮若给出 `length`，即使代码里定义了这个名称，Driver 也不支持这种结束方式，返回 `ErrProtocol`、[U] 和 1/0。

分开查两个判断点。[internal/model/scripted.go](./snippets/testdata/scripted.go) 第 16–42 行 Scripted.Generate 决定脚本返回什么。[internal/runtime/driver.go](./snippets/testdata/driver.go) 第 13–46 行 Limits、Result、Driver、New 和第 47–142 行 Driver.Run 说明宿主怎样处理返回值，其中第 118–140 行区分了读取、暂存和接纳。

按源码推断，若只把第二轮副本中的 `P.Call.ID` 和 `T.ToolCallID` 都改成空字符串，脚本在三条消息的分支里仍会判定两者相等并作答（`scripted.go` 第 32–38 行），但真实 Driver 在首轮就会以 `ErrProtocol` 拒绝空编号提案，根本不会读取文档（`driver.go` 第 91–93 行，`protocol.go` 第 74–78 行）。

## 如果只差一个字节

R0-X04 的 `next request` 把请求上限设为第二轮完整请求编码后的字节数，恰好能跑完。把上限减一，第一轮仍能发出，文档仍读得出，卡住的是暂存之后的试算。Driver 返回 `ErrBudget`，次数 1/1，H 只有 [U]，Final 为空。第二次模型调用从未发生。

这个结果能解释为什么要等。若一见 P 就把它写进 H，排障时容易看出模型申请过什么。但假如读取失败，历史末尾便留下孤零零的 P。想把历史再交给模型，还要决定删去 P，还是约定一种表示失败的工具消息。R0 选择成组接纳，让调用者拿到的历史保留此前的完整部分。代价是只看 H 连工具试没试过都无法确定。R0-X05 中读取函数返回错误，也得到 [U] 和 1/1，须看 `ErrToolFailure` 才能与上例区分。

上下文也会改变结果。若读取返回后检查发现已取消，Driver 当场带错返回，已计的读取仍算一次，P 和 T 还没写入。若取消发生在成组接纳之后，下一轮开始时才检测到，已接纳的一组会保留。退出不会撤销已经发生的读取，R0 也不会自动恢复这一趟运行。

再看同一次成功读取，有没有更省事的记法？

- 只保留正文能省字节。再问「是谁申请读哪份文档」时，单凭这句话已经答不出。
- 保留两条，靠相邻位置配对。在一次同步读取、传递全程无误时够用。若有人把紧邻的结果换成另一份，只有位置就无法发现编号冲突。
- 留下显式回指，可以核对这条结果声称答复的是哪次申请。多付的是请求字节与维护 `seen` 的成本。按文档号查重还会误伤再次读取同一材料的新申请。

所以，审一份记录先问它来自哪里。若声称是本例第二轮输入，依次看角色和字段、P 与 T 是否相邻完整、组内编号是否相同。若有多组，再查各组的提案编号是否互异。即使全对，也只能说这些关系说得通。有人照抄编号、替换正文，配对仍会通过。它无法证明真的执行过、文字可信，或操作已获授权。

## 配对实验

把第二轮请求抄成三个互相独立的副本。都保留原来的 U、P(c1) 和工具定义，若有 T 就沿用原文。上下文有效，直接交给 `Scripted.Generate`。

|输入|第三条消息|
|---|---|
|A · tool c1|T 的 ToolCallID 为 c1|
|B · tool c2|T 的 ToolCallID 为 c2|
|C · 无结果|没有第三条|

先分别预测「作答」或「报错」。在纸上沿脚本的判断顺序写下消息条数、检查到的角色和编号、停止位置与返回值。再从 A 出发，只删 P，保留 T，推一次。最后答复开头那位同事。

这里只模拟脚本读副本的行为。真实 `Run` 接收问题字符串，自己构造历史，不能把这几份历史塞给它。实验没有 Driver 的尝试计数或历史更新。工作台覆盖 A、B、C，提交预测后逐步对照，回退只切换画面。找出预测第一次偏离的条件，复位重试。纸笔练习可以划掉自己的推演，保留原始输入再来一遍。

[核对配对实验](#配对判断)

## 在真实运行里改一处

接下来每次都从原问题、默认限制和空的 `seen` 重新开始。先预测哪一步最早出现差异，谁在检查什么，还会不会读取或再问模型。写出停止时的 H、累计次数、Final 和错误。

1. **R0-X01A · changed**。真实读取成功后，包装读取函数的代码把交回的文字换成「仅允许从受控环境发布。」两份请求里哪些字段会变？
2. **R0-X02 · wrong tool result ID**。测试模型返回第一份提案 P 时，额外把同一条消息的 `ToolCallID` 填成 `wrong`。若改填 `c1` 呢？
3. **R0-X02 · DuplicateID**。改用每次都给出相同提案 P(c1) 的测试模型。圈出所有出现 c1 的位置，哪两处需要相等？哪两处需要不同？

### 怎样复跑和改动

在装有 Go 1.27、包含上述 R0 提交的仓库根目录，用独立 worktree 练习。选一个未占用的相邻路径。在 [integration/runtime_test.go](./snippets/testdata/runtime_test.go) 中先定位第 40–50 行 requireOutcome，再读第 52–110 行 TestR0X01A_ReadDocument 与 TestR0X01B_DirectFinal、第 120–185 行 TestR0X02_InvalidProposal、assertInvalidResponse 与 TestR0X02_DuplicateID。字节和工具错误对照在第 220–265 行 TestR0X04_ByteBudgets 及第 350–387 行 TestR0X05_DependencyFailures。

```sh
git worktree add --detach ../mar-l02-practice 78be98ad43752c007767bf1e66d4d8bd3e09ab59
cd ../mar-l02-practice
go test -count=1 -v ./integration -run '^TestR0X0(1A|1B|2|4|5)'
```

先看原用例是否通过。再在练习副本中只改第 133 行，把赋给 `ToolCallID` 的 `"wrong"` 换成 `"c1"`，保持原断言。写下你预计断言能否成立及理由，再单独复跑。

```sh
go test -count=1 -v ./integration -run '^TestR0X02_InvalidProposal$/^wrong_tool_result_ID$'
```

确认出现目标子用例名称。`-v` 展示测试名称与状态。要核对具体消息，读第 62–66、81–95 行怎样比较两轮请求和最终历史。要核对停止位置，结合错误、次数和源码顺序推导。测试通过时不会逐步打印这些快照。

[核对运行和改动](#运行判断)

## 换一份记录再试

1. 不看字段表，向同事解释谁给申请编号、谁写回指、谁有权把这两条加入 H。只看位置可能漏掉哪类问题？
2. 有效上下文下，拿第二轮副本把两处编号都换成 `a7`，再把提案中的文档号改成 `other`，其余保持原样。直接交给脚本会怎样？若模型在一次新 Run 的首轮就提出这份申请，Driver 能构造出这样的第二轮吗？
3. 假设给订单助手设计两次查价，订单相同，第一次成功，第二次读取失败。沿用本课的成组接纳方式，你会怎么编号，留下哪些历史和尝试记录？谁决定是否还有下一轮，继续时要注意什么？

[核对理解与迁移](#迁移判断)

## 参考答案

### 配对判断

- **A 作答。** 三条消息，第二条是带调用的 assistant，第三条是 tool，回指与调用号同为 c1。脚本返回 `final` 和 assistant 消息「安全规范要求：发布前必须由人工审核；工具建议不是执行授权。」
- **B 报错。** 长度和角色都通过，首次分歧在比较 c2 与 c1。若你预计作答，试着指出第三条究竟声称回答了哪次申请。
- **C 报错。** 只剩两条，脚本连核对编号的分支都进不去。反过来删 P 也只剩两条，且 T 失去了回指对象。

B、C 和只删 P 的副本都得到 `scripted model received unexpected history`。这是直接调用脚本的推演，没有 Driver 返回的 `ErrProtocol`。开头两条都应保留，一条交代申请，一条交代答复。按字符串去重会拆散它们。

### 运行判断

1. **changed**。第一次请求发出时还没有读到文字，所以原样保留。差异始于读取包装器交回字符串。第二次请求只变 T.Content，两处 c1 不动，脚本仍加相同前缀。H = [U, P(c1), T(c1), F]，T 的正文为「仅允许从受控环境发布。」F 的正文及 Final 均为「安全规范要求：仅允许从受控环境发布。」次数 2/1，成功返回。这也给出了编号一致却不能保证内容原样的例子。
2. **wrong tool result ID**。首轮响应检查要求 assistant 的回指为空。此时还没有 T 可与 P 比较。Driver 返回 `ErrProtocol`，H = [U]，1/0，Final 为空。改填 c1 依旧非空，按源码推断，原来要求拒绝的测试仍应通过。若你预计恢复读取，检查自己是否把 assistant 上的字段当成了 tool 上的字段。
3. **DuplicateID**。第一次提案与第一条结果必须同号，接纳后 `seen` 已有 c1。第二次模型调用发出后又收到提案 c1，两个提案撞号。Driver 在下一次读取之前返回 `ErrProtocol`，H = [U, P(c1), T(c1)]，2/1，Final 为空。若你写成 2/0，漏记了第一次读取。若写成 2/2，把收到申请当成已尝试执行了。

### 迁移判断

1. 模型填 P.Call.ID，Driver 接到读取函数的字符串后填 T.ToolCallID，并在下一请求大小和上下文检查通过后成组接纳。紧挨着的 T(c2) 仍可能答非所问，位置检查发现不了它与 P(c1) 的冲突。
2. 脚本看到三条、角色合适、调用存在、两处 a7 相等，仍拼出原答案。它没有重查首条消息、工具名和参数。真实 Driver 接到首轮提案时，a7 可以是新编号，但 `documentID` 不接受 `other`，读取前就返回 `ErrProtocol`、1/0、[U]，Final 为空。这份副本无法由该路径生成。
3. 一种设计是首轮用 q1，结果回指 q1，第二轮申请用 q2。假定每轮模型各提案一次，两次查价都已发起，历史只留 [U, P(q1), T(q1)]，另记模型尝试两次、工具尝试两次、读取成功一次及 q2 的错误。按 R0 的失败处理，宿主会停下，没有下一轮。若新系统要继续，应由宿主决定是否允许重试、还有多少额度，以及怎样告知模型第二次失败。只传完整前缀能避免半组，却可能让模型把旧价格当作最新结果，得为失败信息另定表达方式。
