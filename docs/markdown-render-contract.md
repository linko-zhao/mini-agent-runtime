# MAR Markdown 渲染契约

**输入版本 `1.0`。** Markdown 是教学正文的唯一来源。构建器只转换表现形式，不能推断课程状态、补写正文或把模拟标为实测。LDS 提供页面与控件；MAR 提供课程知识、固定源码、Scenario 和验收。构建成功不等于内容通过复核或允许发布。

首课的固定输入、离线预览与恢复命令见 [L01 冻结基线](acceptance/L01/README.md)。

## 作者输入

- 在获批的 `docs/course-v2/<name>-candidate/` 提供 UTF-8 `content.md`及正文引用的本地附件。合成夹具可放在独立临时目录。审查记录与运行状态按[单课生产契约](production/README.md)单独保存，不进入 HTML。无额外正文或 `lesson-source.json`。
- 有特殊呈现时，在同目录提供 UTF-8 `render.json`。正文在不读取此文件、不开启脚本时仍须能独立阅读。所有展示型附件都在正文中以 Markdown 图片或链接显式引用。
- 采用 CommonMark 和 GFM 表格。只有一个 H1；顶层 H2–H4 不跳级。标题只用文本、强调或短行内代码。标题显示文字中保留 Unicode 字母、数字、`_`、`-` 和 ASCII 空格，去首尾空格、转小写，再逐个把空格替为 `-`。同一底名依次追加 `-1`、`-2`；空 ID 或最终 ID 冲突时报错。例如 `## 重复_标题` 出现两次得到 `重复_标题` 和 `重复_标题-1`；`## **并行**  队列` 得 `并行--队列`。页内链接可以用原文或 URL 编码 ID，绑定选择器用原文 ID。
- 段落、列表、引用及行内标签保留原生语义；H1 是页面标题，普通 H2 进目录，H3/H4 可深链。表格用 LDS Table 和带名称的局部滚动区域。句子中的嵌图保留为行内图片。独立图片默认在同一层 Reading 中生成 Figure，单个 `.lds-figure-media` 直接包裹带替代文字的内嵌图片，按可用宽度等比缩小。Markdown 图片标题用作图头和末尾的短图注，未写时沿用替代文字。图头分开排版已有的“图 N · 标题”，否则按独立图片顺序编号。图注后以原生折叠展示替代文字和附件名，附件名只表明文件出处。正文补充图例、来源和必要说明。无 Markdown 内嵌 HTML、自定义标签、主题类、YAML 元数据解释或其他 GFM 扩展。
- 每个代码块使用围栏，信息字符串为 `语言 角色`。无语言可用 `text`。角色为 `command`（实践命令）、`signature`（短签名）、`run-data`（实验输入、输出或日志）、`pseudocode`（教学伪代码）。代码与缩进原样保留，并生成 `data-code-kind`。伪代码跟在可见解释后默认折叠；其他角色不做代码折叠。真实实现使用源码绑定，不放进普通围栏。

普通 H2 按目录顺序生成两位起的 `data-n` 编号，锚点和标题文字保持原样。H1 与首个 H2 之间的顶层段落仅在明确以“先写下你的判断。”结尾或以“读完后，”开头时分别使用 Guide 或 Objectives 样式，保留段落和原文。引用、加粗、段序均不触发教学角色，不自动抽取关键结论或推断证据等级。

## 特殊绑定

顶层只允许 `{"contract":"1.0","bindings":[…]}`，数组可以为空。每项必须有字符串 `target`、`kind`；`workbench` 项另需 `adapter`，`wide-figure` 项另需非空字符串 `reason` 说明必须保留原尺寸的原因。重复键、未知字段、未知类型、重复选择器与歧义均报错。组件不由标题、文件名或链接文案猜测。

| `kind` | `target` | HTML 行为 |
| --- | --- | --- |
| `handout` | `#` 加 H2 ID | 本节至下一个 H2 用 `article.lds-handout` 和原生折叠呈现 |
| `answers` | `#` 加 H2 ID | 本节及子标题默认折叠；题面与末尾答案只各保留一份 |
| `source` | 独立源码链接 | 保留来源链接，紧跟可见解释展示默认折叠的摘录 |
| `wide-figure` | 独立本地图片 | 进入 LDS Wide，必填的 Markdown 图片标题作为滚动区名称。保留图的固有宽度，使用可聚焦的 `.lds-figure-scroll` 代替普通媒体容器。替代文字同时放入图后的原生折叠区，须完整说明所有分支。 |
| `workbench` | 独立本地 JSON 链接 | 用已登记的 `adapter` 生成 LDS 工作台；保留原数据下载和静态阅读路径 |

LDS 0.3.0 延续宽图约束。旧绑定迁移时先检查能否重排成普通图，能重排就删除绑定。保留宽图时补齐理由、标题和替代文字，例如 `![请求先执行，后确认。](flow.svg "请求执行流程")`。复核时在 696px 正文和 390、320px 视口核对实际标注字号（目标至少 14px）、箭头与图文对齐。放大功能仅作辅助。

资源目标必须存在于正文顶层的单独段落中，不可用重复出现或混在句中的链接。比较本地目标时，把路径按候选目录解析到同一文件、比较解码后的片段；例如 `./assets/flow.svg` 和 `assets/flow.svg` 是同一目标。外部固定 URL 严格匹配。折叠章节不进普通目录；保留标题 ID、可见 summary 和原生展开路径。启用脚本时，深链先打开包含目标的折叠区。不要把核心解释移入折叠章节。

## MAR 专业适配

**源码。** 生产稿按课程流程声明 `sourceSha`；构建从顶层列表读取 ``- sourceSha: `<完整小写 SHA>` ``，不读取代码示例里的声明。源码绑定必须与该 SHA 一致。独立链接可以直接指向 `https://github.com/linko-zhao/mini-agent-runtime/blob/<SHA>/<path>#L<start>-L<end>`（支持单行），也可链接本地 UTF-8 摘录，把同格式固定 URL 放在链接的 Markdown title 中。前者从本地 Git 读取，后者逐行核对并保留原始下载字节；独立 `…` 行表示省略。两种方式都保留出处、`data-path`、`data-start`、`data-end`，且默认关闭。链接前应有可见机制解释；路径、符号及证据局限由作者说明。普通 MAR GitHub 源码链接也核对固定提交、文件及行号；固定文档可以用章节锚点。两者都不访问 GitHub。

**Scenario。** `adapter: "mar.scenario"` 是仓库受信任登记名，不是脚本路径。附件 JSON 仅接受下列字段：

| 字段 | 格式 |
| --- | --- |
| `scenarioId`、`input`、`evidence` | 非空文本；分别记录稳定 ID、给定输入、证据出处与限制 |
| `prediction` | `question`、至少两个不同的非空 `choices`、从 0 起算的正确选项索引 `answer`、与选项一一对应的非空 `feedback`。反馈说明适用规则；错误选项指出从哪一步偏离。 |
| `steps` | 至少两个有序快照；每项为 `status`、`explanation`、`snapshot`，后两项为非空文本 |

`status` 为 `initial`、`running`、`paused`、`wait`、`success`、`error`、`empty`、`changed` 或 `unknown`。快照内容及顺序来自附件；不得自动生成工程事实。浏览器回放明确标注模拟，先提交预测再开放步进和播放；复位保留给定输入并清空预测，减少动效时禁用自动播放。不启用脚本时可以手动打开完整的静态快照。Scenario 与 Go/设计凭证的对应关系仍由 [教学规范](../TEACHING-GUIDE.md#实验契约) 和[专业复核](course-v2/pipeline.md#3-mar-阅读复核与质量门禁)负责。

## 资源与隔离

本地引用相对 `content.md` 所在目录；拒绝绝对路径、越界（含符号链接）、缺失、远程图片和非 HTTP(S) 外部 URI。外部事实链接仅供主动查证；候选目录外的工程证据应使用固定 URL，而不是依靠预览旁边的工作树文件。图片接受可解码的 PNG、JPEG、GIF 和静态 SVG。栅格图用锁定的 Pillow 验证格式并解码；SVG 只接受本地基本绘图元素和属性，无脚本、事件、外链或样式表。其他附件限 UTF-8 Markdown、文本、JSON、Go、Shell、CSV 或日志；以惰性数据下载保留，不执行内容。使用相对路径引用附件名中包含空格的文件时，按 CommonMark 使用 `<…>` 或 URL 编码。

每个场景在 696px 阅读栏内独立使用共享面板和控制器。画布按附件顺序从 0 编号，圆点指出当前步。提交预测后显示状态、解释与完整快照，以同组最长内容所需的空间稳定操作区。场景输入与预测通常并排。MAR 的场景名称较长，36rem 及以下两栏改为上下排列，保证选项可读。操作保持一行四键。静态矩阵逐步对照状态、解释与快照。多场景时用附件链接文字定位其他面板，离开时暂停播放，保留每个 Run 的回答和步骤。无脚本时按正文顺序阅读场景与矩阵。

每页在跳转链接和 `.lds-page-shell` 之间生成一个 `header.lds-page-header > .lds-header-inner`。左侧使用 `.lds-brand` 显示 MAR 和本课标题，22.5rem 及以下由 LDS 将 MAR 缩写仅保留给辅助技术，标题与文档 `<title>` 共用 H1 的转义纯文本。页眉课名可换行，超过两行时省略，正文保留完整的唯一 H1 及其行内格式。有普通目录项时在小于 75rem 的脚本环境启用 `.lds-compact-nav`；有工作台时在紧凑页眉提供“去实验”，定位到首个实验所属 H2，无 H2 时直接定位到工作台。页眉沿用 LDS 吸顶和短视口（高度不超过 40rem）静态布局，由原版页壳脚本测高并更新目录位置和锚点偏移。无脚本时使用 LDS 默认偏移和原生目录链接。

页面内嵌本地资源和 LDS 的 CSS 与脚本。共享壳、目录跟踪及工作台控制器各只有一套。LDS `0.3.0` 的原版 `runtime/page-shell.js` 负责目录、中文锚点与历史位置，MAR 负责展开深链指向的折叠内容。若快速后退时页壳上一帧的对齐覆盖了浏览器恢复的位置，桌面和紧凑目录均恢复原生偏移。若读者同帧回到紧凑选择框，原目标又夺走焦点，则焦点交还选择框。按顺序嵌入 `styles/controls.css` 和 `diagrams/figure.css`，正文后嵌入一次 `runtime/figure.js`，由 LDS 处理放大、关闭与焦点归还。36rem 及以下的普通图在放大按钮可用时提示如何查看原始尺寸。工作台输入、静态步骤和当前状态保留空白并允许长串换行。无 CDN、外部字体、运行时网络或相邻附件依赖。

## 本地构建与验证

准备 Python 3.10+、Node.js、Git，以及本地固定源码提交。从仓库根安装散列锁定的工具依赖一次（已备好 wheel 时可离线用 pip 的 `--no-index --find-links`）：

```sh
python3 -m venv /tmp/mar-render-env
/tmp/mar-render-env/bin/python -m pip install --require-hashes -r scripts/course_render/requirements.txt
preview_dir=$(mktemp -d)
/tmp/mar-render-env/bin/python scripts/build-course-preview.py \
  --source docs/course-v2/example-candidate/content.md --output "$preview_dir/preview.html"
```

下列校验命令与[生产示例](production/domain.md#隔离构建)使用相同的 LDS 0.3.0 ZIP。构建和回归均按本仓的版本锁执行。

```sh
vendor=scripts/course_render/vendor
zip="$vendor/learning-design-system-0.3.0.zip"
node "$vendor/verify-vendor.mjs" "$vendor/vendor-lock.json" "$zip"
sha256sum "$vendor/vendor-lock.json" "$zip" scripts/course_render/requirements.txt
```

用实际获批目录替换示例。输出必须是已有目录内的 `.html` 路径、位于候选目录和 Git 工作区之外，不可为符号链接。构建先用本仓自带的 LDS 校验器检查 [`vendor-lock.json`](../scripts/course_render/vendor/vendor-lock.json) 和版本对应的正式 ZIP，再在内存解包所用文件，不接受旧缓存；参见 [LDS 固定版本集成规范](https://github.com/linko-zhao/learning-design-system/blob/v0.3.0/docs/integration.md)。升级或回滚时同时切换 ZIP、锁、校验器、模板、脚本入口与匹配的绑定格式，重复以下行为验证；不生成或改写历史发布页。

输入、资源、工具与 LDS 版本相同，HTML 为稳定 UTF-8/LF 字节。Markdown 错误报告文件与行号、绑定错误报告文件与目标；依赖、证据、资源或质量门禁失败均非零退出，且不会覆盖已有预览。静态检查完成后才原子替换输出。构建不修改源码、索引或发布清单。

```sh
/tmp/mar-render-env/bin/python scripts/check-course-structure.py --render-markdown docs/course-v2/example-candidate/content.md
/tmp/mar-render-env/bin/python -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/check-course-structure.py
python3 docs/course-v2/course_map.py check
```

`--render-markdown` 使用与构建器相同的 AST、锚点和绑定规则；复核记录等非渲染 Markdown 用 `--markdown` 检查链接。构建还调用现有页面资源及源码检查器。真实候选与预览的版本、输入和结果按[记录契约](production/records.md)留证，合成夹具不能替代真实验收。

## 兼容策略

| 门禁 | 检查 |
| --- | --- |
| C01–C02 | 标题与目录、中文/重复锚点、原生语义和正文与代码保真 |
| C03–C04 | 默认折叠、深链、内嵌资产、静态阅读路径和证据分类 |
| C05–C06 | 无效输入不覆盖产物、重复构建一致、不改变正式进度 |
| C07 | 真实 Chromium `file://` 断网，320/390px、宽屏、200% 缩放、目录中心轴、键盘、无 JS 和适用控件 |
| C08 | 专业证据、阅读复核和真实实测记录 |

以公共输入语义与回归结果判定兼容而非 HTML、正文或文档摘要相同。修改公共契约时记录变动及影响，更新对应语义夹具；领域数据和证据验证留在 MAR，不通过额外 Markdown 语法扩展适配器。

## m2.v1 原生稿与 S3 冻结

仅供[新路](production/README.md#m2v1)显式调用。现行生产入口、上文角色围栏、Lesson 与历史绑定保持原样。普通稿按[作者规范 1.0](../tools/learning-toolkit/authoring/learning-toolkit-authoring-1.0.md)交 UTF-8 `content.md`，按需附本地原件。无需作者生成课程元数据、AST 或配置。S3 使用已有 Python 解析器 markdown-it-py（兼容 3 与 4，仓内锁定 4.0.0），缺包即停，不执行脚本、不转换页面。

**交接。** 冻结席在 04 核根且持锁后，传入 02 固定的 `selection`、同课重新核权的完整 `current`、原 `authorization` 和根外 S2 `research`。调用 `course_domain.candidate_files(git根Path, 课号, selection=..., current=..., authorization=..., research=...)`。由 05 负责实际派工。S2 原件的可执行合成例见 [fixture](../scripts/m2_test_freeze.py)。

- 研究席分别记课号、main 与 Accepted SHA。冻结席对照 main 的 Gate A 及工程交接，逐件核 Accepted 的 go.mod、cmd、internal 和 integration。citations 逐条给出 sha、path、起止行 start/end、保留换行的 excerpt 和可选本地 attachment。真实源码围栏逐字对应引文。纯文本、控制台输出分别用 text 或 console 围栏。固定链接使用完整 SHA 和 `#L起行-L止行`。本地资源另列 resources 来源与 SHA-256。只有 optionalLinks 明列的读者主动查证 HTTPS 链接可选用。
- 设计席从静态正文定位 teaching 的目标、条件、步骤、状态、结果、结论、答案、限制，figures 记录每幅图的正文解释。多张 Mermaid 图在 mermaid 键下按出现顺序逐项列出图后解释。SVG 自包含，引用只能指向图内已有 ID。教学 JSON 允许有限小数，每层对象均须排除管理字段。scenarios 按选择顺序列 ID、输入、预测、步骤、计数、快照、反馈、答案与推演或实测标识。正文将完整 ID 和推演或实测标记写在同一段。标题、链接与图片说明、Mermaid 和 SVG 可提取文字中的证据标记也须与对应 Scenario 一致。S4 另核像素、路径绘制的文字及图形关系等静态检查无法确认的语义。推演不用运行证据。实测还须提供 main 下 docs/architecture 内与该 SHA 和该条记录逐项相符的 Driver 观察原件，缺证拒冻。Scripted 或教学模拟不得外推。机器检查定位与字节，S4 另核实际推理、教学充分性和证据真伪。
- 只有显式选择 render.json 才收增强。设计席提供 enhancement 的设计目的 purpose、依据 basis 和配置 config。按章节或既有资源唯一绑定，逐件冻结脚本、数据、样式及来源。离线静态检查仅拦截已知危险构造。脚本可访问整页，S4 必须另审代码、数据、外联风险及无脚本解法，S6 不补写配置。

**复算。** 独占 Git 从 main 基线生成仅增加资源的归档提交，再加根外 `.m2/manifest.json` 与 `.m2/domain.json` 生成记录提交。合成提交沿用基线时间，执行时间只查运行日志。冻结席核实归档、记录、清单 blob、全树和引用后保留 `refs/m2/<记录提交>`，不移动 HEAD、不暂存。返回 [C06](production/toolkit/integration-contract.md) origin、files、inputDigest、manifestBlob、领域证据及根身份。重启加传原结果 `frozen` 只读核对，拒绝以新头补旧档。若引用已写而回执未到，同输入重试会重算身份并只读核对原引用及对象，异物拒收。选择、授权或根失效退 S1，工程或教学依据错退 S2，正文、资源、增强或清单变动退 S3 重冻双审，后续签验不得沿用。04 负责持久化与失效管理，06 负责取档与保护差分。
