# L01 紧凑目录快速后退的历史复现

本目录只保存原始未改页面的历史缺陷证据。正式 P1 记录位于 mar39 任务 `functional-0692efd47b51` 和 `visual-62312c09e8f1`。这里不作正式验收判定。

前三个文件取自同级目录 `../diagnosis/`，日志取自 `../regression/frozen.log`。可在本目录执行 `sha256sum -c SHA256SUMS` 核对四份原件的副本。

| 文件 | 观察内容 |
|---|---|
| [390-early3.json](390-early3.json) | 390 × 844，末节定位时 scrollY 为 21714，后退采样时为 1050，末节顶部距视口顶端 20745 px |
| [320-early2.json](320-early2.json) | 320 × 900，末节定位时 scrollY 为 24446，后退采样时为 1194，末节顶部距视口顶端 23333 px |
| [pop.cjs](pop.cjs) | 离线 Chromium 键盘探针，捕获浏览器事件并在调用原生 scrollIntoView 前记录目标 |
| [frozen.log](frozen.log) | 独立回归运行记录。第 1–79 行为两组后退与前进采样，第 373–406 行为两项后退失败。中间的 rejected 是其他负例 |

## 轨迹读法与时序

每行依次为页面相对时间（毫秒）、事件或采样标记、scrollY、已解码的 URL 片段、焦点元素 ID 或标签、目录展开状态、当前目录项的编码片段、末节标题相对视口的顶部坐标（取整）。last 和 back 是探针标记。

1. 用 Enter 选择末节「来源与附件」。两次 last 采样均显示标题位于 81 px，焦点、URL 与目录当前项一致。
2. 重新聚焦目录摘要时页面回到顶部。展开目录，激活首节「一句话需要什么证据」。首节的 popstate 触发探针预设的一次性 history.back()。390 和 320 两组中，首节 popstate 分别在 402 和 365 ms，后退 popstate 在 408 和 371 ms。
3. URL 和焦点均回到末节，末节顶部再次到达 81 px。随后在 413 和 374 ms 记录到针对**首节**的 scrollIntoView 调用。接下来的 toggle、两次 hashchange 和 scroll 均显示末节已移到视口下方。
4. back 采样时目录关闭，URL 和焦点仍指向末节，目录当前项却为首节。日志中的 heading obscured 在此体现为目标远低于视口，页头自身仍可见。

## 复现方法与边界

在可写临时目录使用探针副本。将 MAR_PLAYWRIGHT_MODULE 设为可加载的 Playwright 模块路径，MAR_BROWSER_EXECUTABLE 指向 Chromium，传入保留相对资源的原始 L01 HTML 绝对路径。

```sh
SKIP=1 node pop.cjs /absolute/path/to/L01.html
```

每个宽度运行 8 次，输出到脚本旁新建的 rerun-* 目录。SKIP 跳过预滚动，early 后缀数字从 0 起算。探针在激活首节后等待 160 ms 再采样。时序受调度影响，文件编号不代表固定复现轮次。探针主动触发后退，未测量手动操作发生率。

独立回归测试见仓库 tests/test_mar_presentation.mjs 的 compactHistory。每个宽度最多尝试 40 次，仅以 back → frame → hashchange 顺序确认覆盖，每次落点等三帧再核对目标可见性、片段、目录关闭与唯一当前项，末节和后退还检查焦点。frozen.log 记录 Chromium 151.0.7922.34 在 390 第 2 次、320 第 1 次捕获该顺序，两次后退目标均在视口外。前进采样首节可见，允许焦点未转移。JSON 探针未独立记录帧标记，两类证据来自不同运行。未据此推断其他浏览器、视口或当前版本表现。
