# Issue #31 · 课程质量回归门禁与可重复检查验证记录

日期：2026-12-07｜类型：教学质量门禁、结构检查与 L01 复验，不是新课发布或阶段 Gate A/B｜Issue：[#31](https://github.com/linko-zhao/mini-agent-runtime/issues/31)

## 基线、范围与结论

| 项目 | 事实 |
| --- | --- |
| 开工 main | `ee864792591bacd5ba3fc03b3556ba940a7ead2d`；`git fetch origin main` 后 `origin/main=aecb602fa768b43aefa56b147d738ab00be69ec7`，本地 main 已含 #29/#30 的四个前序提交 |
| 固定 R0 Gate A | `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，源码与 L01 正式发布物未改 |
| 候选来源 | #20 评论所列提交 `439d0c50c3e9b0fd348b89efd01ec09debfd33fe`；远端没有同名分支头，但按完整 SHA 获取成功 |
| 本次范围 | 教学规范、生成/发布质量入口、课程检查器与 CLI 测试、现有 CI、L01 复验、L02–L06 候选隔离盘点 |
| 非范围 | 修改 Runtime、合并/发布候选课、批量修订课件、个人工作区、历史归档、调度、标签 |
| 结论 | L01 正例和隔离反例通过；候选六课通过隔离结构/固定源码复核及独立正文审阅；L01 浏览器与真实 Go 场景通过。自动检查不代替人工教学质量，候选仍为未发布 |

检查器复用候选提交中的 HTML 结构检查思路，补上本地资源、固定 SHA 链接和固定 Git 源码逐行核对。公共测试缝为 `python3 scripts/check-course-structure.py [course_root]` CLI，经用户确认；测试只通过真实退出码和诊断观察行为。

## 自动检查与真实红绿记录

| 命令 / 场景 | 实际结果 |
| --- | --- |
| 实现前 `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 按预期失败：6 个测试、当时 13 个断言场景均因 CLI 不存在而失败 |
| 固定源码篡改测试加入后，单跑 `-k unverifiable` | 按预期红：摘录函数被改名而固定链接不变时退出 0；实现 Git 原文比对后同一测试退出 0 |
| 最终 `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 退出 0，7 个测试通过；含 L01／短签名正例与 14 个反例子场景：默认展开、远离讲解、未分类实现、可见伪代码、缺行号、浮动／错误源码链接、篡改摘录、超出 EOF、缺失／远程资源、导航／目录／重复链接 |
| `python3 scripts/check-course-structure.py` | 退出 0：`Course structure passed: l01/index.html`；七份 HTML 摘录与固定 SHA 原文一致 |
| `python3 docs/course-v2/course_map.py check` | 退出 0：`status=ok`、15 个知识主题、仅 L01 Published、R0 SHA 可解析，下一单元 L02 为 `ready`；未据此发布 |
| `GOPROXY=off go test -count=1 ./...` | 退出 0，全部 Go 包通过；可用工具链为 Go 1.27.0 |
| `GOPROXY=off go test -race -count=1 ./...` | 退出 0，全部 Go 包通过 |
| `GOPROXY=off go vet ./...` | 退出 0，无诊断 |
| `test -z "$(gofmt -l cmd internal integration)" && git diff --check` | 退出 0 |

`GOTOOLCHAIN=local GOPROXY=off go test ...` 在本机按预期不能运行：local 工具链为 Go 1.25.5，而 `go.mod` 要求 1.27.0。去掉 `GOTOOLCHAIN=local` 后使用已有 Go 1.27.0，未下载新工具链；CI 仍固定 Go 1.27.4，远端 CI 未在本记录中冒充已运行。

## L02–L06 候选隔离盘点与逐课审阅

在临时目录执行 `git archive 439d0c50c3e9b0fd348b89efd01ec09debfd33fe docs/course-v2 docs/architecture/stages/R0-Acceptance.md | tar -x -C "$tmp"`，用 Python 仅在临时 manifest 构造 L01–L06 的期望条目，再运行 `python3 scripts/check-course-structure.py "$tmp/docs/course-v2"`。第一次只导出 `docs/course-v2` 时，五课均真实报缺 `../../architecture/stages/R0-Acceptance.md`；补导出该本地资源后退出 0，六课全部通过。临时目录已删除，正式 manifest、入口和候选文件未改。

独立 reviewer 以关闭源码／伪代码的正文审阅五课；下表的迁移题是正文推演，不是新增 Go 或浏览器场景。候选记录中的 Chromium／Playwright 结果仅作历史来源，不冒充本轮独立浏览器复验。

| 单元 | 来源与本轮结构／源码复验 | 独立可见正文审阅与迁移推演 | 边界 |
| --- | --- | --- | --- |
| L01 | 当前正式发布物；新 CLI、Chromium／WebKit、Go 复验通过 | 基准通过。关闭五个源码区仍能复述包职责、类型所有权、Run 分支和接纳时机；可推演工具已启动但结果无效时为 1／1、历史仅 user、Final 未赋值 | 不重写正式课件，实体读屏未测 |
| L02 | 候选 `439d0c5`；`#roles/#ownership/#match`，固定摘录通过 | 通过。新 `c2` 重读同文档时形成两组独立关联，第三次请求发出前为 3／2 | 跨 Run 身份／追踪未定义；迁移题未执行 |
| L03 | 候选 `439d0c5`；`#wiring/#direct/#loop/#proof`，固定摘录通过 | 通过。Read 依赖错误可推得 1／1、仅 user、无第二次 Generate，保留工具错误原因且 CLI 退出 1 | 仅 R0 固定同步依赖，不声称真实 Provider |
| L04 | 候选 `439d0c5`；`#limits/#preflight/#after-read/#threshold`，固定摘录通过 | 通过。能区分读取前 1／0 与读取后候选组未接纳的 1／1，并解释取消、额度和所有权 | 不合作且不返回的同步依赖不能被超时强制停止 |
| L05 | 候选 `439d0c5`；`#fixture/#failure/#scope`，固定摘录通过 | 通过。能用读取 ID、第二轮回执和 final 区分未读取、结果未传递及模型忽略新正文 | 回放不是 Runtime；Provider 网络／限流／答案质量未覆盖 |
| L06 | 候选 `439d0c5`；`#compose/#reconstruct/#fault/#next-stage`，固定摘录通过 | 通过。能比较模型前取消 0／0 与工具内取消 1／1，且把 Executor／Registry 保持为 R1 规划 | R0 无持久化／恢复；R1 行为不是已验收实现 |

## L01 关闭源码后的正文审阅

本轮实际以所有 `details.source-evidence` 初始关闭的页面和正文复核：模块依赖、Driver／Limits／Result／Request／Response／Message／Call 的字段关系与所有权、Run 初始化／模型调用／校验／工具派发／成组接纳／终止均在可见正文。失败段明确区分已尝试计数与已接纳历史，设计比较说明控制权、可预测性及当前固定工具限制。独立理解检查覆盖无效正文后的 1／1 与仅 user 历史，不以展开源码补全论证。

## 浏览器、附件与 Scenario 对照

实际服务：`python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/course-v2`。使用缓存的 Chrome for Testing `159.0.8154.6` 通过 CDP 驱动；omp 首次尝试下载 Chromium 遇到 `ECONNRESET`，随后复用现有可执行文件，没有修改课件规避检查。

| 检查 | 真实结果 |
| --- | --- |
| Chromium 1440×1100 | 五个源码区初始关闭，无重复 ID、控制台错误或页面级横向溢出；`aria-live=polite` |
| Chromium 390×844 + 真实离线 | 加载后设置 offline，A–D 四条回放全部完成，模型／工具为 2／1、1／0、1／0、1／0，历史为 4、2、1、1；期间网络请求为 0，页面无横向溢出 |
| 交互与反馈 | 桌面 WebKit 对 A–D 分别核对 Scenario ID、计数、历史与最终 protocol／budget／final payload；错误预测指出四项偏差，正确预测反馈通过，下一步／回退／重置正常 |
| 键盘与复制 | WebKit 以 Enter 展开／关闭源码；复制 `run` 摘录后剪贴板与 DOM `textContent` 逐字一致 |
| 附件 | WebKit 下载 `r0-source-excerpts.txt` 完成，10,489 字节，与本地附件逐字一致；固定来源的历史逐字核对见 L01 原审查 |
| 无 JavaScript | Chromium 390px 禁用 JS 并 reload：交互 lab 保持隐藏，`noscript` 指引和工程设计可见；键盘展开静态时序与源码的 `open=true` 断言通过，课程首页及返回导航通过，无页面横向溢出 |
| 可访问性 | axe-core 4.14.1 在 Chromium 和 WebKit 的桌面／390px JS-enabled 页面均为 0 violations、49 passes、2 incomplete；表单控件均有可见标签。禁用页面 JS 后 axe 注入超时，因此不声称无 JS 状态通过 axe |
| 首页／manifest | 无 JS 首页仅一个 L01 链接；新结构 CLI 检查 manifest、实际目录与入口一致 |

### 可复跑浏览器调用

以下是本轮实际使用的终端命令和 omp Eval 浏览器接口；`chrome2` 为 Chromium tab，`tab` 为 WebKit tab。选择器、四条输入及期望结果即上表和 L01 页面中的 A–D，不以静态 DOM 改写代替页面操作。

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/course-v2
/home/linko/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell \
  --headless --no-sandbox --disable-gpu --remote-debugging-port=9223 \
  --user-data-dir=/tmp/course-quality-chromium-9223 about:blank
```

```js
const chrome2 = await browser.open({
  name: "course-chromium-cdp", url: "http://127.0.0.1:8765/l01/",
  app: "http://127.0.0.1:9223",
  viewport: { width: 1440, height: 1100 }, persist: true,
});
const tab = await browser.open({
  name: "course-quality", url: "http://127.0.0.1:8765/l01/",
  app: "webkit", viewport: { width: 1440, height: 1100 }, persist: true,
});

// 390px 与 Chromium 网络离线；对 a/b/c/d 重复 select、start、finish、reset。
await chrome2.emulate({ viewport: { width: 390, height: 844 }, offline: true });
await chrome2.clearRequests();
await chrome2.select("#scenario", "a");
await chrome2.select("#guess-model", "2");
await chrome2.select("#guess-tool", "1");
await chrome2.select("#guess-history", "4");
await chrome2.select("#guess-end", "final");
await chrome2.click("#start");
await chrome2.click("#finish");
await chrome2.click("#reset");
await chrome2.requests({ limit: 100 });
await chrome2.a11y(); // axe-core 4.14.1；桌面与 390px 分别调用。

// 真正禁用页面 JavaScript 后重新加载，再以键盘操作原生 details。
await chrome2.emulate({ offline: false });
await chrome2.run(async ({ page }) => { await page.setJavaScriptEnabled(false); });
await chrome2.reload();
await chrome2.focus("#trace-a summary");
await chrome2.press("Enter");
await chrome2.focus("details.source-evidence summary");
await chrome2.press("Enter");
await chrome2.click('footer a[href="../index.html"]');
await chrome2.back();

// WebKit 键盘、复制、附件及逐字断言。
await tab.focus("details.source-evidence summary");
await tab.press("Enter");
await tab.click('[data-copy="cli-code"]');
await tab.clipboardRead();
await tab.click("#engineering-materials summary");
const download = await tab.run(async ({ tab }) => {
  const pending = tab.waitForDownload();
  await tab.click("a[download]");
  return await pending;
});
```

下载完成后用 `Bun.file(download.path).text()` 与 `Bun.file("docs/course-v2/l01/r0-source-excerpts.txt").text()` 比较；复制用 DOM `textContent` 与 `clipboardRead().text` 比较。无 JS 的 axe 超时发生在上述导航和键盘断言全部完成之后，已单列为限制。

真实 Go 对照命令 `GOPROXY=off go test -count=1 -v ./integration -run 'TestR0X(01A|01B|02|03)'` 退出 0。浏览器 A／B／C／D 的 ID、计数、历史、final／protocol／budget 与这些测试及固定验收记录一致。模拟的固定参数和中间快照仍只是教学回放，未扩展为取消、字节限制或真实 Provider 证据。

## 双轴审查与修正

固定点为开工 SHA `ee864792591bacd5ba3fc03b3556ba940a7ead2d`，实现提交为 `9d65b3095c40548614e024b5450ef466aec49885`，比较命令为 `git diff ee864792591bacd5ba3fc03b3556ba940a7ead2d...9d65b3095c40548614e024b5450ef466aec49885`。

- **Standards：0 个硬性违例。** 唯一 judgement call 是测试重复 `TemporaryDirectory/copytree`  fixture 设置；它保持各 CLI 反例直观隔离，未为此新增抽象，不影响通过。
- **Spec：2 个 P2，均已修正。** 一是 `fixed_source_lines` 未拒绝 `end > len(lines)`，可能把超 EOF 范围静默截断；新增 `test_rejects_source_range_beyond_eof`，先复现退出 0，再增加边界检查后通过。二是记录缺少可复跑浏览器调用；已补实际 CDP、WebKit、离线、无 JS、复制、下载和 axe 接口。未发现 scope creep。

## Gap、未验证项与后续依赖

- L02–L06 本轮完成隔离结构、固定源码与独立正文复核，没有独立重跑其浏览器、附件或全部 Go 回放；历史候选记录保留原结论。任何发布仍须按 Pipeline 重跑受影响门禁并取得独立制作／发布授权。
- 实体读屏、macOS、Windows、远端 CI 未测；axe 的 2 个 incomplete 需要人工判断，自动结果不等于完整 WCAG 认证。无 JS 状态未运行 axe。
- 检查器验证 HTML 源码摘录与固定 Git 原文，附件下载验证浏览器所得与本地附件一致；附件与固定源码的逐字对照沿用 L01／候选既有审查，未新增通用附件解析器。
- 没有合并、发布或删除候选，没有修改 R0 canonical Runtime、L01、manifest、课程入口、个人工作区、归档、标签或调度。后续依赖是 L02 各自的制作／发布授权及发布前复验。

## 改动文件

- `scripts/check-course-structure.py`
- `scripts/test_course_structure.py`
- `.github/workflows/r0.yml`
- `TEACHING-GUIDE.md`
- `docs/course-v2/pipeline.md`
- `docs/course-v2/generation-prompt.md`
- `STATUS.md`
- `docs/architecture/reviews/2026-12-07-issue-31-course-quality-gate.md`（本记录）
