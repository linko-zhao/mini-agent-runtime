# L01 模型如何通过工具回答文档问题

> 你问：“Agent 安全规范要求什么？”助理答：“安全规范要求：发布前必须由人工审核；工具建议不是执行授权。”

冒号后面的文字和内部文档一字不差。能凭这一点证明助理刚才查过文档吗？假如明天规范改了，你会改动哪个输入，观察哪一次调用，来证明答案跟着文档走？先写下你的判断。

- R0 · 运行机制型 · 学习顺序为 K0 模型与执行权 → K1 消息与循环 → K3 固定只读工具入门
- 前置：无前置单元，能读 Go 接口调用和 JSON 即可。建议分两次读：先追一次回答，再独立推演反例。
- baseSha: `159ba6fcda64f2e17c89404b90fff258d98acc86`
- sourceSha: `78be98ad43752c007767bf1e66d4d8bd3e09ab59`
- 证据：固定 R0 的 Go 行为已验收（`tested`）；图解、纸面推演和交互回放是教学模拟（`simulation`）。本稿为候选，未发布。

读完后，合上源码，画出谁调用谁，对照两份模型请求，圈出文档正文第一次出现的位置。再给两次都没有答案的运行写一份排障记录，说明怎样判断读函数有没有被调用。最后，试着为库存问答选择何时查询。

## 一句话需要什么证据

把问题缩小到一台机器。文档只有一份，编号 `security-policy`，正文存在进程内。用户只给了问题，没有粘贴原文。模型能收到消息和一份工具说明，说明里写着“可以读取安全规范”，还规定了文档编号。**知道去哪儿查，和已经查到了什么，是两件事。**

想象把模型换成隔壁房间的同事。你能递给他一张表格，上面写着可申请的资料名称；他能把填好的表格递回来。此时他知道资料名称，你知道他想看哪份资料，谁也不能把申请表当作原文。还缺一次真实的读取，以及一条把读取结果送回去的路径。

这个比喻有个限度：同事或许记得旧版规范。即便他回答正确，也不能据此证明查阅动作发生过。本课要追的是**这次回答所用的材料从哪里进入程序**，不是模型在训练时学过什么。

### 同一个问题，三种安排

如果提问时已经附上可信原文，请模型整理一遍就够了。只调用一次，路径短；材料若已过期，整理得再准确也不能把它变成最新版。

如果产品规定每次都要查当前规范，宿主程序可以先读，读成功才把问题和原文一起交给模型。这样，读取是回答的前置条件。代价是即使问题只问“规范是什么意思”，也得付出一次读取。这里的固定工作流同样可以只调用一次模型，区别在于**谁把读取规定为必经步骤**。

再换一个要求：有些问题允许直接回答，有些需要参考文档。现在首轮响应可能是一段答案，也可能是一份读取建议。程序必须能分辨两者，检查建议，执行允许的动作，把结果送回模型，还得知道什么时候停。这段负责推进一次任务的程序就是本课讨论的 Runtime；其中作出下一步控制决定的对象叫 **Driver**。

前两种是方案比较。第三种是 R0 采用的控制结构，但 R0 的 CLI 接的是一个固定脚本，不会真的根据语义判断“需不需要查”。我们用脚本排除随机性，用不同测试响应检验同一个 Driver 能走哪些路。

## 第一次往返：谁拿到了什么

### 宿主给两边的东西并不相同

命令行程序是这里的宿主。它知道哪一个 Go 函数能读文档，也负责把问题送入系统。启动时，它给 `Scripted` 两个字符串：工具名 `read_document` 和文档编号 `security-policy`。它给 `runtime.New` 的则是这个模型、真正的 `document.Read` 函数和运行限制。最后调用 `driver.Run(ctx, 问题)`。

这个区别决定了调用方向。脚本能写出一个函数的名字，但脚本没有拿到那个函数。Driver 才能通过自己持有的 `read` 调用它。反过来，读取函数只需要上下文和编号，不必知道是谁提问、模型说过什么，也不负责再问模型。

[宿主装配：cmd/runtime/main.go · run，第 22–38 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/cmd/runtime/main.go#L22-L38)

同一个 Driver 可以服务多次调用。一次 `Run` 的问题、历史和计数却不应该流进下一次。于是 Driver 保存的是依赖和限制；每次进入 `Run`，才新建局部的 `Result`。若问题为空或不是有效的 UTF-8，Driver 返回 `ErrInvalidInput`，此时还没有历史。输入、依赖和限制检查通过后，Driver 给这次运行设定超时（默认 5 秒），把用户问题作为第一条消息，初始化空的 `seen`。这里的历史只是这次运行内的记录，不是跨会话记忆或可供重启的存档。

[运行边界：internal/runtime/driver.go · Result、Driver、New 与 Run 初始化，第 22–62 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L22-L62)

### 第一份请求里没有答案

把用户消息简记为 **U**。此刻历史 `H = [U]`。Driver 构造的模型请求 `Request` 有两个并列字段：

| 字段 | 这一轮放了什么 | 它回答的问题 |
| --- | --- | --- |
| `Messages` | 一条 `user` 消息，内容是“Agent 安全规范要求什么？” | 到目前为止发生了什么？ |
| `Tools` | 一项定义：`read_document`、用途说明和只接受指定 `document_id` 的参数约束 | 这次允许模型提出什么形式的建议？ |

工具说明不是对话消息，更不是可执行函数。每轮开始时，Driver 先检查上下文和剩余模型次数，再检查输入长度及请求的 JSON 字节数。它逐条复制消息，遇到调用还要复制 `Call` 和参数字节。这会多用一些内存，却保护了历史。如果只复制外层列表，收到请求的一方仍可能经由内部指针或字节切片改动 Driver 的记录。

[请求的形状：internal/model/model.go · Call、Message、Request、Response、Model，第 25–58 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/model/model.go#L25-L58)

[复制与定义：internal/runtime/protocol.go · cloneMessage、newRequest，第 85–103 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L85-L103)

Driver 再次确认上下文有效，在实际调用 `Generate` 前把 `ModelAttempts` 加一。模型同步返回后，Driver 依次检查上下文、调用错误和响应是否合法，随后复制响应中的消息。**尝试过一次，不等于已经接纳了一条消息。** 下文用 `M/T` 表示两种累计尝试次数，前者是模型，后者是工具。现在是 `1/0`。

[发送与接收：internal/runtime/driver.go · Run 循环入口至复制响应，第 63–94 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L63-L94)

### 模型递回一张申请表

脚本看见一条消息，返回下面这份响应。为便于阅读，按 JSON 字段展示，缩进经过整理，并非网络抓包。

```json run-data
{
  "finish": "tool_call",
  "message": {
    "role": "assistant",
    "call": {
      "id": "c1",
      "name": "read_document",
      "arguments": {"document_id": "security-policy"}
    }
  }
}
```

`Finish` 告诉 Driver 如何解释这次响应；`Message` 才是可能进入历史的那一部分。把这条 assistant 消息叫作提案 **P**。`c1` 标识这一次申请，`security-policy` 标识那一份文档。两次申请同一份文档可以有不同申请编号，不能拿文档编号代替调用编号。

现在停笔。假设此刻程序退出，能否从上面的 JSON 找到“发布前必须由人工审核”？找不到。这个缺口正是下一次真实调用需要填上的地方。

## 从建议到读取：决定权在哪里

工具说明已经限定了参数，为什么还要检查一次？因为说明是发给模型看的数据，返回值仍可能不合约。若把返回的任意名字直接当作可调用函数，宿主原本限定的能力就失去了意义。

Driver 检查响应字段的长度、调用字段的 UTF-8 编码和序列化后的响应大小。随后核对消息的角色为 `assistant`，且 `ToolCallID` 为空。合法的 `final` 应有非空的 UTF-8 文字且不带调用。合法的 `tool_call` 应有调用、非空 ID、指定工具名，且不能夹带答案。

对于提案，Driver 用本次运行的 `seen` 排除已接纳过的 ID，再解析参数。解码后的对象必须恰好有一个 `document_id`，值只能是 `security-policy`，不能混入重复键、额外字段或第二份数据。

[响应规则：internal/runtime/protocol.go · validateResponse，第 48–83 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L48-L83)

[参数规则：internal/runtime/protocol.go · documentID，第 14–35 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/protocol.go#L14-L35)

即便申请填写正确，Driver 还要回答一个经济问题：读完以后，能不能再问模型？本例的读取函数只返回原文，不能完成最后的回答。如果模型次数已经用完，再读一次只会得到无法交给模型的材料。因此在派发前，工具和模型都必须还有可用次数。默认上限分别为工具 2 次、模型 4 次；这是上限，不是要求用完的配额。

检查通过且上下文仍有效，Driver 才把 `ToolAttempts` 加一，调用 `d.read(ctx, "security-policy")`。宿主注入的 `document.Read` 检查取消和编号，返回固定的进程内文本：

> 发布前必须由人工审核；工具建议不是执行授权。

在文档里，这句话规定了发布前的审核要求。在程序里，`document.Read` 读取成功时只把这段文字作为字符串返回给 Driver。读到“必须由人工审核”不会创建审批流程，读到“发布”也不会触发写操作。R0 只有这一项固定读取能力。

[派发位置：internal/runtime/driver.go · 已见 ID、参数、剩余额度与 read，第 104–119 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L104-L119)

[正文来源：internal/document/document.go · 常量与 Read，第 9–24 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/document/document.go#L9-L24)

## 第二次往返：什么时候才算读到了

### 读函数返回时，先别急着改历史

此时 Driver 手里有提案和刚收到的字符串，`M/T = 1/1`。但 Driver 尚未决定接纳它们，所以 `H` 仍是 `[U]`。把这个瞬间和下一步分开，才能解释后面的取消实验。

读函数交还控制权后，Driver 先看上下文是否失效、工具是否报错，再检查正文大小与 UTF-8 编码。通过后，它自己构造一条 `tool` 消息 **T**：`Content` 放原文，`ToolCallID` 填提案的 `Call.ID`，也就是 `c1`。文档函数从未接收 `c1`；把读取结果与申请关联起来是 Driver 的工作。

Driver 暂时拼出 `[U, P, T]`，连同工具定义一起检查下一份请求是否放得下，并再次检查上下文。都通过，才把这一组写入 `Result.History`，将 `c1` 记入 `seen`。这样，下轮不会拿到一条只有申请、没有对应结果的历史。这里说的“一起接纳”指本次函数内的赋值边界，不是数据库事务。

[接纳位置：internal/runtime/driver.go · 读取后检查、候选历史与接纳，第 118–141 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L118-L141)

### 把自己放在模型的位置

如果只给你“发布前必须由人工审核……”这一行，你不知道原问题是什么。如果只给你提案，你又没有原文。第二次请求把问题、查阅意图和对应结果放在一起。此时才有足够的信息按本例的规则组织回答。

![第二次请求中，提案 P 和结果 T 通过 c1 配对。答案 F 只出现在最后的历史里。](history.svg "图 1 · R0-X01A 的两次请求与最终结果")

从上往下读，先在第二次请求中找出两处 `c1`。它们把哪两条消息连在一起？为什么不能提前把 F 放进这次请求？

第一次请求的 `Messages` 只有 U，也就是用户问的“Agent 安全规范要求什么？”。第二次依次是同一个问题 U、助手的读取提案 P 和记录文档原文的工具消息 T。P 的 `Call.ID` 与 T 的 `ToolCallID` 都是 `c1`，因此能把结果配回这次提案。两次请求都把 `read_document` 的用途和参数约束单列在 `Tools` 中。

直到模型回答并通过检查，`History` 才从 `[U, P, T]` 变为 `[U, P, T, F]`。提前放入 F，就等于让模型在回答前看见自己的答案。`Final` 只取 F 的文字“安全规范要求：发布前必须由人工审核；工具建议不是执行授权。”

Driver 回到循环顶部，再次从已接纳历史构造请求，仍在原来那一行调用 `Generate`。第二次调用使计数变为 `2/1`。脚本看见三条消息，检查第二条是带调用的 assistant 消息、第三条是 tool 消息且 ID 对得上，才在工具正文之前加上固定前缀“安全规范要求：”。这就是开头那句话两部分的来源。

[脚本两轮的规则：internal/model/scripted.go · Scripted.Generate，第 9–42 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/model/scripted.go#L9-L42)

这次响应是 `final`。Driver 验证通过后，再检查取消，把这条 assistant 消息 **F** 追加到历史，并把它的文字复制给 `Result.Final`，随后返回。宿主从 `Final` 打印文字，而不是把整个历史或原始响应打印出来。

[结束位置：internal/runtime/driver.go · final 分支，第 91–102 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/driver.go#L91-L102)

![Driver 在两次模型调用之间调用只读函数。原文刚返回时历史仍为 U，检查通过后才一起接纳 P 和 T。](run.svg "图 2 · R0-X01A 的一次同步运行")

时间从上往下，实线表示调用，虚线表示返回。沿每条虚线找出谁重新取得了控制权。按“模型 / 工具”记下累计尝试次数，每次调用前才给相应计数加一。

1. 宿主把问题交给 `Driver.Run`。初始化后历史为 `[U]`，次数为 `0/0`。
2. Driver 用 `[U]` 调用脚本模型的 `Generate`，次数为 `1/0`。模型返回提案 P，第一次调用到此结束。
3. Driver 检查响应、调用 ID、参数、剩余额度和上下文。确认还能调用一次工具并再问一次模型，才调用 `document.Read` 读取 `security-policy`。原文刚返回时，次数为 `1/1`，历史仍为 `[U]`。
4. Driver 检查上下文、读取错误、结果大小与编码，再检查下次请求大小和上下文。全部通过后，历史变为 `[U, P, T]`，次数仍为 `1/1`。
5. Driver 用 `[U, P, T]` 再次调用 `Generate`，次数才变为 `2/1`。模型返回 `final`，Driver 检查通过后把 F 追加到历史，将 F 的文字写入 `Final`，向宿主返回 `Result`。

## 为什么相同的历史可能意味着不同的事

把 Driver 想成同时回答两个问题的人。**我已经尝试了什么？** 看 `ModelAttempts` 和 `ToolAttempts`。**我能把什么交给下一轮？** 看接纳后的 `History`。如果只记后一项，工具执行后、结果接纳前发生的中断就会被误读成“从未调用”。

再看停止位置。合法 `final` 会结束循环，哪怕此前没有工具消息。响应违反协议时，Driver 报告 `ErrProtocol`。次数不够或数据超出字节上限时，它报告 `ErrBudget`。若调用过程中发生取消，依赖返回后 Driver 先检查上下文，不能因为手里碰巧有文本就提交结果。发现取消时返回 `ErrCancelled`，超过截止时间时返回 `ErrDeadline`。若上下文仍有效，模型或工具自身的错误分别归入 `ErrModelFailure` 和 `ErrToolFailure`，保留原始原因。错误路径返回当前 `Result` 和错误，失败时 `Final` 为空。调用方可以检查错误类型，但 CLI 只报告错误，不会自动续跑。

[错误分类：internal/runtime/errors.go · contextError 与错误值，第 9–28 行](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/internal/runtime/errors.go#L9-L28)

这里没有一个持久化的“下一步”可以在进程重启后接着执行。重新调用 `Run` 会得到新的历史和计数。也不要把合作式取消理解成能强制打断任何函数：本例的依赖会检查或等待上下文，Driver 还要等同步调用返回才能进行下一次检查。

## 预测实验

每次都从同一个问题“Agent 安全规范要求什么？”开始。除题面指定的变化外，提案使用 `read_document` 和 `{"document_id":"security-policy"}`，模型与工具次数上限为 `4/2`。每个输入都是独立的 Run。测试中可以替换模型或读取函数，CLI 没有这些切换开关。

**先写预测，再对照。** 每个停顿点记一行：谁向谁传什么、当前 `H`、累计 `M/T`、下一步、若停止则写错误或答案。不同意对照结果时，找第一条不同的箭头，不要只改最后的次数。下列 JSON 是教学回放数据，含反馈，作答前不必打开。纯 Markdown 读者直接用纸笔，完成后查[实验答案](#实验答案)。在工作台中先提交预测，再逐步前进、回看或播放；复位只清除本次练习，不会执行或撤销任何 Go 调用。

### A 同一个问题，两份材料

R0-X01A。先按脚本规则推一遍，读取返回“发布前必须由人工审核；工具建议不是执行授权。”在提案返回、读取刚返回、下一份请求发出、Run 返回四处停笔。哪一步开始，模型输入里才有原文？

[输入 A1 · 原始材料](actual.json)

再从头开始。测试包装器仍调用真实 `Read`，但成功后把交给 Driver 的文字替换为“仅允许从受控环境发布。”先在两份请求中圈出会变的字段，再写出完整答案。哪一部分始终不变？

[输入 A2 · 替换材料](changed.json)

### B 第一份响应

R0-X01B。换一个测试模型，第一次返回 `Finish=final`、`Role=assistant`、`Content=direct answer`，不带调用。工具定义还在。在图 2 上补画这条分支的出口，写出下一步和最终历史。这个结果能为文档查证提供什么证据？

[输入 B · 一段文字](direct.json)

### C 名字与编号

R0-X02。第一组只把首轮提案的工具名改成 `other`，编号 `c1`，参数不变。第二组从头开始，模型连续两次返回同一个 `read_document` 提案，编号都是 `c1`。分别标出最后一条被接纳的消息。第二次收到提案，是否意味着第二次读取？

[输入 C1 · 工具名 other](other.json)

[输入 C2 · 两张 c1](duplicate.json)

### D 剩余次数

R0-X03。这里不用原脚本。模型每轮都建议读取，调用 ID 是与当前消息条数等长的一串 `x`。分别把模型和工具上限设为 `1/2`、`4/1`。先算出每轮 ID，再判断 Driver 是否派发。哪一项限制决定了停止位置？

[输入 D1 · 上限 1/2](model-limit.json)

[输入 D2 · 上限 4/1](tool-limit.json)

### E 返回的那一刻

R0-X05。模型给出 `c1`。原测试的读函数替身通过 `entered` 通知另一协程执行取消，自己等待 `ctx.Done()`。本题回放依据的 Go 观测则由读函数替身直接同步调用 `cancel()`。

两种情况下，替身都在上下文已经取消时返回文字 `discarded` 和错误 `also discarded`。预测 Driver 会先处理哪个信号，报告哪类错误，历史里有什么。只看历史，能把这次运行和 C1 区分开吗？

[输入 E · 读函数内同步取消](cancel.json)

## 理解验收

不看图和代码，任选纸笔或口述。先答完四题，再看[理解验收答案](#理解验收答案)。

1. **复述。** 同事说：“模型调了文档库，把结果记住，再回答我。”用两分钟改写这句话，画出四个参与者。指出真正持有函数的一方，以及第一轮结束后谁仍持有问题。
2. **推演。** 读函数刚返回成功，Driver 尚未检查结果。此时有人把最终历史直接复制成下一次模型请求。指出时序上的错误，写出此刻的历史、正确的下一份请求和成功返回的区别。
3. **排障。** 两份报告都只有一条 user 消息，`Final` 为空。能否据此保证工具没有被调用？还要查哪两个字段、哪类证据？举出计数相同但停止原因不同的例子。
4. **迁移。** 现在做库存问答：甲已在请求中给出可信库存快照；乙要求每次都查实时库存，查不到就不能答；丙允许直接解释库存规则，问数量时才需要查。分别选一个最简单的方案，并说明它不能保证什么。如果丙也要求数量必须有来源，你要把约束放在哪里？

能认出提案只是起点。能独立重建两轮输入、说明控制权，才算能解释；还能定位失败并为新约束选择方案，才达到本课的迁移目标。测试通过不能代替这些判断。

## 随身讲义

### 从文档问题重建一次运行

给定问题“Agent 安全规范要求什么？”，假定原文只在本地，模型只收到问题和工具说明。**要证明回答使用了这次读取的内容，要同时追踪调用方向和文字来源。** 只看答案是否正确，不足以证明查过。

宿主把脚本模型、只读函数和限制组装成 Driver。每次 `Run`，Driver 自己保存历史并推进循环。模型收到的是消息副本和工具说明，能返回文字或提案；工具拿到的是文档编号，能返回文字或错误。模型不持有这个读取函数，工具也不会自己叫醒模型。

记 `U` 为用户问题，`P` 为助手提出的 `read_document` 调用，`T` 为工具结果，`F` 为助手的最终回答。第一次模型输入是 `[U]` 加工具定义。脚本返回 `P`，其中 `c1` 是申请编号，`security-policy` 是文档编号。Driver 检查响应、重复编号、参数、剩余调用次数和取消状态，才会读文档。

读取返回的是“发布前必须由人工审核；工具建议不是执行授权。”此刻已经尝试一次模型、一次工具，已接纳历史仍只有 `[U]`。Driver 检查返回内容，生成带 `ToolCallID=c1` 的 `T`，确认下轮请求放得下且未取消，才接纳 `[U,P,T]`。这三条消息加工具定义构成第二次输入。脚本核对关联关系，加上“安全规范要求：”作为回答。Driver 接纳 `F` 后返回四条历史，`Final` 只有答案文字。合计两次模型、一次工具。

怎样知道这次读取影响了答案？保留问题和脚本，只在读取成功后替换返回文字。首轮请求保持不变，第二轮请求中只有 `T.Content` 改变，答案前缀后的文字也跟着变。这个对照把读取、进入模型输入和影响输出三件事连了起来。

排障时分开问：动作开始了吗？结果被接纳了吗？为什么停止？看尝试次数、历史和错误，不能只看其中一项。模型直接给出合法答案也能结束；工具名不对、没有下一轮额度都可能在读取前停止；读取中取消则可能已尝试却没有结果消息。这些记录只属于本次运行，不能用于重启续跑。

选择方案时，材料已给可直接整理；读取必做就由程序先查再答；读取可选才让模型提出建议并由程序检查。固定脚本验证的是这套协作关系，不证明真实模型总会选对工具，更不证明每个成功答案都经过查证。

## 来源与附件

[开工时的 Gate A 验收记录](https://github.com/linko-zhao/mini-agent-runtime/blob/159ba6fcda64f2e17c89404b90fff258d98acc86/docs/architecture/stages/R0-Acceptance.md#L3-L54)与[历史记录](https://github.com/linko-zhao/mini-agent-runtime/blob/49936e21c767e1a827abc4500a914b7e37751a7a/docs/architecture/stages/R0-Acceptance.md#L7-L54)内容一致。本课 `sourceSha` 在 Ubuntu 24.04 通过 CI；验收记录中的本地 Linux amd64、Go 1.27.4、离线 CLI 运行来自仅差文档的 `c2eb890e549a39911880942c13b2cfb328b670f2`。正文各段链接指向固定 `sourceSha` 的相应行，没有从浮动分支摘取实现。

[本课 Go 观测数据与采集说明](golden.json)

核对时先看[问题、提案工厂和共同断言](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L18-L50)。`requireOutcome` 同时检查错误匹配、两类次数和历史长度，失败时还检查没有最终答案。只看命令行输出无法得到这些内部事实。

| 要查证的结论 | 固定工程证据 | 证据限度 |
| --- | --- | --- |
| 原文变化传到回答，两轮输入可逐条核对 | [R0-X01A · TestR0X01A_ReadDocument](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L52-L99) | 替换的是成功读取后的返回文字，不是线上文档更新 |
| 同一 Driver 可以不读就结束 | [R0-X01B · TestR0X01B_DirectFinal](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L101-L118) | 替换了模型，不是换一种问法 |
| 不合约的提案不会触发新的读取 | [R0-X02 · InvalidProposal 与 DuplicateID](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L120-L185) | 固定工具边界，不是通用授权系统 |
| 两项次数限制都影响派发 | [R0-X03 · CallBudgets](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L187-L218) | [R0-X04 字节边界](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L220-L265)另有测试，不等同于次数 |
| 取消时尝试数与实际进入次数一致 | [R0-X05 · Cancellation](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L276-L329) | 原测试由另一协程取消，观测附件在读函数内同步取消。只对照返回后的检查顺序与结果 |
| 模型修改请求副本后，历史仍保留原问题和调用参数 | [R0-X06 · MessageAndRunOwnership](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/runtime_test.go#L402-L442) | 覆盖测试中的并发与后续运行，其他依赖的线程安全还需单独验证 |
| 生产代码的模型调用点与 CLI 输出 | [架构检查](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/architecture_test.go#L19-L64)、[R0-X07 · CLI](https://github.com/linko-zhao/mini-agent-runtime/blob/78be98ad43752c007767bf1e66d4d8bd3e09ab59/integration/cli_test.go#L16-L47) | 一个调用点可以执行多次；CLI 不输出每步历史 |

本次在 Linux amd64、Go 1.27.4 上用 `sourceSha` 的隔离副本复跑了集成测试。另在副本中用包装器记录模型请求和响应、读函数参数和返回值，再核对 Run 结果及错误。八组输入共 34 个调用与返回事件，观测结果与附件的 `observations` 一致。

两张图和八个输入的附件就在对应段落。图中和回放中的停顿点按固定源码的执行顺序拆分，用于辨别在途数据和已接纳历史，并不表示 Go 导出了每个局部变量或逐行事件。这里没有远程模型、网络检索、持久化或写操作。

### 在隔离副本中复现

可选。需要本地 Git 已有固定提交，Go 1.27.4 已安装。下面从仓库根把固定源码导出到新的临时目录，只在该副本中运行测试。先预测 A2 的返回值，再看 `changed` 子测试如何在真实读取成功后替换文字并核对请求与答案。预计所有选中的测试通过，退出码为 0。最后一条命令没有包装器，预期退出 0，输出 A1 的答案。`-v` 不会自动打印所有消息。

```sh command
(
  set -eu
  src=78be98ad43752c007767bf1e66d4d8bd3e09ab59
  work=$(mktemp -d)
  git archive -o "$work/source.tar" "$src" go.mod cmd internal integration
  tar -xf "$work/source.tar" -C "$work"
  cd "$work"
  export GOTOOLCHAIN=local GOPROXY=off GOWORK=off
  go test -count=1 -v ./integration -run '^TestR0(X01A_ReadDocument|X01B_DirectFinal|X02_InvalidProposal|X02_DuplicateID|X03_CallBudgets|X04_ByteBudgets|X05_Cancellation|X06_MessageAndRunOwnership|X07_CLI)$'
  go run ./cmd/runtime 'Agent 安全规范要求什么？'
)
```

## 参考答案

### 实验答案

**A1。** 提案刚返回：模型 → Driver，`1/0`，`H=[U]`，手里是 `P`。读函数刚返回：工具 → Driver，`1/1`，`H=[U]`，手里多了正文。检查通过才接纳 `P,T`；Driver → 模型，`2/1`，`H=[U,P,T]`，此时原文第一次进入模型输入。最后模型 → Driver 返回 `F`，Driver → 宿主返回 `H=[U,P,T,F]`，次数仍为 `2/1`，答案是“安全规范要求：发布前必须由人工审核；工具建议不是执行授权。”

**A2。** 次数和顺序均不变。第一次请求没有任何变化；第二次请求只有第三条消息的 `Content` 改变，`c1` 和工具定义不变。`F.Content` 与 `Final` 变为“安全规范要求：仅允许从受控环境发布。”固定前缀来自脚本。若预测第一次请求也变化，就把读取后才出现的文字提前放进了工具说明。这个对照排除了本例始终返回同一句完整答案的解释。

**B。** Driver 收到合法 `final`，接纳 `F` 并返回 `direct answer`，`1/0`，`H=[U,F]`。即使请求声明了可用工具，也没有任何读取。成功只能证明程序接受了这条答案，不能证明它查过资料。

**C1。** 首次响应的名字不符，Driver 在校验响应时返回 `ErrProtocol`。`1/0`，`H=[U]`。若预测读取函数报错，就把拒绝位置放晚了一步。

**C2。** 第一次 `c1` 完成后，`1/1`，`H=[U,P,T]`，`seen` 已记下 `c1`。第二次模型调用带回同一 ID，Driver 在派发前返回 `ErrProtocol`，`2/1`，历史不变。零新增读取，不是累计零次。

**D1。** 首次 ID 为 `x`。收到提案时已用完唯一一次模型调用，即使仍有两次工具额度，也不能再把读取结果交给模型。Driver 返回 `ErrBudget`，`1/0`，`H=[U]`。

**D2。** 首次 `x` 派发成功，历史变为 `[U,P(x),T(x)]`。第二次模型看到三条消息，给出 `xxx`。编号未重复，模型也还有次数，但工具额度已用完。Driver 返回 `ErrBudget`，`2/1`，保留第一组，不写入第二个提案。

**E。** 读函数替身已经进入，所以是 `1/1`。这不能证明调用过真实的 `document.Read`。替身返回时上下文已取消，Driver 优先报告 `ErrCancelled`，也能用 `errors.Is` 匹配 `context.Canceled`，不会接纳 `discarded`。`H=[U]` 与 C1 相同，但 C1 的工具次数是零。C、D、E 各失败分支的 `Final` 都为空。

### 理解验收答案

1. **把动词交还给正确的人。** 宿主装配并发起 Run；Driver 保存问题、调用模型；模型提出读取建议；Driver 检查并调用只读函数；函数返回正文；Driver 把提案和结果加入历史，再次调用模型，接纳并返回答案。若图中从模型直接连到读函数，检查谁实际持有 `read`。第二轮看得到问题，因为 Driver 再次发送它。
2. **区分三个时点。** 刚返回时是 `1/1`、`[U]`，正文还在 Driver 手中。通过检查后，第二份请求是 `[U,P,T]` 和独立的 `Tools`，`P.Call.ID` 与 `T.ToolCallID` 都是 `c1`。返回成功才有 `[U,P,T,F]` 和单独的答案字符串。把 `F` 提前塞进请求，等于要求程序预先知道尚未生成的答案。
3. **先看发生过什么，再查原因。** 比较 `ModelAttempts`、`ToolAttempts`，再核对返回错误与对应测试的调用记录。C1 和 E 都只剩用户消息，工具次数却分别为 0 和 1。C1 与 D1 又同为 `1/0`，前者是协议错误，后者是额度不足。只凭次数也不能诊断原因。
4. **把必须满足的要求交给程序。** 甲可单次整理，结论只对给定快照负责。乙用固定工作流先查再答，读取失败便停止。代价是每次都要查，而且查到了也不能保证模型准确转述。丙可用允许直接回答的循环减少不必要的查询，但模型可能选错路径。若数量必须有来源，宿主或 Driver 就要在接受数量答案前验证有对应的有效查询依据，无法确认时拒绝或走必查流程。B 已证明单靠提供工具做不到这一点。库存例是设计迁移，不是 R0 已有功能。
