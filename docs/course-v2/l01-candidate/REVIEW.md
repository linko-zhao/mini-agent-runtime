# L01 候选复核｜模型如何通过工具回答文档问题

2026-12-14 · [正文与讲义](content.md) · [教学设计](DESIGN.md) · [绑定](render.json) · [Go 边界观测](golden.json)

**Reviewed（独立 AI 阅读与工程语义复核）**。未获维护者 Content Ready 确认或首课读者确认，未构建课程 HTML、未发布。无 Markdown 交付阻断项。复核只针对以下字节。

- baseSha：`49936e21c767e1a827abc4500a914b7e37751a7a`。远端 main 与本地 `a7184188e641c682aa01e95b50c8560b93e15be3` 只差一份 Markdown 兼容性记录，课程输入、检查器和工程源码无差异。选题与 R0 交接已在前者的隔离副本确认 ready，候选检查在本地执行。
- sourceSha：`78be98ad43752c007767bf1e66d4d8bd3e09ab59`，[R0 Gate A](https://github.com/linko-zhao/mini-agent-runtime/blob/49936e21c767e1a827abc4500a914b7e37751a7a/docs/architecture/stages/R0-Acceptance.md#L7-L54)。R0 / K0、K1、K3 入门，无前置单元。
- `content.md` SHA-256：`a539baead51861f35d541c91ec3b1c5d19e796e42fc687ee25a633eab6b4f31d`。
- 整套输入 SHA-256：`4483c786d2faf87312d0e6fddb3afdfaeaae6448f4d593d7da1ff6aca9c65364`。在候选目录运行 `sha256sum content.md render.json history.svg run.svg actual.json cancel.json changed.json direct.json duplicate.json golden.json model-limit.json other.json tool-limit.json | sha256sum`。设计稿及本记录不参与渲染。

## 本地结果

Linux amd64，CPython 3.13.13，Node.js 26.8.1。系统 Python 缺 Pillow，系统 venv 缺 ensurepip，改用临时 uv venv，按 `scripts/course_render/requirements.txt` 的哈希安装 markdown-it-py 4.0.0、mdurl 0.1.2、Pillow 12.3.0。以下命令在仓库根使用该环境；`d=docs/course-v2/l01-candidate`。

| 检查 | 实际结果 | 退出码 |
| --- | --- | --- |
| `python scripts/check-course-structure.py --render-markdown "$d/content.md"` | Markdown 渲染输入契约通过，含标题、锚点、固定来源、附件与绑定 | 0 |
| `python -m unittest discover -s scripts -p 'test_*.py'` | 25 项通过 | 0 |
| `python scripts/check-course-structure.py` | 正式课程结构通过，尚无发布单元 | 0 |
| `python docs/course-v2/course_map.py check` | `ok`，`publishedUnits: []` | 0 |
| 本地 Python 逐个比对工作台数据与 golden | 8 组、33 个快照；输入集合、反馈正确项索引、历史与尝试字段存在性、末步计数和状态、成功答案及事件数量均吻合 | 0 |

在 `git archive` 导出的固定 R0 独立副本、Go 1.27.4 linux/amd64 下，运行正文中的 `go test -count=1 -v ./integration -run '^TestR0(X01A_ReadDocument|X01B_DirectFinal|X02_InvalidProposal|X02_DuplicateID|X03_CallBudgets|X05_Cancellation|X07_CLI)$'`，七个顶层测试均 PASS，退出 0。`go run ./cmd/runtime 'Agent 安全规范要求什么？'` 退出 0，输出「安全规范要求：发布前必须由人工审核；工具建议不是执行授权。」未重跑完整 race、vet、远端 CI 或其他平台。

附件制作者 Lab 在隔离副本用临时 `TestL01Observe` 包装运行边界采集数据，并非原仓库提供该测试。取消案例有两种触发方式：正文按原 X05 由另一方收到进入通知后取消；观测附件和回放在读函数内同步取消。两者均在读取已开始、Driver 尚未接纳结果时取消，结论仅限这个边界，不据此推断并发调度顺序。回放中的局部接纳时刻由源码推演，不是实测日志。

## 独立复核与修订

- 初读 ReadLesson（独立 AI）：建议限定原文一致的范围、补充必查不保证准确转述的限制。正文已修订。另调整时序图的 Driver 标注和箭头留白，打散练习正确选项位置，移除取消题提前给出的最终历史。
- 终读 L01FinalReading（独立 AI）：仅依据可见解释、讲义、两图和八份题面，能够重建两轮输入与历史，区分 C1/E 同历史不同尝试、C1/D1 同计数不同原因，并完成库存迁移。无阻断；取消触发者的差异按上文保留，不把两种观测说成同一实现。
- 工程复核 L01FixedTrace（独立 AI）：按固定源码、Gate A、测试断言及 golden 逐项核对正文、图解、八组输入与反馈。确认 X01A `2/1`、X01B `1/0`，X02 和 X03 各有 `1/0` 与 `2/1` 两组，X05 `1/1` 且只留用户消息。调用方向、历史接纳点及证据等级无阻断发现。
- 图解使用 librsvg 与 Cairo 渲染独立 SVG 校样，核对中文、箭头和文字布局。CDP 连接超时，未验证浏览器中的显示与操作。没有生成课程页面，未做离线、缩放、键盘、无脚本、读屏或实际播放与复位验收。工作台只交付可绑定的数据和静态替代，不把 Markdown 检查视为浏览器验收。
