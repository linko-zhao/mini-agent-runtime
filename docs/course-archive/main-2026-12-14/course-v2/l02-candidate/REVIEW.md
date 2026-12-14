# L02 候选与 Issue #32 每日试点验证记录

日期：2026-12-07｜单元：L02「消息角色、CallID 与完整工具组」｜状态：**候选，未发布**｜Issue：[#32](https://github.com/linko-zhao/mini-agent-runtime/issues/32)

## 基线、选择与授权

| 项目 | 事实 |
| --- | --- |
| 开工 main | `3de41d6876dd9ebfcb24757e552f01accb05a300`；`git fetch origin main` 后本地 main 与 `origin/main` 均为此 SHA，工作区干净 |
| 固定工程来源 | R0 Gate A `78be98ad43752c007767bf1e66d4d8bd3e09ab59`；当前 `go.mod`、`cmd`、`internal`、`integration` 与该基线无差异 |
| 候选来源 | #20 评论所列 `439d0c50c3e9b0fd348b89efd01ec09debfd33fe`，只采用 L02 讲义、附件与既有回放资源，不带入 L03–L06 |
| 知识选择 | `python3 docs/course-v2/course_map.py check` 与 `next` 均退出 0；仅 L01 Published，下一单元 L02 为 `ready`，K1、R0、上述 source SHA |
| 制作范围 | `docs/course-v2/l02-candidate`、必要共享课程资源、本记录与 STATUS 索引 |
| 未获授权 | 正式发布、manifest／课程入口更新、Runtime 改动、标签、调度、个人工作区及归档操作 |

候选目录使用 `l02-candidate`，避免被正式课程检查器当作已发布 `l02`；隔离发布预览才映射为 `l02/index.html`。正式 `docs/course-v2/manifest.json`、课程入口、L01、R0 固定源码和历史验收记录不变。

## Engineering → Learning 交接

本单元解释既有 R0 消息协议，不提出新 Runtime 能力，因此无需新增 Go。Engineering 输入采用现有 [R0 交接](../../architecture/engineering/examples/r0-accepted.json) 与 [R0 Gate A](../../architecture/stages/R0-Acceptance.md)，不是新工程验收或新阶段基线。

```sh
python3 docs/architecture/engineering/check_handoff.py check \
  docs/architecture/engineering/examples/r0-accepted.json
```

实际退出 0，输出 `id=R0-minimal-agent`、`status=ready`、`blockers=[]`。Learning 选择器随后给出同一 R0 source SHA；讲义仅使用 R0-X01A、R0-X02，X03 只作为选择器返回的 K1 证据，不在本课扩讲预算。

### 固定源码与真实 Go 场景

在固定 SHA 的 detached worktree 中运行：

```sh
git worktree add --detach /tmp/issue32-r0-fixed \
  78be98ad43752c007767bf1e66d4d8bd3e09ab59
cd /tmp/issue32-r0-fixed
go version
GOPROXY=off go test -count=1 -v ./integration -run 'TestR0X(01A|02)'
```

实际环境为 Linux amd64、Go `1.27.0`，命令退出 0。`TestR0X01A_ReadDocument/actual`、`changed`，`TestR0X02_InvalidProposal` 全部子用例（含 `wrong_tool_result_ID`）及 `TestR0X02_DuplicateID` 均通过。临时 worktree 已移除。

| 课件场景 | 固定 Go 对照 | 课件中的可观察结果 |
| --- | --- | --- |
| R0-X01A | `TestR0X01A_ReadDocument/actual` | user → assistant(c1) → tool(c1) → assistant(final)，Model／Tool 为 2／1，完成 |
| R0-X02 | `TestR0X02_InvalidProposal/wrong_tool_result_ID` | assistant 私填 ToolCallID 在读取前拒绝，1／0，仅 user 被接纳，协议错误 |
| R0-X02 | `TestR0X02_DuplicateID` | 第二个 c1 在读取前拒绝，2／1，仅第一组被接纳，协议错误 |

浏览器回放只展示这些固定条件，不执行 Go、不连接真实模型或工具；跨 Run 身份、持久化和 R1 能力均不属于本课证据。

## 内容与结构审阅

候选沿用 #20 修订后的就近默认折叠源码，并把知识位置收敛为 Learning Plan 的 K1、验证链接改为本课单课记录、移除指向未发布 L03 的链接。四段真实摘录均标注固定 SHA、路径与行号；源码关闭后，可见正文仍解释角色／字段、复制与所有权、执行顺序、尝试与接纳、正常／失败路径及 Run 级去重的取舍和限制。

独立 reviewer 核对固定 R0 源码／测试后确认三个 Scenario ID、测试名、执行顺序、所有权、历史与尝试计数一致，范围保持 L02/K1。审查快照曾指出 `REVIEW.md` 尚不存在；本记录加入后，隔离预览的本地资源与结构复验通过，无其他内容发现。

```sh
python3 scripts/check-course-structure.py
python3 scripts/check-course-structure.py "$preview/docs/course-v2"
python3 docs/course-v2/course_map.py check
python3 docs/course-v2/course_map.py next
```

正式根检查退出 0，只列 `l01/index.html`；隔离预览两次均退出 0，列 `l01/index.html, l02/index.html`。选择器退出 0，正式发布仍只有 L01，下一单元仍为 L02 `ready`。自动结构通过不代替教学质量或用户阅读验收。

## 隔离预览、幂等与失败阻断

在 `mktemp -d /tmp/issue32-workflow.XXXXXX` 的临时目录构造隔离预览：复制当前共享资源和正式 L01，把候选映射到 `l02`，构造仅含 L01/L02 的期望 manifest 与入口，并补入 R0 Gate A 和本课 REVIEW。此 fixture 只用于门禁验证，不是发布结果；退出后临时目录已删除。

| 场景 | 实际执行与断言 | 结果 |
| --- | --- | --- |
| 正例与重跑幂等 | 同一 `build_preview` 连续执行两次；每次运行 `python3 scripts/check-course-structure.py "$preview/docs/course-v2"`，用 `sha256sum` 生成文件清单并以 `cmp` 比较 | 两次检查均退出 0；文件树摘要逐字节相同，无重复目录、入口或 manifest 条目 |
| 证据缺失 | 临时根先通过 `python3 docs/course-v2/course_map.py --root "$missing" check`，再删除其 `docs/architecture/stages/R0-Acceptance.md` 并重跑 | 正例 `status=ok`；删除后退出 1，报 `missing evidence file: ../architecture/stages/R0-Acceptance.md`，不进入 Learning |
| 工程失败 | 在临时 handoff 中把 R0 `scenario` 结果改为 `exitCode=1`，运行 `python3 docs/architecture/engineering/check_handoff.py check "$tmp/engineering-failure.json"` | 退出 1，`status=blocked`，阻断项为 `missing successful result: scenario`；未创建 Learning 输出 |
| 并发 main 变化 | 用真实 `git rev-parse HEAD^` 作为过期 base、`git rev-parse HEAD` 作为当前 main，执行发布前的 SHA 相等断言 | 过期 base `9d65b3095c40548614e024b5450ef466aec49885` 与当前 `3de41d6876dd9ebfcb24757e552f01accb05a300` 不同，按契约停止且未创建输出 |

这些是针对只读检查器和手工发布前断言的隔离故障验证，不声称存在一个已实现的自动发布事务。正式根回读确认 manifest／入口 SHA-256 分别仍为 `76353de9…b26b1`／`d959c7be…89f37`，L01 为 `7279b7c8…a946`；最终提交前再次 fetch 比较 main。

## 浏览器与页面验收

实际服务与浏览器：

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/course-v2
/home/linko/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell \
  --headless --no-sandbox --disable-gpu --remote-debugging-port=9223 \
  --user-data-dir=/tmp/issue32-chromium-9223 about:blank
```

通过 CDP 打开 `http://127.0.0.1:8765/l02-candidate/`，浏览器为 HeadlessChrome `159.0.8154.6`，axe-core `4.14.1`。操作使用真实 select、按钮、键盘、剪贴板和下载事件，没有改写 DOM 来制造通过状态。

| 检查 | 实际结果 |
| --- | --- |
| 桌面与初始状态 | 1440×1100 截图检查通过；四个源码区均默认关闭，工程设计与正文展开，无页面级横向溢出；三个本地 CSS／JS 资源加载成功，无控制台异常、失败请求或 HTTP 4xx/5xx |
| 390px 与真实离线 | 页面加载后设置 `offline=true`；三条回放均完成，离线期间网络请求为 0，无页面级横向溢出 |
| 场景与反馈 | R0-X01A 到第 5／5 步，2／1、完成、历史含 final；两条 R0-X02 分别到第 2／2 与 5／5 步，1／0 与 2／1、协议错误，历史与固定 Go 结果一致 |
| 交互 | 错误预测同时指出终止类别与尝试数偏差；三条正确预测均通过；下一步、上一步、场景切换和重置通过，重置清空预测并隐藏运行区 |
| 键盘与进度 | Enter 可展开源码；学习自评勾选后 reload 保留，随后取消勾选清理测试状态 |
| 复制与附件 | 点击复制后剪贴板与 `#excerpt-1` 的 `textContent` 逐字一致（950 字符）；下载 `r0-source-excerpts.txt` 为 3,722 字节，与本地附件逐字一致 |
| 无 JavaScript | 390px 禁用 JS 并 reload：交互 lab／进度隐藏，三份静态时序和完整正文可读；Enter 可展开源码与静态时序，无横向页面溢出 |
| 导航与未发布隔离 | 无 JS 从候选页进入课程首页及 L01 后均可返回；首页只有一个 L01 单元链接、零个正式 L02 链接，页脚不链接不存在的 L03 |
| 可访问性 | axe 在 390px 初始状态为 0 violations／0 incomplete／41 passes；桌面展开源码与附件后为 0 violations／1 incomplete／42 passes。已人工核对可见标签、键盘焦点和源码滚动；无 JS 状态未运行 axe |

实际读屏未测；桌面 axe 的一个 incomplete 不能由自动工具判定，不据此声称完整 WCAG 认证。

## 最终回归与改动文件

以下命令在最后一次课件／记录修改后执行，均退出 0：

| 命令 | 结果 |
| --- | --- |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 7 个测试通过 |
| `python3 -m unittest docs/architecture/engineering/check_handoff_test.py -v` | 5 个测试通过 |
| `GOPROXY=off go test -count=1 ./...` | 全部 Go 包通过 |
| `GOPROXY=off go test -race -count=1 ./...` | 全部 Go 包通过 |
| `GOPROXY=off go vet ./...` | 无诊断 |
| `GOPROXY=off go build -o /tmp/issue32-runtime ./cmd/runtime` | 真实 CLI 构建通过，临时产物已删除 |
| `test -z "$(gofmt -l cmd internal integration)" && git diff --check` | 无格式或空白错误 |
| 固定基线回读 | 当前 Go 路径与 R0 SHA 无差异；manifest、入口、L01 与 archive 相对开工 HEAD 无差异；`origin/main` 仍为开工 SHA |

最终回归后，隔离预览正例、重跑幂等、缺证据、工程失败和旧 main 基线五项阻断断言又完整重跑一次，结果与上节一致；随后仅补入本节结果记录。

改动文件：

- `STATUS.md`
- `docs/course-v2/assets/course.css`
- `docs/course-v2/assets/scenario-playback.js`
- `docs/course-v2/l02-candidate/index.html`
- `docs/course-v2/l02-candidate/r0-source-excerpts.txt`
- `docs/course-v2/l02-candidate/REVIEW.md`（本记录）

## 阅读状态、未验证项与后续依赖

- **用户阅读验收：未执行。** 本记录不推断读者已经理解或掌握；读者确认前只交候选。
- 候选通过技术门禁也不取得正式发布授权；manifest、入口与 Published 状态保持原样。
- 实体读屏、macOS、Windows 与远端 CI 未测；自动可访问性检查不等于完整 WCAG 认证。
- 后续依赖：用户阅读 L02 候选并完成理解反馈；如需发布，另获独立发布授权后重读最新 main，把候选映射到正式 `l02`，原子更新单元、入口、manifest、STATUS 和发布记录并回读幂等。
- 本试点不处理 L03–L06，不修改历史 L01、R0 Gate A、个人工作区、归档、标签或调度。
