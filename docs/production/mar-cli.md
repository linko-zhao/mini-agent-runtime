# MAR 单课执行说明

按[主控入口](controller.md)组织独立派工、收件和断点恢复。本页补充 [MAR 领域规则](domain.md)的命令与证据。当前仅接入已有候选、R0 工程交接和隔离交付。明确指定课号也必须是选课器返回的首个合格单元。后续阶段须先接入对应交接及验收原件。

## S1–S5 核证和冻结

使用有完整 Git 历史及最新 `origin/main` 的隔离检出。按[渲染契约](../markdown-render-contract.md)安装散列锁定的 Python 依赖，在同一环境安装 `jsonschema==4.26.0`。S1 核查 `course_map.py check`、`next`、正式目录、`check_handoff.py` 和 Gate A。S1–S3 的实际检查 ID 写入 `authorization/matrix.json`。工程事实核读和技术复跑按[证据路线](../course-v2/pipeline.md#证据路线)执行。

S3 的 `docs/course-v2/l01-candidate/content.md` 标题以 `L01` 和空格开头。顶层列表把开工主线和获准工程 SHA 分别标为 `baseSha` 和 `sourceSha`，值用行内代码。适配器通过渲染器 AST 清点正文、绑定和本地引用。独立记录 `DESIGN.md` 和 `REVIEW.md` 不进入清单，不能从正文引用。缺件、额外未声明的文件、符号链接和版本不符均拒绝。按该课实验范围，另冻结工程提交的 go.mod、cmd、internal、integration、固定来源和 Gate A。逐个比较固定 Git blob 与候选提交对应文件。源有变化时重走内容双审。

| 角色 | 必检 ID 与证据 |
| --- | --- |
| teaching | `knowledge` 目标与知识位置，`visible-flow` 关闭证据后的独立推演，`experiment` 预测与反馈，`transfer` 故障和迁移作答 |
| technical | `fixed-source` 固定源码与链接，`runtime` 调用和接纳，`scenario` 逐步比对，`reproduction` 隔离复跑与反例 |
| content-fix、page-fix | `changes` 问题定位、差异和处置，`regression` 同对象复现与回归 |

## S6 构建

仅构建席从仓库根按[主控循环](controller.md#断点循环)执行 `build --execute`。使用同一 Python 环境、Node、Git、sha256sum 和 cmp。实际命令和日志见本席 `evidence/build.json` 与 `command-*.log`。逐项核对 C01–C06 及 `mar-static`，包括正负例、跳过项、附件及固定源码、两次构建字节、受保护路径和选课检查。原有回归读取归档样例，故构建输入清单也包含只读夹具。STATUS.md 参与选课回归，须在构建前固定。仅生成器和呈现层可在独立授权范围内交 page-fix。控件或锁定发布包需另行处理。

## S7 页面双审

两席各自使用独立的冻结输入、脚本和单文件页面。需 Node 20+、Playwright Core 与匹配的完整 Chromium。以下为 Linux 环境准备示例，`TOOLS` 为获准的仓外工具目录，安装后实测离线执行。

```sh
npm install --prefix "$TOOLS" --no-save playwright-core@1.62.0
export MAR_PLAYWRIGHT_MODULE="$TOOLS/node_modules/playwright-core"
export PLAYWRIGHT_BROWSERS_PATH="$TOOLS/browsers"
"$TOOLS/node_modules/.bin/playwright-core" install --no-shell chromium
export MAR_BROWSER_EXECUTABLE="$(node -p 'require(process.env.MAR_PLAYWRIGHT_MODULE).chromium.executablePath()')"
test -x "$MAR_BROWSER_EXECUTABLE"
```

从本席只读副本根执行。示例中 `TASK` 为运行目录下本席 `tasks/<taskId>` 绝对路径，`FIXED` 为经核对的固定 R0 源码导出目录。须用 `MAR_BROWSER_EXECUTABLE` 指定已准备的兼容 Chromium。使用完整 Git 副本时可省略 `--engineering`，脚本将读取本地固定 blob。

```sh
node scripts/smoke-mar.mjs --html "$TASK/page/preview.html" \
  --source docs/course-v2/l01-candidate/content.md \
  --engineering "$FIXED" --out "$TASK/evidence"
```

脚本以 `file://` 打开预览，检查离线资源、焦点、目录、深链、折叠、局部滚动、源码键盘复制、下载原字节和每组 Scenario 的预测、步进、播放暂停、复位、减少动效和无脚本静态轨迹。新建临时浏览器配置，通过扩展的 `chrome.tabs.setZoom` 设置 200%，回读比例、视口与 DPR。日志和截图写入本席证据目录。完整成功时输出 `browser.json` 引用，至少一个检查须引用它。失败保留原始日志，不覆盖先前证据。

### S7 滚动、图解和工作台

脚本等待字体就绪和图片解码。在 1920×1080、1536×864、1366×768、1280×720、1024×768、390×844、320×900 及原生 200% 下，常速以不超过三分之一屏的步长穿过正文，补测章节、图片和工作台进出视口及阅读位置的边界前后，再整屏快速滚动。两种速度都从页首到底再返回。每次移动在目录处理滚动的同一动画帧采样。另查 1440×900、宽度 480/481、767/768、1199/1200 和 1200 宽时高度 639/640/641 的布局切换。320×900 禁用 JS 验证静态轨迹与折叠。

- `browser.jsonl` 的 `scroll` 按视口保存 `frames`。每帧含方向与速度、滚动位置、目录左边缘、各主栏中心、图像及工作台边界（左、上、右、下）、当前与预期 H2。桌面吸附时目录左边缘极差、各主栏中心相对可用视口中心的偏差均不得超过 1 CSS px。检查目录无重叠、页面无横溢、普通图等比且留在 Reading 内。独立按标题坐标与页尾位置核对唯一高亮。
- 每帧还记录唯一的 `header.lds-page-header > .lds-header-inner` 所在标题栏边界 `header`、定位 `position`、课名 `title` 和渲染可见性 `visible`。课名须与文档标题一致。视口高度大于 640 CSS px 时须保持 sticky，顶边距视口顶部不超过 1 CSS px。高度不超过 640 时须为 static，顶边与滚动距离之和的绝对值不超过 1 CSS px。此时标题栏可以随页面滚出视口，`visible` 只表示课名有布局且未隐藏。
- `header` 日志覆盖上述视口、全部断点、无 JS 和原生 200%。检查页首正文、中段和页尾，再用 Enter 激活真实目录中首个含汉字的 H2 锚点（无汉字时取首项），另从空页打开编码深链。原生 200% 用同页片段导航并复核 DPR，以免整页导航重置单标签缩放。两次落点均记录目标边界 `rect` 和焦点，标题须完整落在视口内且位于标题栏下方，允许 1 CSS px 取整偏差。启用 JS 时目录跳转须聚焦对应标题。逐张核对课名可读性、正文起点、目录焦点及深链落点。
- `cards` 核对可见目录卡片背景、圆角及无下划线。紧凑视口键盘展开和跳转，桌面与紧凑模式复测历史前进、后退和刷新。查看每张图的原位、适屏和原始尺寸截图。检查原图局部键盘滚动，切回适屏后用 Escape 和关闭按钮分别退出。`viewer` 记录焦点是否回到触发按钮和页面位置差，允许偏差 1 CSS px。
- 对每个 Scenario，在已提交并步进后切换 1440 → 320 → 1024 → 1440。检查控件换行、工作台宽度、选项、反馈、状态、步数、说明及快照，记录 `reflow`，随后继续操作并复位。
- 失败时查看日志最后的 `failure location`、`failed`、对应视口最后一帧及 `failure.png`。浏览器启动失败或页面进程崩溃时可能没有截图。每次重跑使用新证据目录。截图和日志须与本席真实页面摘要一并留档。

两席共同核销 `C07 C08 offline width-320 width-390 wide breakpoints zoom-200 keyboard reduced-motion no-js`。功能席另查 `navigation scenario fidelity`，逐链接复核刷新、历史导航、可见正文、讲义、答案和工程语义。视觉席另查 `layout readability states`，实际查看宽屏、窄屏、缩放和交互前后的截图，记录逐图观察、对比度、尺寸、裁剪与焦点。按[提示词](prompts.md)补实测和定位。脚本不签署审查结论。

## S8 独立复算

交付席核对 `scope` 授权、目标及版本，`chain` 独立派工与快照，`gates` 报告、整改、实测及残留，`protected` 正式索引、Runtime、归档、调度与学习状态。仅内容目标明确 S6、S7 未执行。预览须复算页面与交付副本摘要。单元验证不推进发布、阶段验收或学习进度。

在主控收取 S6 成功报告之前准备上述浏览器环境。主控、功能席与视觉席使用相同的显式路径。若使用已安装的 Chrome for Testing，直接把浏览器变量设为该可执行文件的绝对路径。后续状态核查、恢复和交付须保留相同环境，包括 `PLAYWRIGHT_BROWSERS_PATH` 是否设置。

在上述浏览器环境运行 `node tests/test_mar_presentation.mjs --html "$TASK/page/preview.html"`，复测真实预览中的预测控件、工作台状态、长快照阅读和跨折叠历史导航。测试还会在独立临时页面分别模拟滚动时目录横移、普通图超宽、标题栏缺失、失去吸附、透明、滚动时偏移和锚点被遮挡。调用同一滚动检查器，每个负例均须命中对应诊断。负例不写 HTML 文件，不计作正式页面实测。该补充测试需要至少一张可见的普通图、一组工作台和两处含标题的折叠章节。语义判断和实际截图仍交独立席复核。
