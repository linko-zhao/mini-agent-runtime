# L01《模型如何通过工具回答文档问题》· LDS v0.2.0

[打开离线预览](../L01.html) · [运行记录](run.json) · [独立交付报告](reports/delivery.json) · [校验清单](SHA256SUMS)

本次对应 mini-agent-runtime #39，开发分支为 `codex/course-production-s4-s8`。运行 `mar39` 已完成 S8。内容为 Content Ready，构建为 Built，页面为 Verified。交付范围限于预览，未授权正式发布、调度或下一课。学习进度与 Runtime 能力不在本次验收内。

| 核对对象 | 标识 |
| --- | --- |
| main 核证点 | `159ba6fcda64f2e17c89404b90fff258d98acc86` |
| 授权记录 baseline | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 构建提交 | `9450ea05be726216fc1fc23237a8c881001f596c` |
| candidateId | `e2b6f2e17b91550d06b3bc26f41b0961e2f26d92d3105572e7b76b78381f34d2` |
| pageId | `aa16ee6434dc60591cff42a82fec8176b546e02e22c16ac7cc9ee8a254208700` |
| HTML 文件 SHA-256 | `7d90a444af9e8d1222d182da5a24be9d797dab5606c340a0e41a3dfbf7fc75d5` |

## 从旧图到本次交付

[资源升级与回滚](upgrade.md)列出正式发布物、校验值及旧版恢复步骤。[原图测量](figures-before.md)记录旧版横向截断与缺字。旧图以注入页面方式取样，仅供定位。新版将两张图改为较窄的纵向布局，补充逐项文字说明。直接对照[请求历史](screenshots/history.png)与[调用时序](screenshots/run.png)。

[工程独审索引](engineering/README.md)与[工程原件](engineering/engineering.zip)覆盖生产运行前的三次工程审查。首轮发现折叠图计数 P1，整改后复审发现缩放时滚动端点 P1，末审在构建提交上通过。前者区分初始可见与展开后图数，后者按实际滚动位置判断小数端点。两项均属工程准备。正式运行 S4 与 S7 四席 findings 均为空，S5 直接通过，内容整改 0/3，页面整改 0/3。额外工程与归档派工见[补充记录](supplementary.jsonl)。

## 独立任务与原件

报告链接指向逐字节副本。解包后按 `mar39/tasks/<taskId>/` 查对应的 `receipt.json`、`result.json` 或 `review.json`。路径以运行根为起点，候选与构建输入的仓内路径按固定提交核对。S5 决策、预算与断点在 run.json。授权摘录位于 `mar39/authorization/request.txt`。

| 阶段 | 报告 | Agent | 任务目录 | 结论 |
| --- | --- | --- | --- | --- |
| S1 | [preflight](reports/preflight.json) | `/root/preflight` | `preflight` | pass |
| S2 | [research](reports/research.json) | `/root/research` | `research` | pass |
| S2 | [design](reports/design.json) | `/root/design` | `design` | pass |
| S3 | [author](reports/author.json) | `/root/author` | `author` | pass |
| S4 | [teaching](reports/teaching.json) | `/root/teaching` | `teaching-d3fa86c2eb67` | pass |
| S4 | [technical](reports/technical.json) | `/root/technical` | `technical-33cc3c6142d7` | pass |
| S6 | [build](reports/build.json) | `/root/build` | `build-3ac0c0d72995` | pass |
| S7 | [functional](reports/functional.json) | `/root/functional` | `functional-47df4dfcbb18` | pass |
| S7 | [visual](reports/visual.json) | `/root/visual` | `visual-be741b2ac0c9` | pass |
| S8 | [delivery](reports/delivery.json) | `/root/delivery` | `delivery-2031b190b3dd` | pass |

S2 的研究与设计分别见 `research/artifacts/claims.md` 和 `design/artifacts/design.md`。S4 技术细节在技术席的 `evidence/audit.md`。S6 的 `evidence/build.json` 记录命令、返回码与日志摘要，配合 `command-*.log` 和 `recheck.log` 核对重复构建。构建结果报告中的 pageId 反映派工输入，新页面身份以 run.json 的 pages 为准。

## 双席离线实测

功能与视觉席分别用 Chromium 151.0.7922.34 在断网条件通过 file:// 打开同摘要页面。各自的 `evidence/browser.json` 是截图清单与检查摘要，`browser.jsonl` 的 scroll 行保存逐帧几何数据。下表按常速、边界和快速往返采样合计。两席每档的目录左坐标最小值与最大值相同，中心偏差为相对视口中线的绝对最大值。单位为 CSS px。

| 视口 | 功能帧数 | 视觉帧数 | 目录 | 目录左坐标 | 正文中心偏差 |
| --- | ---: | ---: | --- | ---: | ---: |
| 320×406 (200%) | 978 | 978 | 行内 | 16 | 0 |
| 1920×1080  | 570 | 570 | 左侧 | 368 | 0 |
| 1536×864  | 608 | 608 | 左侧 | 176 | 0 |
| 1366×768  | 628 | 628 | 左侧 | 91 | 0 |
| 1024×768  | 632 | 632 | 行内 | 192 | 0 |
| 320×900  | 692 | 692 | 行内 | 16 | 0 |
| 390×844  | 680 | 680 | 行内 | 16 | 0 |
| 1280×720  | 638 | 638 | 左侧 | 48 | 0 |

原生缩放从 640×813、DPR 1 变为 320×406、DPR 2。另测 1440×900、480/481、767/768、1199/1200 和 1200 宽下高度 639/640/641。检查包括键盘与归焦、目录与深链、折叠、图片适屏和原尺寸、源码复制与附件、八组预测及播放复位、减少动效和无脚本静态阅读。功能席 `extra.log` 末尾的 example.invalid 请求为 CSP 阻断负例。

**阅读限制**　视觉席的 `observations.txt` 与 `measurement.log` 给出取样条件。1440 宽正文图宽 560，最小字号折算为 16。320 和 390 宽图内最小字号约 8.23 与 10.23，仅适合总览。细读可打开原始尺寸并在图内滚动，或阅读图后等价说明。长源码与宽表可局部横滚。截图覆盖 Chromium 模拟视口，未据此认定所有真机、其他浏览器或屏幕阅读器均已验证。未实施 LDS #25 工作台独立展开模式。

### 精选截图

以下均直接复制自视觉席 evidence，保留原像素。桌面正文两图来自 1440×1100，放大层与正文分列。

| 直读 PNG | 原件文件名 |
| --- | --- |
| [history](screenshots/history.png) | `v1440-fig0.png` |
| [run](screenshots/run.png) | `v1440-fig1.png` |
| [toc-open](screenshots/toc-open.png) | `v1440-tocA.png` |
| [toc-closed](screenshots/toc-closed.png) | `v1440-tocB.png` |
| [viewer](screenshots/viewer.png) | `1440-image-1-original.png` |
| [prediction](screenshots/prediction.png) | `v1440-init.png` |
| [result](screenshots/result.png) | `v1440-result.png` |
| [phone](screenshots/phone.png) | `v390-fig0.png` |
| [fit](screenshots/fit.png) | `390-image-1-fit.png` |
| [original](screenshots/original.png) | `390-image-0-original.png` |
| [zoom](screenshots/zoom.png) | `zoom-200-image-1-original.png` |
| [cancel](screenshots/cancel.png) | `x320-cancel.png` |
| [handout](screenshots/handout.png) | `mobile-handout.png` |
| [static](screenshots/static.png) | `x321-static.png` |

## 校验和复现

下载 [mar39-records](mar39-records.zip)、[mar39-functional](mar39-functional.zip)、[mar39-visual](mar39-visual.zip)、[mar39-visual-extra](mar39-visual-extra.zip)。四包按相对路径拆分，合计 754 个文件。将四包解到同一空目录，visual-extra 保存视觉席以 v 或 x 起名的补充截图。日志中的绝对路径保留采集现场值。以下从本索引所在目录执行。

```sh
sha256sum -c SHA256SUMS
dest=$(mktemp -d)
for z in mar39-*.zip; do unzip -q "$z" -d "$dest"; done
cmp run.json "$dest/mar39/run.json"
for page in "$dest"/mar39/tasks/*/page/preview.html; do cmp ../L01.html "$page" || exit 1; done
```

复现构建时在完整 Git 仓库的独立检出中切到上表构建提交，保留固定 R0 对象。原环境为 Linux、Python 3.12.14、Node 24.22.3、Playwright 1.62.1。按仓内 `docs/production/mar-cli.md` 准备浏览器及 MAR_PLAYWRIGHT_MODULE、MAR_B| 320×406 (200%) | 978 | 978 | 行内 | 16 | 0 |
| 1920×1080  | 570 | 570 | 左侧 | 368 | 0 |
| 1536×864  | 608 | 608 | 左侧 | 176 | 0 |
| 1366×768  | 628 | 628 | 左侧 | 91 | 0 |
| 1024×768  | 632 | 632 | 行内 | 192 | 0 |
| 320×900  | 692 | 692 | 行内 | 16 | 0 |
| 390×844  | 680 | 680 | 行内 | 16 | 0 |
| 1280×720  | 638 | 638 | 左侧 | 48 | 0 |ER_EXECUTABLE。先准备依赖，再离线验证。输出写入仓外空目录，不覆盖验收原件。

```sh
d=$(mktemp -d)
python3 -m venv "$d/env"
"$d/env/bin/python" -m pip install --require-hashes -r scripts/course_render/requirements.txt
src=docs/course-v2/l01-candidate/content.md
for name in first second; do
  "$d/env/bin/python" scripts/build-course-preview.py --source "$src" --output "$d/$name.html" || exit 1
done
cmp "$d/first.html" "$d/second.html"
echo "7d90a444af9e8d1222d182da5a24be9d797dab5606c340a0e41a3dfbf7fc75d5  $d/first.html" | sha256sum -c -
node scripts/smoke-mar.mjs --html "$d/first.html" --source "$src" --out "$d/browser"
node tests/test_mar_presentation.mjs --html "$d/first.html"
```

这些命令供本地重复验证。正式运行的席位身份与判定以封存回执及报告为准。
