# L01 教学样板 · 实施与验收记录

2026-12-05（北京时间）。技术检查通过，用户已确认样板可作为后续推进基准。[Issue #18](https://github.com/linko-zhao/mini-agent-runtime/issues/18)

样板入口为 [index.html](index.html)。HTML、CSS、JS 和源码附件应放在同一目录。浏览器允许本地文件访问时可直接打开。也可在该目录运行 `python3 -m http.server 8765 --bind 127.0.0.1`，访问 `http://127.0.0.1:8765/`。完成主讲义、回放、核心源码阅读和下载都只需这些本地资源。

## 样板改进

| 问题 | 本次改动 |
| --- | --- |
| 会跟读正常路径，却难以推导设计 | 用同一问答比较单次调用、固定工作流和 Runtime。补上控制权、历史接纳、适用条件与失败边界，并用课程计划的 K ID 标明当前范围和后续依赖。 |
| 读代码片段会中断推理 | 正文先讲 Go 包依赖、类型所有权、方法分支和运行数据变化。七份固定基线摘录、伪代码和验证材料就近折叠，`Driver.Run` 保持一份完整实现。 |
| 回放只展示预设文本，选项透露答案 | 以配置 A–D 及可调整的额度、工具名称、fixture 作为输入。先提交四项预测，再观察计算生成的快照、方向和数据。错误反馈指出预测差异及停止规则。 |
| 概念验收与工程实践混在一起 | 加入隔离练习、故障推演与方案迁移题，知识掌握和工作区复现分别记录。 |
| 桌面目录与正文距离过大，移动端目录抢占首屏 | 将桌面列间距控制在 32–48px。窄屏先展示标题和目标，目录默认折叠。滚动高亮和深链接共用章节锚点。 |

教学深度、源码分层、实验契约、理解验收和 AI 生成审阅按 [TEACHING-GUIDE.md](../../../TEACHING-GUIDE.md) 执行。页面行为按 [DESIGN.md](../../../DESIGN.md) 验收。

## 知识与源码映射

固定 Gate A SHA 为 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。页面的七份源码摘录以及本地下载逐字核对该提交。[R0 验收记录](../../architecture/stages/R0-Acceptance.md)

| 核心知识 | 固定基线证据 |
| --- | --- |
| 依赖组装与控制权交接 | `cmd/runtime/main.go` L27–29 的 `run` 注入模型和只读函数，再调用 `Driver.Run` |
| 调用与执行边界 | `internal/model/model.go` L44–58 的 Request、Response、Model 契约。Driver L72–94 复制请求、调用 Generate、检查错误并验证响应 |
| 动作授权与停止规则 | `internal/runtime/protocol.go` L66–83 的响应形态与工具名检查。Driver L104–119 的参数、预算、上下文及计数。 `internal/document/document.go` L16–24 实施固定读取 |
| 完整消息组与第二轮 | Driver L126–140 在检查工具内容和下一请求后接纳整个消息组。 `internal/model/scripted.go` L32–39 按调用 ID 将工具结果转成最终回答 |
| Final 终止 | Driver L95–102 保存已接纳的 assistant 与 Final 并结束。同一 Generate 调用点可用于首轮或第二轮 |

## 模拟与 Go 一致性

| 配置 / 证据 | 输入 | 模型 / 工具 | 已接纳历史 | 停止原因 |
| --- | --- | --- | --- | --- |
| A · R0-X01A | `read_document`、`security-policy`、额度 4 | 2 / 1 | user、assistant 提案、tool 结果、assistant final | 正文进入第二轮，返回基于正文的 final |
| B · R0-X01B | 首轮合法 final | 1 / 0 | user、assistant final | 立即接纳 final |
| C · R0-X02 | `other`、同文档 ID、额度 4 | 1 / 0 | user | `protocol`，工具未启动 |
| D · R0-X03 | `read_document`、同文档 ID、额度 1 | 1 / 0 | user | `budget`，首次模型调用耗尽额度 |

在固定 SHA 的临时隔离副本使用 Go 1.27.4 重跑 `GOTOOLCHAIN=local GOPROXY=off go test -count=1 -v ./integration -run 'TestR0X(01A|01B|02|03)'`，退出 0。另在同一副本运行验证探针，用真实 Driver 穷举首轮响应类型、已知或未知工具、模型额度 1–4、两份测试 fixture 的 32 个组合。浏览器模拟逐项比对 Go 的模型和工具尝试计数、完整角色/参数/内容/ID 历史、停止类型、最终回答以及第二轮 Request（含工具定义），全部一致。UI 中直接 final 时工具配置不适用。

实际浏览器检查还断言：读取开始时计数已为 1、历史只有 user。工具结果返回时仍是候选值。第二次 Generate 发出时，历史变为完整三条消息。回退只改变快照。模拟固定有效文档参数和工具额度，其余取消、字节超限、读失败等行为由讲义解释。

本次章节调整后在同一固定源码基线重跑 R0-X01A/B、X02–X06，并复查读取尝试、结果接纳和隔离行为，测试退出 0。实验逻辑沿用原实现。

两项实践已在隔离副本实跑。替换正文后 CLI 回答「安全规范要求：仅允许从受控环境发布。」。将模型额度设为 1 后，CLI 输出 `budget: tool call requires tool budget and a remaining model call`，退出 1。

## 浏览器验收

| 检查 | 结果 |
| --- | --- |
| 1440×1100 桌面、390×844 手机 | Chromium 154 / Playwright。验证目录滚动高亮、键盘跳转、Hash 和浏览器历史长度、手机目录折叠、局部图表及代码滚动、四条轨迹、输入修改、正确及错误反馈、下一步/上一步/运行到结束/重置、画布与历史同步、学习记录恢复。两种尺寸均无页面级溢出或控制台错误。 |
| 360×800、768×1024 | 抽查首屏排版及页面宽度，无页面级溢出。 |
| 工程设计、源码及附件 | 桌面和 390px 下五个源码区默认折叠。包依赖图、类型讲解、方法主线和数据变化表可直接阅读。键盘展开源码后，剪贴板读回与摘录逐字一致，附件下载与本地文件字节一致。模拟 Clipboard API 被禁用后，原生复制回退仍能逐字读回。 |
| 无 JavaScript | 390px 下工程设计正文默认可读，源码折叠区和四条静态时序均可用键盘打开。 |
| 离线 | 从解压后的 ZIP 启动仅回环地址的静态服务。浏览器记录只含本机请求，HTML/CSS/JS 与附件实际加载。切换浏览器为离线后，输入修改和回放仍正常。当前受管 Chromium 直接打开 `file://` 返回 `ERR_BLOCKED_BY_ADMINISTRATOR`。 |
| 可访问性 | 1440px、390px 的初始、protocol 与 budget 状态通过 axe-core 4.11.1 的 WCAG 2/2.1 A/AA 自动检查。键盘焦点、状态播报文本及阻断存储反馈实测，实体读屏设备播报未单独验证。 |

## 读者确认与发布边界

2026-12-05（北京时间），用户在 Codex 对话中确认「可以以此L01教学样板继续推进」。本次确认覆盖工程设计讲解、就近折叠源码的版本（`f549fadb5252cbeacec3b8460e0b70cdbe183ee9`）。正式首发与课程发布进度由 #19 在取得独立授权后处理。[Issue #19](https://github.com/linko-zhao/mini-agent-runtime/issues/19)
