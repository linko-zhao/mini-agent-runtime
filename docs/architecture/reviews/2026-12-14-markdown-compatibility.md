# Markdown 公共输入互验 · 2026-12-14

> **验证范围**　本记录对应本地分支 `fix/markdown-compatibility` 的 MAR `762045b4545c4206d63705ff979e78198d72acb1` 和 MBI `309cdbace755701f63910a7f1a1288d5b75fd65f48ac3bb939da1dac02007a83`。本次仅提交验收记录。下文的共同夹具、修正及复验命令均针对上述本地修订，不能据此认定远端 main 已包含这些修正。

关联 [MAR #37](https://github.com/linko-zhao/mini-agent-runtime/issues/37) 与 [MBI #21](https://github.com/linko-zhao/modern-backend-infrastructure/issues/21)。分别依据两仓的 `docs/markdown-render-contract.md`，只用合成输入。下表列出已核对的远端 main 基线和在其上应用本轮修正后的结果。

| 仓库 | main | 本地回归 | 同一输入两次输出的 SHA-256 |
| --- | --- | --- | --- |
| MAR | `a7184188e641c682aa01e95b50c8560b93e15be3` | unittest 26/26，结构和课程图通过，Published 为空 | `e927913aec1135e100cc518ff3f8453de3a404a6d2f5343d4de5e0dda89cfd94` |
| MBI | `d96b8c8ee7112507303cab9099b15f5e96cf3ff6eb0f629a16c55c2880a44c77` | npm test 通过，Markdown 40/40，模板、索引与 Token 检查通过，0/96，归档核对 234 个文件 | `3992e784e1cc52dc4113b412fe3eb251203bac3fb7cd179ece3cd512f735fc91` |

## 可复核输入

MAR 的 `scripts/fixtures/markdown-render/common/` 与 MBI 的 `samples/markdown-contract/common/` 独立保存同一组文件。本轮逐文件比较一致。正文、SVG 和 15 条负例分别为 `content.md`、`flow.svg`、`invalid.json`。正文 SHA-256 为 `5435db9b7a9e45c93cbccddf997236335f97d2b2dcefad5bbf2303d4ceb94689`。两仓按语义断言，各自离线构建，无跨仓读取。

两个测试都用 contract 1.0，handout 指向 `#讲义`，answers 指向 `#参考答案`，wide-figure 用 `./flow.svg#flow` 匹配 `flow.svg#%66low`。最后追加可见的“模拟与来源”节，为 source 和 workbench 分别提供真实可核对的固定源码和合成回放输入。

- MAR 用 `workspace/` 的正文、绑定与 Scenario，`mar.scenario` 保留预测反馈和静态快照。源码取自本地 Git `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的 go.mod 第 1–3 行。
- MBI 在临时副本复用 Source v1、sources、review 和原夹具的两项领域绑定，调整标题、图路径与章节选择器。保留 `mbi.order-replay` 的 L1 订单模拟。临时目录用已登记摘要校验 SQL，另用 git show 与 cmp 确认附件等于 `9e5692c6cf67695a71115ffe88a7e7481df6e1641d814300cd330ef44264bbe5` 的 labs/week-01/schema.sql，展示第 2–10 行。

## 基线差异与修正

| 原始 CLI 实测 | 本轮处理 |
| --- | --- |
| 只写 pseudocode 时 MAR 拒绝，MBI 默认 text | MAR 对四个已知角色补默认语言，缺失或未知角色仍拒绝 |
| Setext 标题含软换行时 MBI 拒绝，MAR 按空格处理 | MBI 接受软换行，按显示文本取锚点 |
| MBI 接受 `<x> command`、重复 contract 键和空名绑定字段，MAR 拒绝 | MBI 校验语言字符、render.json 的同对象重复键（含转义等价键）和空名字段 |
| MAR 接受折叠节内的宽图、工作台以及带用户名密码的外链，MBI 拒绝 | MAR 按可见正文规则限制宽图和工作台，并拒绝含凭据外链 |

## C01–C06 实测

| 门禁 | MAR 与 MBI 结果 |
| --- | --- |
| C01 | 通过。单 H1，目录依次为 重复_标题、重复_标题-1、重复_标题-2、多行-标题、模拟与来源。讲义与答案不进目录。编码的 H3 链接可解析，格式化 H4 得到 `écho--a_b-ⅲ`，空 ID 和最终碰撞报错。 |
| C02 | 通过。列表、引用、表格、图、代码空白与核心说明保留。command、signature、run-data 可见，pseudocode 默认折叠。 |
| C03 | 通过。source、pseudocode、handout、answers 初始关闭，讲义和答案正文各一份。启用脚本点击讲义子标题和答案链接后可见，禁用脚本时可手动展开。浏览器加载方式见下文。 |
| C04 | 通过。内嵌 SVG 可解码、源码范围与模拟数据可读，工作台及静态替代保留。候选目录、声明路径、文件类型和证据校验仍按各仓契约。 |
| C05 | 两仓共同负例各 15/15 非零退出，有文件诊断且原有效 HTML 字节不变。另测绑定字段、重复或歧义目标、编码章节选择器、未知 kind/adapter、折叠宽资源、符号链接逃逸、主动 SVG、坏 vendor 摘要等。MAR 原有部分拒绝测试用哨兵字节检查不覆盖。 |
| C06 | 通过。每仓重复构建两次字节一致。检查 Git 变更范围，归档、正式清单、索引、历史 HTML 和自动化均未修改。 |

## 复验命令与边界

Python 3.12.14，Node.js 24.22.3。MAR 锁位于 `scripts/course_render/vendor/vendor-lock.json`，MBI 锁位于 `vendor/lds/vendor-lock.json`。两份 LDS 0.1.0 ZIP 的 SHA-256 均为 `3e724e782c93faa0575ed8d1bdb22e01ad6c8f836cc9193019b22f1c4977923a`。按本仓契约安装依赖后在各自根目录运行。回归在临时目录组装输入并调用正式 CLI。

- MAR 运行 `/tmp/mar/bin/python -m unittest discover -s scripts -p 'test_*.py'`、`/tmp/mar/bin/python scripts/check-course-structure.py`、`/tmp/mar/bin/python docs/course-v2/course_map.py check`。另以 `scripts/check-course-structure.py --render-markdown <合成目录>/content.md` 核对组装输入。
- MBI 运行 `npm test`，其中 `node --test scripts/test-markdown.mjs` 的 Common C01–C06 子测试对应本组输入。

断网 Chromium 156.0.8078.79 的 file:// 导航被环境策略拒绝（ERR_BLOCKED_BY_ADMINISTRATOR）。改用 Playwright set_content 载入原 HTML，分别开关 JS，核对目录、图片解码、代码可见性、折叠初态及两条展开路径。未验证真实 file://、多视口、200% 缩放、键盘、目录跟踪、全套工作台操作或减少动效，C07 未完整执行。未做 C08 阅读与专业验收、MAR Gate B、MBI T01–T14/D 全套或 L2/L3 工程复现。未创建真实课程、发布或关闭议题。
