# L01 隔离预览索引

[通用 LDS 常驻标题栏接续预览](header/README.md)的验收结果以 `header/run.json` 为准。下方的 `run.json` 和 `v020/run.json` 分属两次历史运行。

#39 的 LDS v0.2.0 原件见[固定版验收索引](https://github.com/linko-zhao/mini-agent-runtime/blob/56570d45fceda180505244b9879dc6a68248202e/docs/acceptance/L01/v020/README.md)。两版历史预览共用同一文件名，复验时请按各自提交取回页面。[恢复并校验 #39 原页](header/README.md#复验原预览)。

---

> **历史记录 · LDS v0.1.0**
> 以下内容记录运行 `mar-20261214`。旧版结论仅适用于旧页面。
>
> 查验旧版请从固定提交 `65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1` 取回 [L01.html](https://github.com/linko-zhao/mini-agent-runtime/blob/65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1/docs/acceptance/L01/L01.html)、[README.md](https://github.com/linko-zhao/mini-agent-runtime/blob/65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1/docs/acceptance/L01/README.md) 和 [SHA256SUMS](https://github.com/linko-zhao/mini-agent-runtime/blob/65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1/docs/acceptance/L01/SHA256SUMS)。旧清单校验的是未加本提示的 README。其余旧证据保留在原路径。在仓库根目录执行以下命令，可在临时目录还原并校验整套旧记录。

```sh
base=65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1
tmp=$(mktemp -d) || exit 1
git archive "$base" docs/acceptance/L01 | tar -xC "$tmp"
(cd "$tmp/docs/acceptance/L01" && sha256sum -c SHA256SUMS)
```

---

## 历史预览 · LDS v0.1.0 · 模型如何通过工具回答文档问题

本次交付限独立离线预览。内容 Content Ready，构建 Built，页面 Verified，运行 Completed。未发布，未启动调度。

[下载原版离线 HTML](https://github.com/linko-zhao/mini-agent-runtime/blob/65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1/docs/acceptance/L01/L01.html) · [运行记录](run.json) · [双仓对照](dual.md) · [最终交付独审](audit/final-delivery.md) · [独审实测](audit/delivery-browser.zip) · [文件校验](SHA256SUMS) · [实施基线](baseline.md) · [主控手册](../../production/controller.md)

关联 #37、#38。[执行契约设计](execution-design.md)记录开工时计划，实际操作见[领域命令](../../production/mar-cli.md)。本次从现有候选重新核证，未沿用旧版 Reviewed。

[运行证据包](evidence.zip)含原始报告、命令、日志、回执、历次断点及封存产物。浏览器截图按原路径分包，见[完整证据下载](#完整证据下载)。解压全部包后以运行目录为基准解析引用。

## 身份与范围

| 对象 | 版本或 SHA-256 |
|---|---|
| runId | `mar-20261214` |
| 开工 main | `159ba6fcda64f2e17c89404b90fff258d98acc86` |
| 工程基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| 候选提交 | `9112ee2bf6e95d3d27c225623651b8bf4ac643a5` |
| 候选 ID | `7c3f49c6458572b47ba173604f403ee63bfa8e39f48d111097b932db4742a7f9` |
| 构建提交 | `67a9980c9037a559baa2bff16e5452dba7bba28f` |
| 页面 ID | `16ed92b8a05573a824f3307fecf01b63f4a3b327e53735489f3f4c1f8e0cd5f2` |
| HTML | `c81e9064420790195cdb7a8b87846e6f2105d69ade6ca676dfe83f95ccf24aba` |
| 教学输入 docs/course-v2/l01-candidate/actual.json | `9a0d2301ea1d69144087709ce4b4f3c957aca799ee1fc16de816aae6c53325f0` |
| 教学输入 docs/course-v2/l01-candidate/cancel.json | `cabfe1216d6bde8a606edb2d1ed0dcbe0bc1158a86fd8e2e39fae30404e7ba89` |
| 教学输入 docs/course-v2/l01-candidate/changed.json | `bb71047d4c1aea323c7e1ce068621ba8d97d165a414d140c7bf0ab930a5726ac` |
| 教学输入 docs/course-v2/l01-candidate/content.md | `08f9f1d22b62f549a40cd0897f6daf689bedeb620097947c803732b47d3b571f` |
| 教学输入 docs/course-v2/l01-candidate/direct.json | `f5d6282955aa3faf766ee5e5385430e78fa157544a716b5b91dcce6a5164f665` |
| 教学输入 docs/course-v2/l01-candidate/duplicate.json | `09b20a56604688f11699192db1903b4459a5e2823cde917555fd41e0d1f6ed67` |
| 教学输入 docs/course-v2/l01-candidate/golden.json | `885cf194c317aa0a7ad994096dfd5e8ffb2e3f84bc6c7971cdb7a42b883a2b70` |
| 教学输入 docs/course-v2/l01-candidate/history.svg | `460cc5b2a727699759a5545e58a149861512a80fa2bd355a12e6e1090831f714` |
| 教学输入 docs/course-v2/l01-candidate/model-limit.json | `84f5ca58dd9b9b0a9bb39ff25fd02367f551b75a4d8b3f6ce10f409296073779` |
| 教学输入 docs/course-v2/l01-candidate/other.json | `55cb40fad4cd41b6d39ff835e6717d56963d147c01cc950e3c133a0a68fa0434` |
| 教学输入 docs/course-v2/l01-candidate/render.json | `84d5ac60118911e4fa81ab6e767e07bfbd8b2cecbb18093398c273d1ca29e14f` |
| 教学输入 docs/course-v2/l01-candidate/run.svg | `b4286a3c0737cdf1ba1ff76babf30b0d2bc2aae972371815549d2418d49ec947` |
| 教学输入 docs/course-v2/l01-candidate/tool-limit.json | `69f69b7c34c23df66cae87f471a66dc6b197b77c7af02bcdfdd79dddbe4bcf66` |
| 构建输入 scripts/course_render/requirements.txt | `aaa7d56e78435b5caad04e9ed3d5e645fb35c0e6695a956417dad521bd90ede9` |
| 构建输入 scripts/course_render/vendor/learning-design-system-0.1.0.zip | `3e724e782c93faa0575ed8d1bdb22e01ad6c8f836cc9193019b22f1c4977923a` |
| 构建输入 scripts/course_render/vendor/vendor-lock.json | `cf39e6d08bfb314e5a81b6af633939b943a8ff6185f548c4015424e124c89e40` |

冻结 26 项教学与工程输入。构建清单含 45 项，版本和构建参数见 run.json 的 pages。LDS v0.1.0。

R0 的固定输入、测试替身与 Go 观测可复查。中间快照为教学模拟。未验证远程模型或线上文档。

## 任务与证据

| 阶段 | 角色 | 轮次 | 结果 | 报告 |
|---|---|---|---|---|
| S1 | preflight | 0 | pass | [8 项](reports/preflight.json) |
| S2 | research | 0 | pass | [1 项](reports/research.json) |
| S2 | design | 0 | pass | [1 项](reports/design.json) |
| S3 | author | 0 | pass | [3 项](reports/author.json) |
| S4 | teaching | 0 | pass | [4 项](reports/teaching-ce5c42794ae3.json) |
| S4 | technical | 0 | pass | [4 项](reports/technical-40e7c4b3fada.json) |
| S6 | build | 0 | fail | [7 项](reports/build-67aa646c08a8.json) |
| S5 | content-fix | 1 | pass | [2 项](reports/content-fix-14884a9cb1e1.json) |
| S5 | teaching | 1 | pass | [4 项](reports/teaching-4f7fd28ced1b.json) |
| S5 | technical | 1 | pass | [4 项](reports/technical-1cdc55c70e2d.json) |
| S6 | build | 0 | pass | [7 项](reports/build-f4db86914cfc.json) |
| S7 | functional | 0 | not_run | 拒收，保留原始报告 |
| S7 | visual | 0 | fail | [14 项](reports/visual-2aca21aa39a9.json) |
| S7 | functional | 0 | fail | [14 项](reports/functional-a4e21fb512dd.json) |
| S7 | page-fix | 1 | pass | [2 项](reports/page-fix-64e486c7744b.json) |
| S6 | build | 1 | pass | [7 项](reports/build-3accf1f4ea45.json) |
| S7 | functional | 1 | pass | [20 项](reports/functional-68d57b8637b3.json) |
| S7 | visual | 1 | fail | [14 项](reports/visual-20af6068a9ab.json) |
| S7 | page-fix | 2 | pass | [2 项](reports/page-fix-bb8f9226b69f.json) |
| S6 | build | 2 | pass | [7 项](reports/build-bbff12860336.json) |
| S7 | functional | 2 | pass | [20 项](reports/functional-bbff5cc8d2bb.json) |
| S7 | visual | 2 | pass | [14 项](reports/visual-907ed436d170.json) |
| S8 | delivery | 2 | pass | [4 项](reports/delivery-72ce643816ad.json) |

## 整改与建议

内容整改 1/3 轮，页面整改 2/3 轮。开工时的 S3 复核与工程修订单列，不计入这两类预算。

| 任务 | 发现 | 等级 | 当轮处置 | 观察 |
|---|---|---|---|---|
| teaching-ce5c42794ae3 | T01 | P3 | suggestion | 第 43 行先初始化 seen，至第 94、120 行才说明记录对象和写入时点。初读可能理解成看过的文档编号，或一收到提案就登记。 |
| technical-40e7c4b3fada | MAR-TECH-01 | P3 | suggestion | 同时出现工具名错误和响应超限时，单读错误分类段可能以为总先报 ErrProtocol。把 other 的 MaxResponseBytes 设为 28，实际先报 ErrBudget。 |
| teaching-4f7fd28ced1b | I3 | P1 | fixed | 第 104 行引文隔开解释与第 106、108 行的两条源码绑定。生成的 HTML 第 826、841 行均被拒绝，首次预览未生成。 |
| technical-1cdc55c70e2d | I3 | P1 | fixed | 第 104 行引文隔开解释与第 106、108 行的两条源码绑定。生成的 HTML 第 826、841 行均被拒绝，首次预览未生成。 |
| visual-2aca21aa39a9 | V01 | P1 | open | 320 下 A1 第二圆钮单独落在第一项尾部，文字从下一行左端开始。选中蓝点容易被理解为上一项。200%复现。三档八组检查预测均69.31×25px，1440 首项点击行高22px。 |
| visual-2aca21aa39a9 | V02 | P1 | open | 首次打开 A1/D2 仅复位可用却称可步进、播放。选择及提交后仍称清空预测。到终点仍提示播放，减少动态时4/4明确提示使用已禁用的下一步。 |
| visual-2aca21aa39a9 | V03 | P2 | open | A1 输入1790px对286px可视宽，D2 末步1421px对286px，长自然语言单行且没有表格那样的横滚说明。关键计数和终止信息需反复横移。 |
| functional-a4e21fb512dd | F01 | P1 | open | 预测前禁用步进与播放，状态却提示“可步进、播放或复位”；减动初态指向禁用的下一步。选择和提交后仍有选中项却报清空预测。到终态仍报可以播放。实际步号、结果和解释在 live 区外，连续步进 1→4 两个 status 均无对应变化。 |
| functional-a4e21fb512dd | F02 | P2 | open | 依次点击实验答案、理解验收答案，收起参考答案，浏览器后退再前进，刷新。前进及刷新后折叠已展开，但屏幕停在复现命令。三宽目标距顶约 2709、2392、1927px，超出 900px 视口，390 刷新时焦点也在屏外。 |
| functional-a4e21fb512dd | F03 | P2 | open | 八个工作台必经的检查预测按钮在 320 宽均为 69×25px，390 与 1440 首项同尺寸，低于 LDS --control-min 44px。相邻步进键高度 44px。 |
| functional-68d57b8637b3 | I4 | P1 | fixed | 320 下 A1 第二圆钮单独落在第一项尾部，文字从下一行左端开始。选中蓝点容易被理解为上一项。200%复现。三档八组检查预测均69.31×25px，1440 首项点击行高22px。 |
| functional-68d57b8637b3 | I5 | P1 | fixed | 首次打开 A1/D2 仅复位可用却称可步进、播放。选择及提交后仍称清空预测。到终点仍提示播放，减少动态时4/4明确提示使用已禁用的下一步。 |
| functional-68d57b8637b3 | I6 | P2 | fixed | A1 输入1790px对286px可视宽，D2 末步1421px对286px，长自然语言单行且没有表格那样的横滚说明。关键计数和终止信息需反复横移。 |
| functional-68d57b8637b3 | I7 | P1 | fixed | 预测前禁用步进与播放，状态却提示“可步进、播放或复位”；减动初态指向禁用的下一步。选择和提交后仍有选中项却报清空预测。到终态仍报可以播放。实际步号、结果和解释在 live 区外，连续步进 1→4 两个 status 均无对应变化。 |
| functional-68d57b8637b3 | I8 | P2 | fixed | 依次点击实验答案、理解验收答案，收起参考答案，浏览器后退再前进，刷新。前进及刷新后折叠已展开，但屏幕停在复现命令。三宽目标距顶约 2709、2392、1927px，超出 900px 视口，390 刷新时焦点也在屏外。 |
| functional-68d57b8637b3 | I9 | P2 | fixed | 八个工作台必经的检查预测按钮在 320 宽均为 69×25px，390 与 1440 首项同尺寸，低于 LDS --control-min 44px。相邻步进键高度 44px。 |
| functional-68d57b8637b3 | F10 | P3 | suggestion | 自动播放时两个状态未标归属。第 2 步可读到“执行中 · 已暂停”，下一步又显示“执行中 · 执行中”。读者需借助按钮区分播放状态和快照状态。 |
| visual-20af6068a9ab | I4 | P1 | fixed | 320 下 A1 第二圆钮单独落在第一项尾部，文字从下一行左端开始。选中蓝点容易被理解为上一项。200%复现。三档八组检查预测均69.31×25px，1440 首项点击行高22px。 |
| visual-20af6068a9ab | I5 | P1 | fixed | 首次打开 A1/D2 仅复位可用却称可步进、播放。选择及提交后仍称清空预测。到终点仍提示播放，减少动态时4/4明确提示使用已禁用的下一步。 |
| visual-20af6068a9ab | I6 | P2 | fixed | A1 输入1790px对286px可视宽，D2 末步1421px对286px，长自然语言单行且没有表格那样的横滚说明。关键计数和终止信息需反复横移。 |
| visual-20af6068a9ab | I7 | P1 | fixed | 预测前禁用步进与播放，状态却提示“可步进、播放或复位”；减动初态指向禁用的下一步。选择和提交后仍有选中项却报清空预测。到终态仍报可以播放。实际步号、结果和解释在 live 区外，连续步进 1→4 两个 status 均无对应变化。 |
| visual-20af6068a9ab | I8 | P2 | fixed | 依次点击实验答案、理解验收答案，收起参考答案，浏览器后退再前进，刷新。前进及刷新后折叠已展开，但屏幕停在复现命令。三宽目标距顶约 2709、2392、1927px，超出 900px 视口，390 刷新时焦点也在屏外。 |
| visual-20af6068a9ab | I9 | P2 | fixed | 八个工作台必经的检查预测按钮在 320 宽均为 69×25px，390 与 1440 首项同尺寸，低于 LDS --control-min 44px。相邻步进键高度 44px。 |
| visual-20af6068a9ab | V10 | P2 | open | 320 和 390 下 15 个代码窗都横溢，全部缺可见横滚提示及 aria-describedby。320 下首段源码、实验数据与命令分别宽 823、469、1763px，可见仅 286px，右侧参数易被漏读。1440 仍有 13 处需要横移。 |
| functional-bbff5cc8d2bb | I11 | P2 | fixed | 320 和 390 下 15 个代码窗都横溢，全部缺可见横滚提示及 aria-describedby。320 下首段源码、实验数据与命令分别宽 823、469、1763px，可见仅 286px，右侧参数易被漏读。1440 仍有 13 处需要横移。 |
| functional-bbff5cc8d2bb | F12 | P3 | suggestion | 播放器和快照分别显示“执行中”和“已暂停”，合并后缺少各自的主语。快速扫读或只听状态时可能误判播放是否停止。 |
| visual-907ed436d170 | I11 | P2 | fixed | 320 和 390 下 15 个代码窗都横溢，全部缺可见横滚提示及 aria-describedby。320 下首段源码、实验数据与命令分别宽 823、469、1763px，可见仅 286px，右侧参数易被漏读。1440 仍有 13 处需要横移。 |
| visual-907ed436d170 | V01 | P3 | suggestion | 390 宽时 1200px 图仅显示 358px，图一首列近似完整，图二仅露宿主和部分说明。图前没有单列横移提示，可能漏看后两列或右侧计数。 |

首次功能席提交的标准错误流为空，不满足非空证据校验。原始拒收报告见证据包 history/*.rejected。该任务的 not_run 表示未计入判定。原报告引用 smoke.stderr 的空字节摘要（e3b0c442…）。拒收后该路径改存实际空输出、原摘要及退出码的说明，任务目录另有修订报告，故拒收原件这一引用无法按原路径复验。主控按契约换新席重新实测，未使用被拒结果放行。

第二轮页面整改中，原生缩放的首批 final-zoom200 截图为空白。整改席补录了 cdp-zoom200 截图，保留失败原图。以本版独立页面双审的实测和截图为验收依据。

两席最终 smoke 自动采集的 320-figure-0.png 为空白，历史首轮视觉席另有一张 390-figure-1.png 为空白，不计为读图依据。实际图解见最终视觉席的 320-f0c.png、逐图记录和交付核查。

按根因合并看，I4 与 I9 同属触控与选项排布，I5 与 I7 同属状态反馈与控件可用性，均按较高等级处理。I10 与 I12 同为区分播放与快照文案的建议。保留每个席位的原始编号。

主控回执按实际派工返回转录，原始 CLI 调用与状态输出见运行证据包 commands/。平台未提供签名凭证或完整会话导出。

### [content-fix-14884a9cb1e1 的实际修改](reports/content-fix-14884a9cb1e1-changes.json)

| 编号 | 处理 | 回归依据 |
|---|---|---|
| I3 | content:docs/course-v2/l01-candidate/content.md:106 第 104 行文档原话之后先解释业务要求和读取行为，说明 document.Read 成功时只把原文作为字符串返回给 Driver。两条链接按原顺序移至 108、110 行，源码范围和地址不变。 | 两条源码在内存 HTML 的 827、842 行都能回溯到可见解释段。check_lesson 返回零错误。全部 13 处源码折叠且逐行吻合，30 项测试、渲染输入检查、课程结构和知识映射检查均通过。待新候选双审，再用独立构建复验两次输出及全部静态门禁。 |

### [page-fix-64e486c7744b 的实际修改](reports/page-fix-64e486c7744b-changes.json)

| 编号 | 处理 | 回归依据 |
|---|---|---|
| I4 | mar.py 使用 LDS .lds-choice 与独立文本 span。Builder 限定工作台 fieldset 为单列网格，每项首行与单选钮并排。 | test.log 逐项点击并检查首行与续行。probe.log 三宽和原生 200% 八组用 Space、方向键、Tab、Enter，各行高至少 44px。见 320-choices.png。 |
| I5 | scenario.js 区分初始、已选、提交和显式复位。LDS 每次更新后按当前可用按钮列出动作，并标明减动或末步。 | actions.log、probe.log、guard.log 覆盖初态、正误选、重试、播放、暂停、末步、复位及运行中减动。提交保留选项，末步只提示上一步和复位。 |
| I6 | 仅对模拟 run-data 启用 pre-wrap 和 anywhere，保留原始文本、换行及下载。去除多余滚动焦点，锁定时隐藏当前快照容器。 | test.log、probe.log 校验三宽互动、320px 无脚本和原生 200% 两种模式，八组输入及全部快照宽度均无横溢。smoke/browser.jsonl 核对原附件。 |
| I7 | scenario.js 区分内部重启与显式复位，前者取消表单清空。mar.py 将状态、步号、解释和操作提示纳入同一原子 status 区。禁用焦点按钮时转至可用步进按钮。 | actions.log 记录逐步 live 文本、错误与正确提交、复位后停表。probe.log 验证首尾键盘焦点，network.log 记录播放结束和中途减动时的焦点及提示。 |
| I8 | fragments.js 对折叠内目标先展开，再等浏览器恢复位置，校验片段与焦点未改变后仅将离屏标题滚入视口并聚焦。普通标题由浏览器恢复。 | history.log 同一答案组前进和刷新后 top 16.19、16.41、347.08px。cross.log 跨组前进 top 16.47、15.91、15.95px。三宽焦点均为目标，历史长度未增加，普通章节偏移保持。 |
| I9 | mar.py 给原生提交按钮应用锁定 LDS 的 .lds-button。 | probe.log 在 320、390、1440 及原生 200% 下八组提交均为 90×44 CSS px，未溢出。见 zoom-choices.png。 |

### [page-fix-bb8f9226b69f 的实际修改](reports/page-fix-bb8f9226b69f-changes.json)

| 编号 | 处理 | 回归依据 |
|---|---|---|
| I11 | page:scripts/course_render/lesson.py、scripts/course_render/mar.py。用既有 unique_id 生成代码行对应的唯一提示 ID。源码和围栏共用渲染函数，在每个局部滚动 pre 前提供一个可见 .lds-scroll-cue，通过 aria-describedby 关联。源码提示随证据折叠，文本、出处、就近解释、表格和模拟区保持不变。 | 旧页专项复现 3 类失败。临时预览重复构建逐字节一致，30 项单测、结构与地图、专项、smoke 和 recheck.cjs 均通过。320、390、1440、320 无脚本与原生 200% 检查提示、ID 和方向键行尾。320 的 15 个代码框逐个比较新旧 Ctrl+C 与文本摘要。保留浏览器选区对两段围栏末尾换行的处理。待独立重建和页面复验。 |

### 跟踪结果

**I1** P3 · 建议暂缓，留待后续教学修订。在第 43 行首次出现时注明这是本次运行已接纳的调用 ID 集合。复验时让读者区分 c1 与 security-policy，并指出读刚返回和成组接纳后集合分别为空和含 c1。

**I2** P3 · 建议暂缓，留待后续教学修订。可补一句多项检查不通过时取最先触发的错误。复验同一 other 在默认和 28 字节上限下分别为 ErrProtocol、ErrBudget，均 1/0 且只有 U。

**I3** P1 · 独立复验已修复。将第 110 行的双重身份说明移至第 104 行引文后、首条源码链接前，明确文档函数只返回文本。保留引用、原有链接与行号，重新冻结双审并重复构建，核对两处源码组的前置解释及全部静态门禁。

**I4** P1 · 独立复验已修复。在生成层使用锁定 LDS 单选标签和按钮，每项独占一行，圆钮与文字首行并排，续行对齐文字。重构建后在320、390、1440及200%逐项点击与方向键切换，确保无孤立圆钮，常规控件至少40px、窄屏主要控件至少44px。

**I5** P1 · 独立复验已修复。由 MAR 适配层按未提交、已提交、运行、暂停、终点、复位和减少动态同步提示。复验上述三档八组，未提交引导检查预测，提交后保留选项，终点引导上一步或复位，提示只列可用动作。

**I6** P2 · 独立复验已修复。在适配层将自然语言快照用可换行的字段段落呈现，保留附件字节。若保留局部滚动，加可见提示。复验320及200%有无脚本均能发现并读到末尾。

**I7** P1 · 独立复验已修复。在 MAR 适配层根据锁定、已选、已提交、播放、终态、减动和显式复位更新统一可播报提示，包含步号和当前状态。仅真复位报告清空。复验八工作台正误选、重试及减动，逐步核对可用动作、选择和 live 文本。

**I8** P2 · 独立复验已修复。在片段恢复时识别收起后重开的折叠目标，原生恢复完成后核对可见性，必要时对齐该目标。保留普通滚动历史。对三宽重跑 history.cjs，目标和焦点均应可见。

**I9** P2 · 独立复验已修复。给适配层生成的提交按钮使用固定 LDS 的 .lds-button，复验各宽度八项触控高度至少 44 CSS px 且不溢出。

**I10** P3 · 建议暂缓，留待后续教学修订。可在 MAR 适配层标明“正在播放”和“快照状态”的归属。回放 A1 第 1–3 步，确认能区分自动推进与模拟暂停点，保留原始快照。

**I11** P2 · 独立复验已修复。在呈现层为每个局部滚动代码框生成带唯一 ID 的可见 .lds-scroll-cue，指出可横移和聚焦后用方向键，用 aria-describedby 关联。保留 pre 内字节，三档及放大、无脚本复验提示可见、键盘能滚至行尾、复制仍一致。

**I12** P3 · 建议暂缓，留待后续教学修订。后续在允许调整共享呈现时给两种状态各加主语，如“正在播放 · 快照已暂停”。核对 1/4、2/4 的可见和播报文字，保留暂停操作。

**I13** P3 · 建议暂缓，留待后续教学修订。可沿用局部横移提示并关联图容器。390 和 320 下复验入图前提示可见、聚焦后按方向键可看最终历史和读取次数，保留等价文字。

## 公共行为对照

以下 40 项是封存前的共同基线。追加试修上限与止险恢复检查后，两仓各 44 项的结果及后续按变更范围复跑的 7 项见[双仓对照](dual.md)和[原始日志](final-regression/outputs.zip)。

双仓各 40 项 CLI 测试共五组，公共 14 项、恢复 7 项、重试 8 项、预算边界 3 项、残留与补证 8 项。五组轨迹分别为 327、80、206、58、146 行，各仓合计 817 行。[公共输入与逐组摘要](regression/mini-agent-runtime-parity.json)可用于复核结果。

[命令轨迹对照](regression/comparison.json) · [本仓测试日志](regression/mini-agent-runtime.log) · [原生产规则回归](regression/mini-agent-runtime-check.log)

下表为隔离夹具执行本地 CLI 的命令数，逐条比较退出码、各状态轴、轮次和下个角色。真实课程验收以独立报告为准。

| 行为 | MAR | MBI | 比较 |
|---|---:|---:|---|
| 01 双审通过后自动推进 | 21 | 21 | 一致 |
| 02 P0/P1 禁止放行 | 22 | 22 | 一致 |
| 03 整改后更换两席复审 | 9 | 9 | 一致 |
| 04 独立预算与超限阻断 | 32 | 32 | 一致 |
| 05 正文变更清除旧审查 | 15 | 15 | 一致 |
| 06 构建资源变化保留内容结论 | 36 | 36 | 一致 |
| 07 失败和不确定输出保留旧产物 | 33 | 33 | 一致 |
| 08 浏览器实测缺失禁止 Verified | 60 | 60 | 一致 |
| 09 中断后从断点恢复 | 13 | 13 | 一致 |
| 10 重复执行保持幂等 | 19 | 19 | 一致 |
| 11 未验证、漏项及错版证据拒收 | 30 | 30 | 一致 |
| 12 共同场景状态转换 | 20 | 20 | 一致 |
| 13 单仓故障隔离 | 15 | 15 | 一致 |
| 14 阻止发布和正式区变化 | 2 | 2 | 一致 |

另见[控制器对照范围](regression/coverage.md)和[逐例结果](regression/mini-agent-runtime.cases.txt)。生产规范自身的检查与控制器执行分开核算。

[断点与恢复](regression/mini-agent-runtime.recovery.log) · [拒收与重试](regression/mini-agent-runtime.retry.log) · [预算边界](regression/mini-agent-runtime.budget.log) · [残留与补证](regression/mini-agent-runtime.followup.log) · [契约控制器](regression/mini-agent-runtime.cases.log)

## 执行与复核

在有子 Agent 能力的 Codex 会话中，可以直接下达以下指令。

> 请作为唯一主控，按 docs/production/controller.md 和 mar-cli.md 对 L01 从现有 Markdown 恢复隔离预览。使用本次授权和仓外运行根，逐项派发全新空上下文席位，按真实回执和证据推进到 Verified 交付。缺证时按契约阻断，不发布、不调度。

现有运行名为 `mar-20261214`。核对证据包可用 `sha256sum -c SHA256SUMS`（在本目录执行）。续跑原运行需要恢复同版仓库、记录根和工具路径。授权仅限本次任务。

## 自动化边界

脚本校验证据、执行构建并生成下一任务。独立派工、实际阅读、看图和根因判断依赖 Codex 主控与全新子 Agent。无单独常驻执行器。未做第二个全新主控从头复现，未执行正式发布或定时生产。

回归目录的文本日志已清除行末空白。原始日志在证据包 raw-logs/，运行回执与截图保持原字节。

## 独立复核

开工与中间版本的阻断以各自提交为限。修复、实测和最终判断请按报告中的版本与复验结果核对。

- [automation](audit/automation.md)
- [blank-recheck](audit/blank-recheck.md)
- [engineering](audit/engineering.md)
- [gates-final-recheck](audit/gates-final-recheck.md)
- [mar-engineering-review](audit/mar-engineering-review.md)
- [mar-recheck](audit/mar-recheck.md)
- [parity](audit/parity.md)
- [retry-recheck](audit/retry-recheck.md)
- [review-recheck](audit/review-recheck.md)
- [scope-recheck](audit/scope-recheck.md)
- [tool-recheck](audit/tool-recheck.md)

## 完整证据下载

请把[运行证据](evidence.zip)和以下截图包解压到同一个目录。各文件保留封存路径。正式入口和发布进度保持不变。

- [截图 1](screenshots-01.zip) 共 336 张，30.1 MiB
- [截图 2](screenshots-02.zip) 共 342 张，29.9 MiB
- [截图 3](screenshots-03.zip) 共 266 张，29.9 MiB
- [截图 4](screenshots-04.zip) 共 20 张，1.2 MiB

双仓对照与最终交付独审在两仓证据封存后生成，和本页最新索引一同列入 SHA256SUMS。证据包内 README 保留封存时的版本。
