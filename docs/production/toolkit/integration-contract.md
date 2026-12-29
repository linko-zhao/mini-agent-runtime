# Learning Toolkit 接入设计 · M1-01

**尚未接入。legacy 仍是默认路径。本设计不授权切换、制作、发布或调度。** 下文的文件布局、命令和验收均为后续设计，只有相应 Issue 前置验收通过并获授权后才执行。不改现行生产契约、活动指令、依赖、历史记录、候选、首课或课程状态。本文 C、V 编号仅用于接入专项，与现行生产检查及历史缺陷编号分开。

依据 [MAR #42](https://github.com/linko-zhao/mini-agent-runtime/issues/42) 和 [MBI #26](https://github.com/linko-zhao/modern-backend-infrastructure/issues/26)。先看[本仓边界、固定样本与恢复点](domain-boundaries.md)，复验用[验证矩阵](verification-matrix.md)。两仓各自交付与审查。01 后做 02，02 通过后 03 与 04 可并行，两者均通过后 05 联验，再做 06。07 等两仓 06 都通过，只读对方证据，无须互等 07。

## 责任与决策对照

| 专项 | 决策 | M1 责任与交付 | 失败时 | M2 待评估 |
|---|---|---|---|---|
| C01 工具锁 | D02 | 02 工具维护者核验并锁定安装 | 拒用错包，停在准备阶段 | S6 版本准入 |
| C02 规范 | D02 | 02 规范维护者固定原件，独立规范席审差异 | 拒收漂移，重审兼容性 | S2–S5 必读与审查 |
| C03 输入 | D01、D03 | 04 取档者核原件，06 专业席核完整性 | 拒收损坏或混入管理文件的输入 | S3 原生冻结 |
| C04 调用 | D01 | 03 适配器维护者交接口和测试，05 构建者联验 | 保留原码，终止后续生成 | S6 接线 |
| C05 输出 | D03、D04 | 05 构建者交四组隔离产物 | 隔离失败目录，保留旧预览 | S6–S8 选定形态 |
| C06 身份与证据 | D01、D06 | 04 证据维护者生成与校验，05 复算 | 缺证、错版、漂移阻断 | 独立持久化与审批绑定 |
| C07 验收 | D05、D07 | 06 独立功能、视觉和专业席分审，07 跨仓复审 | 退最早失效项，不作准入 | S1 先修及 S4、S7 门禁 |
| C08 回退 | D04、D06、D07 | 06 恢复席演练，07 只提准入或暂缓 | 停用新路，保全现场 | S1–S8 恢复和切换授权 |

七项均取 B。D01 两仓采用相同公开调用接口、初始适配器实现和契约测试，分别维护，07 对照源文件摘要与行为。领域逻辑留本仓，不建共享框架，不扩展 Toolkit。D02 提交锁、摘要、授权范围内的原版规范，按需取包，缓存也须核验。D03 单文件主交付，有增强时显式 Enhanced 主预览，Plain 仍完整，目录兼容且按需交付。D04 保留旧构建器及首课恢复入口，清理另立任务。D05 MAR 教学交接与发布先修拟分开，L01 资格待独立复核。D06 七态统一语义，各仓独立持久化。D07 统一主控、岗位隔离和恢复协议，保留专业职责。D05–07 在 M1 只分析影响。

## C01 正式来源和安装边界

固定 [GitHub Release v1.0.0](https://github.com/linko-zhao/learning-toolkit/releases/tag/v1.0.0)（ID 500306128），以[最终验收](https://github.com/linko-zhao/learning-toolkit/issues/46#issuecomment-8138195262)交叉核验。标签和正式提交为 `9ee87a14b3520d634dbe05f6358d142b86d62bf069e69be00cb8f460b77d413a`。包清单 gitCommit 是构建提交 `b2b59e27180557e1f09abc4993fe9ad0e51f53353e39e41f125fb84ded8adb95`。两者的 Git Tree 必须同为 `7875aaf93a15481fda2ecc6a855203a1f3d3ac7aed4cc7f6edd21e50f53d9235`。开发锁 SHA-256 为 `e3fd12983b062beeb77ff502fb1ecbb6c822e1b667ce626af1f7fe4148f029f8`，课程另锁消费依赖。

| 按原名取得 | 固定 SHA-256 |
|---|---|
| SHA256SUMS | `dbfce02ec46907a1eb6ac798bf039b49b6e464c159224f0ba99c5609d990bce6` |
| learning-toolkit-1.0.0.tgz | `0b2602b0dd5cccd1a7bee500fbe0baa352f7c1a0bf7593c026069661600729b7` |
| learning-toolkit-authoring-1.0.md | `a46230ed7483abb2146af9597a009d857147436f3c167f1825294fc28db91707` |
| package-files.json | `27b2cf7bf90c1e1013611cb825e2da38251cbd917add24cb3ddad445ca599ce4` |
| release-notes.md | `cc509ee1b2bfed911df356bbd8b2955bd505aeb1ce227de15a1c65c9c2e9563a` |

02 拟在 `tools/learning-toolkit/` 单建项目。先查授权，再比对清单自身摘要，确认恰列其余四件，逐项核对名称、长度和摘要。核实包 52,020 字节、展开 31 件共 152,452 字节、逐件清单、编译 bin、依赖、LDS 锁和许可。源码压缩包、同名试包、全局安装、开发工作树和浮动版本都不可替代。提交安装说明、忽略规则、规范原件及以下三文件。

| 文件 | 固定内容 |
|---|---|
| package.json | private、engines、唯一直接依赖 learning-toolkit 指向 `file:./learning-toolkit-1.0.0.tgz` |
| package-lock.json | lockfileVersion、packages、相对本地包引用、解析版本、resolved 与 integrity，锁住完整消费树，禁止机器绝对路径 |
| toolkit.lock.json | schema、release URL/ID、tag、正式与构建提交、Tree、开发锁摘要、五件名称/长度/摘要、前两文件摘要、CLI 1.0.0、LDS 0.3.0 和 vendor 锁摘要、设计与作者规范 1.0、原件路径、适配契约 m1.v1、下述环境版本与缓存核验清单、许可依据 |

把 tgz、node_modules、浏览器、npm 与字体缓存排除在 Git 外，不碰根工程。授权准备期可联网，在干净副本用固定本地包生成消费锁，迁移时保持相对布局。随后在项目副本按锁 `npm ci --ignore-scripts --no-audit --no-fund`，核对依赖树与实装包文件。预热并保存校验过的五件、npm 缓存和浏览器，断网加 `--offline` 复装，再验版本、帮助、普通笔记和中文 Mermaid。缺包、坏缓存或脚本依赖导致不可用均报错，不自动联网补齐。

上游最低 Node.js ≥22.13.0 且需要 npm。两仓初验锁 Debian 13 x86_64、Node 22.13.0 / npm 10.9.2，另记录 Python 及系统环境。上游[发行前实测](https://github.com/linko-zhao/learning-toolkit/issues/46#issuecomment-8137729283)真课使用 Node 24，不能代替本仓初验。普通 Markdown、纯代码不启动构图浏览器。Mermaid 的 check 和 build 均需 Mermaid CLI 12.2.0、Puppeteer 25.19.0，初验选 Chrome Headless Shell 158.0.8127.88。准备 unzip、浏览器所需动态库、中文字体（如 fonts-noto-cjk），查缺库、字形、执行权限、沙箱和本地文件访问。优先核验 `PUPPETEER_EXECUTABLE_PATH`，否则用固定 `PUPPETEER_CACHE_DIR` 中已验浏览器。显式路径失效立即失败，不关闭沙箱。记录真实版本、路径、二进制及字体摘要、缓存来源与权限，移动后重设路径。

## C02 规范原件和兼容性

02 将 [正式独立规范](https://github.com/linko-zhao/learning-toolkit/releases/download/v1.0.0/learning-toolkit-authoring-1.0.md) 原字节存入项目 `authoring/learning-toolkit-authoring-1.0.md`，核 C01，并和包内 `package/docs/authoring.md`、标签的 [docs/authoring.md](https://github.com/linko-zhao/learning-toolkit/blob/9ee87a14b3520d634dbe05f6358d142b86d62bf069e69be00cb8f460b77d413a/docs/authoring.md) 逐字节比较。禁换行转换、注释和本地补丁。写作与规范审查席均须读锁定原件，报告引用版本、来源、摘要和逐项自检。Toolkit 负责转换、打包与控件连接，LDS 负责通用表现，教学顺序、专业事实、实验、审查和发布由课程方负责。

[试产 #38](https://github.com/linko-zhao/learning-toolkit/issues/38#issuecomment-8032336512) 使用 `ef1cd1b9b98465d050451ad2f1ec91ba2d6fdd9e3e3961125fd7b404382e4fb3`，同名规范 1.0 摘要 `7ee0b18ff44751eaed32ad922f3a17415518b1590e939f92708bb4f2cbb125f5`。正式文本明确适用发行版、职责和授权，补充 Mermaid 禁初始化与前置配置、资源根命令、section 数组与去格式精确匹配、可信脚本整页权限、目录隐藏文件及包内比对。后续同版异摘要也先隔离，保留两份原件和差异，独立复审许可、写作和绑定兼容性，重验规范样例和两仓受影响的固定样本。取得批准再换锁。上游歧义或冲突记录最小样例、诊断和影响交维护者，阻断受影响项，不改原件或绕过本仓门禁。

核对 LICENSE、vendor/lds/LICENSE、NOTICE 和规范授权。公开下载不自动授权。仅按权利人许可在指定仓向获授权协作者与受托 AI 提供课程所需规范，禁无关训练或独立公开再分发。规范授权不含工具或 LDS 权利。LDS 专项限随包八件与锁。获授权的课件输出例外不延伸到单独提取、复用或分发组件。两种首页均保留第三方 MIT 注释，按实装依赖及各项正文、图片、字体、图标、脚本和附件许可核署名，可见署名另行展示。缺权停止对应复制、使用或交付。

## C03 原生内容边界

最小候选只有 UTF-8 `content.md`。按需附相对路径本地图片、源码、数据、附件，以及可移除的 `render.json` 和自有脚本、样式。目录名称可选。无需 Front Matter、Source v1、Profile、课程清单或旧渲染元数据。一个 H1 后是导读，标题不跳级，H2/H3 入目录。图有替代文本与解释，代码注明版本和省略。正文写全目标、条件、推演、步骤、关键状态、结果、答案和限制，不依赖 HTML、远端加载或脚本。Plain 和禁脚本均可独立学完。

显式配置限规范的 collapse、preview、workbench。章节按唯一标题或完整祖先路径绑定，资源相对正文，脚本和样式相对配置，均在同一根内。重复、冲突或目标不唯一须修源。只用逐项审过的可信本地脚本，构建不执行，阅读时可访问整页。Shadow DOM 仅隔离样式。记录脚本失效的静态路径。

04 据审定清单只取正文、可选配置和实际引用资源。固定样本全量取档核验，即使 Plain 也先验全部冻结字节，转换时只传正文和资源根，不加载增强。删除增强后的独立副本测试另建输入清单，不能把固定档缺件解释为 Plain。研究、来源映射、审批、实验管理记录、状态、清单和构建证据留在输入根外。正文链接供读者下载的实验原件仍属资源。

## C04 适配器和 03/04 交接

03 拟提供下列独立 Python 入口。全部例子以将来的仓外独占运行目录 R 为工作目录，REPO 为只读仓库绝对路径。仅使用本仓项目 `node_modules/.bin/learning-toolkit` 的公开 CLI，核对解析后位于已验项目内。用参数数组启动，不拼 shell，不导入内部模块，不接 `scripts/course.py`、S1–S8 或生产状态。

```text
python3 -B "$REPO/scripts/toolkit_adapter.py" doctor [--mermaid]
python3 -B "$REPO/scripts/toolkit_adapter.py" check --input source/content.md [--render source/render.json] --mode single|directory
python3 -B "$REPO/scripts/toolkit_adapter.py" build --input source/content.md [--render source/render.json] --mode single|directory --output TARGET
```

方括号内可选，其余必填。TARGET 由 C05 固定。拒绝未知、重复、错配和缺值。doctor 是适配器自检，核 C01 锁、实装、环境、版本与帮助，带 --mermaid 时另验浏览器、库、字体和沙箱。check/build 内置同等预检，按冻结清单的 mermaid 布尔值启用构图检查（取档席按实际围栏标注，漏标时 CLI 失败仍阻断）。不带 --render 不探测配置以启用增强。

1. 04 在获准仓外父目录独占创建 `R=<runId>/`，每次调用新建。保存 `R/control/request.json`，源文件置 `R/source/` 并只读，另存管理清单和前快照。03 与 04 可分别用对方同格式夹具，05 才联用。doctor 也用新 R，无需课件。
2. request 必含 `schema="m1.v1"`、runId、action（doctor/check/build）、mermaid、mode、render、target、`origin`、`files`、`before`。mode 为字符串 single 或 directory，render 为 `render.json` 或 null，target 为 TARGET 或 null。origin 及 files 用 C06 inputs 的同名类型，before 用下文 Local 类型。doctor 的 mode、render、target、origin 为 null，files 为空数组。参数和请求逐项相符。先确认安全根和授权、环境，再复核清单、来源凭证与前快照，拒绝未冻结目录。03 不判断课号、历史审批或选课。
3. 公开命令固定为 `CLI check source/content.md --resource-root source --mode MODE [--render source/render.json] --json`。独立 check 到此停止生成，不检验目标可写性。build 必须先以同参 check 成功，再把子命令换为 build，末尾追加 `-o STAGE`。STAGE 为 `stage/lesson.html` 或 `stage/lesson`。所有命令 cwd 为 R。输出只落新暂存区，临时目录和浏览器配置也隔离在 R 下。
4. 03 枚举并核对暂存产物（C05），重扫 source 和受保护路径，对照前值，写命令日志与 `R/control/result.json`。成功且复核无漂移才把 stage 原子无覆盖改名为 product。若提升失败，结果必须标失败（先落临时回执，提升后才原子封存最终回执）。04 从磁盘重新枚举 product、输入和保护区，复核 03 的字段、原始诊断与进程退出码，生成并独立校验 C06 证据。任一步失败也执行可行的后快照和留证，拒绝交付，不能根据 product 存在认定成功。
5. result 必含 schema、runId、action、`exit`、`errorSource`、`reason`、`environment`（C06 环境文件的实测 actual 对象）、`commands`（命令元数据相对 R 路径数组，按执行顺序）、`files`（预计 product 下的相对产物清单）、`sourceAfter`（输入文件数组）、`after`（Local 快照）。03 stdout 同一 JSON，stderr 仅适配器提示。04 根据请求和日志独立复算。拒绝缺字段、类型错误、阶段倒序、越界引用或退出码与证据不符。

CLI 成功 0，内容错误 1，参数、读取、环境、转换或写入等按实际返回 2。原样保留原码和 --json 原文（success、diagnostics 和有值时的 output、bytes），诊断保留 file、target、line、column、severity、code、message 等原字段与顺序，警告也不丢。单纯 CLI 失败透传 1/2，errorSource=toolkit。适配器参数、冻结、路径、环境预检、写入、快照或非预期返回、无效 JSON 等失败返回 2，errorSource=adapter。04 归档或证据失败单独记 evidence，整次拒收并返回 2。多重失败优先报证据或保护失败，原命令退出、信号和异常仍分列。成功 errorSource=null。非法运行根不写入，调用方从安全的外层目录留存失败与原始流。

## C05 输出和旧预览保护

| 输入选择 | single 的 TARGET | directory 的 TARGET |
|---|---|---|
| Plain，不传 --render | product/lesson.html | product/lesson，入口 index.html |
| Enhanced，显式 --render | product/lesson.html，主预览 | product/lesson，入口 index.html |

每格、每次均为不同 R。有配置的固定课四格各独立构建两次。原生课确无配置时只要求 Plain 两格，增强列记不适用及依据。显式指定却缺失、无效或绑定失败即报错，不改跑 Plain。单文件可独立改名移动，目录须整体搬移含 assets 和 `.learning-toolkit.json`，按磁盘枚举核对隐藏清单的 format 与 files，另把清单本身计入外部产物摘要。两种形态均须移动后断网 file:// 直读，无需服务端，复核 C02 许可。

R 必须在获准的仓外新目录，源、控制、证据、临时和目标互不覆盖，不与仓库、归档、缓存、旧预览交叠。逐层核实真实路径和文件类型，拒绝链接穿越、硬链接别名、路径碰撞、已有目标或并发争用。持有者独占建锁并在提升前重验。上游可替换普通文件或合法目录，适配器始终用新目标。旧预览保持原位，验收后只交付新位置和摘要。失败或中断保留残片与诊断，若上游报出备份则按诊断在隔离位置找回并核对原摘要，不覆盖原件，不自动删锁。不修饰 HTML、不改正文、状态或正式入口。

## C06 身份算法和证据

**共同编码。** 路径以各自根为基准，UTF-8、NFC、区分大小写、用 / 分隔。拒绝非规范路径、绝对路径、反斜线、控制符、空段、点段、父段、重复或归一化碰撞。文件为普通文件，按路径 UTF-8 无符号字节升序。F 表示 `{"path":字符串,"size":非负整数字节数,"sha256":64位小写十六进制字符串}`，摘要按文件原始字节，不改换行。F[] 包含根下全部文件含隐藏文件。H(x) 是下列编码的 SHA-256 小写十六进制，所有控制及证据 JSON 按相同方式写入（原始流除外）。

```python
json.dumps(x, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
```

无 BOM、无尾换行，拒绝重复键、浮点数及非法 Unicode。身份计算只取下列键，排除时间、runId、绝对位置、缓存路径、日志、输出、审批和状态。Git 提交和清单另作来源校验。

- `inputDigest = H({"files":files,"schema":"candidate.v1"})`。files 为完整冻结根相对 F[]，含可选配置及增强资源。新 candidateId 取 inputDigest；历史样本保留原 candidateId，另算 inputDigest，二者不得互改。固定样本任何漂移直接失败。新课任何新增、删改或改名重算候选，重过内容审查及下游。来源事实或先修变动即使字节相同也要重核，禁止仅凭摘要复用审批。
- `buildId = H({"candidateId":candidateId,"inputDigest":inputDigest,"mode":mode,"render":render,"schema":"build.v1","tool":tool})`。tool 精确取 `{"locks":locks,"adapter":adapter,"runtime":runtime}`。locks 为 C01 三文件相对项目根 F[]，含五件及规范摘要的锁随之生效。adapter 为适配器相对仓根 F。runtime 如下表。配置选择、输出形态、工具、锁或构建环境变化均重建复验，内容与依据未变才可保留有效内容结论。buildId 代表配方，产物另按 F[] 核验，不替换旧 pageId。
- runId 取随机 UUIDv4 小写标准连字符形式，目录独占创建，冲突重取。相同输入、选择和工具独立重跑，前两 ID 相同，runId 不同。诊断或产物有差异须保留两次原件并调查。仅验证浏览器环境变化从相关页面检查重做。

### 路径、回执与退出

[正式版本 preview.ts](https://github.com/linko-zhao/learning-toolkit/blob/v1.0.0/src/preview.ts) 在 build 成功时返回暂存目标的绝对路径。03 必须在提升前确认原始 output 与真实 R 拼接 STAGE 的绝对路径逐字一致，逐层拒绝链接并核对文件类型和清单。不符即 adapter 2，不能提升。04 对照原始流与原 cwd 复算预期路径，单独检查提升后的实物。build.json 的 output 只存验证后的相对 STAGE；check 或无已验证输出时为 null。build.json 的 target 是请求的相对 TARGET，outputs.json 的 target、entry 仅在提升成功后填相对 TARGET 和实际入口（单页同 TARGET，目录追加 /index.html）。暂存位置不是交付入口。

C06 相对路径约束用于文件清单和结构化位置字段。原始流、诊断、argv、cwd（调用时 R 的真实绝对路径）、环境探测与异常原文可保留绝对位置，不改写原始字节。跨根复现时使用各自的 R 和经核验的安装位置重建调用，只比实际身份参数、相对输出和文件字节。原始日志中的路径差异保留并注明，不能据此豁免其他差异。

request、result 和七份记录的 schema 一律为 `m1.v1`。命令元数据增加必填 launchError（启动异常字符串或 null）。正常结束时 exit 是实际整数码，signal 和 launchError 为 null。启动失败时只有 launchError 非空，信号中止时只有 signal 为标准信号名，二者 exit 均为 null。命令元数据、空流或已捕获部分流照存。check/build 记录 exit 取命令 exit，未取得有效 CLI JSON 时 success、diagnostics、bytes 和 output 为 null。未尝试的阶段 command、exit 亦为 null，status=skipped，reason 指明原因。result.exit 只写 03 的判定，reproducibility.runExit 写 04 总判定。03 主进程本身未启动或被杀则由 04 保留外层调用的真实信号或异常，result 缺失，拒收，不补写 03 回执。

| build 调用示例 | 命令与阶段 | 03 result | 04 总判定 |
|---|---|---|---|
| check 内容错误 | exit=1，check fail，build skipped | toolkit，1 | 留证完整则 runExit=1，复现 skipped |
| check 启动失败 | exit=null，launchError 有值，check fail，build skipped | adapter，2 | runExit=2，复现 skipped |
| build 收到 SIGTERM | check pass，build interrupted，exit=null，signal=SIGTERM | adapter，2 | runExit=2，复现 interrupted |
| 成功后 04 发现仓外预览变化 | check、build 均 pass 且 exit=0 | null，0，保留原判 | protected-paths 和复现 fail，evidence，runExit=2，不交付 |

每份 status 和 errorSource 表示该项事实，跳过项的 errorSource 为 null。首跑全程成功但尚无同组对照时，复现记录 skipped、reason 记待复跑、peerRunId/peerInventoryDigest/equal 为 null、differences 为空数组、runExit=0，仅表示本次运行成功。复跑判定失败或 04 自身校验失败时复现记录 fail，errorSource=evidence，runExit=2。不可写或已封存的记录绝不补改。若 04 无法封存完整失败证据，外层调用者在事先核验、与 R 分离的仓外证据根下独占写 `<runId>/failure.json`，含 schema、runId、status=fail、errorSource=evidence、runExit=2、reason、lastStep 和 missing（缺件路径数组），附可回读日志，优先于残缺的运行内结论。连此处也写不入则将同一失败信息送外层 stderr，明确留证失败并阻断。

### 保护快照格式

04 先固定仓根、领域清单和外部核验来源。03 以适配器所在仓为准，拒绝请求重定向。请求 before 和结果 after 均为 Local。04 独立重采本地数据并增补外部与领域证据，protected-paths 的 before、after 均为 `{"local":Local,"external":映射}`。Local 逐项必填如下。

| 字段 | 类型及采集方法 |
|---|---|
| rootMode、entries | 根目录权限及全仓递归条目数组。只排除根下 .git，含空目录、隐藏、未跟踪、忽略项。条目固定为 path、type、mode、size、sha256，根本身不入数组。path 为仓根相对路径。mode 和 rootMode 均为 lstat 权限及特殊位的四位八进制字符串。type=file 用 F 的长度和摘要，dir 两值为 null，symlink 取 readlink 返回的原始链接文本字节长度与 SHA-256，禁止跟随。其他类型或扫描期间不稳定即拒收 |
| watch、absent | 04 据本仓边界列入关键路径及预期缺席目标的字符串数组 watch，03 保持原集合。absent 为 watch 中不在 entries 的路径。两数组和 entries 均按路径 UTF-8 字节排序去重，路径冲突拒收。新增路径即使未列入 watch 也由全树比较发现 |
| head、headRef、refs | git rev-parse HEAD 的完整对象号字符串，git symbolic-ref -q HEAD 的完整引用名（分离头为 null），git for-each-ref 的完整 refname 到 objectname 字符串映射。单值去命令末尾换行 |
| indexSha256、gitStatus | 在仓根以 GIT_OPTIONAL_LOCKS=0、LC_ALL=C 调用 Git。前者为 `git ls-files --stage -z` 完整 stdout 原始字节 SHA-256，含模式、对象号、stage 和路径。后者为 `git status --porcelain=v1 -z -uall --ignored=matching` 原始 stdout 的标准 Base64 字符串，无折行。保留两个原始流供复算 |

external 为固定保护项名到稳定只读证据 SHA-256 的映射。04 按领域逐项核对候选固定对象、历史记录、仓外预览、授权范围内调度等，保存来源、实际取值及核验依据。文件用原字节，树用 H({rootMode,entries})，状态用 H(固定字段对象)，采集时间另记。确认缺席的仓外路径以 H(null) 表示并附缺席证明，不可访问不能当缺席。前后键集合相同。04 逐项核对两端见证的来源和类型（kind），即使摘要相同，类型变化也须阻断，并在 protected-paths 的 reason 中记录保护项及前后类型。changes 列出变化字段的 RFC 6901 指针，数组变化报数组字段，按 UTF-8 字节升序去重，另附条目差分。

03 在调用前与调用后（build 在暂存后、提升前，失败亦尽力）独立重扫 Local，与请求前值比较。不一致或不能核实返回 adapter 2。04 独立检查两端 Local、03 回执、领域约束及 external，不得照抄 03。04 发现漂移或必需证据缺失返回 evidence 2，保留原判。03/04 夹具须分别覆盖新增文件与空目录、改链、chmod、相同 gitStatus 但不同暂存 blob、外部状态漂移和不可读取；外部变化由 04 拦截。05 运行时仓内没有可写例外。

#### 仓外调度与 Cloud 预览补充

**M1-04 方案 C 的所有者决定。** 本契约合并后，MAR、MBI 各自唯一的历史个人任务正式退出本次及后续 Toolkit 接入的运行时调度保护。仅限本仓领域模块已有 `AUTOMATION_ID_SHA256` 绑定的任务。历史暂停记录不证明现状，退役不证明平台已删除任务或撤销写权。仓库原有操作禁令继续有效，未来自动化须另行授权。

三条路径互斥。授权方通过同一仓外绝对路径 `TOOLKIT_AUTOMATION` 提供只读 JSON。04 在运行前后分别读取、校验并封存完整见证（MAR 的 automation、MBI 的 schedule），快照取 H(完整对象)，离线回读复核两端。缺件、混用、未知字段、来源或内容漂移均阻断，禁止自动降级、跳过或用 H(null) 代替。退役和已删除的 id 均取历史任务 ID 的 32 位小写十六进制 ASCII 字符串（去掉 MBI 档案的 `Automation_` 前缀），按原字节 SHA-256 与本仓固定值比对。原 ID、凭据与见证留在仓外受控位置。

- **退役**只收静态决定投影，恰含 id、status="retired"、scope="legacy-personal"、decision="owner-approved-m1-04-c"、deletionEvidence="unverified"。允许复用同一投影，无须历史删除回执、实时调度查询或新增核准指纹。禁止设置 `TOOLKIT_DELETION_SHA256`（含空值），禁止 approvedSha256、receipt 或 enabled。独立验收方须核对合并契约中的所有者决定、历史身份、适用范围与两端见证。投影和摘要只供核对一致性，不能签署或自行授予权限。
- **暂停**沿用仅含非空白字符串 id 和布尔值 enabled=false 的对象，不设置删除核准。旧证据仍可回读。
- **已删除**仅含 id、status="deleted" 和 receipt。receipt 仅含 source="scheduler"、event="deleted"、taskId、deletedAt 和 recordSha256。id 与 taskId 逐字相同。deletedAt 为合法且不晚于核验时刻的 UTC 秒 `YYYY-MM-DDTHH:MM:SSZ`。recordSha256 为调度方真实删除回执原字节的 64 位小写十六进制 SHA-256，拒绝空原件和占位值。

暂停和已删除两条兼容路径仍由授权只读采集方在运行前后分别核实同一任务的当时实况。独立验收方核对任务身份、权限范围、来源、两端采集时间与时效，记录和原件另存仓外。

仅已删除路径由独立授权核验方查验原件和两端完整权限下的权威缺席证据，经可信环境 `TOOLKIT_DELETION_SHA256` 提供核准的 H(完整已删除状态对象)。不得从待验输入自算自批。空列表、查询不可见或 404、权限不足、缺文件、删除许可和自行声明都不足以证明删除。两端将核准指纹另记在调度见证的 approvedSha256，封存后离线重验状态结构、历史身份、核准指纹和快照摘要。验收须再与仓外独立核准记录及原件核对。缺证或冲突均阻断。

其他保护项维持前后实时核验。主控在脚本外只读核对远端 main、候选、归档与冻结引用等，留存两端证据，缺证或漂移即停。本地引用不能代替远端实况。脚本不联网核实远端或调度，不操作任务。

本轮 Cloud 只保护当前工作区获准的仓外预览落点。采集前须独立核准并记录真实父目录和目标名，显式设 `TOOLKIT_CLOUD_PREVIEW_ROOT` 为该父目录、`TOOLKIT_PREVIEW` 为其直接子路径。两端读取前核对绝对路径、父目录及链接，拒绝逃逸和与仓库、运行根、失败根、缓存或浏览器可执行文件交叠。按原规则读取文件或树，仅在可枚举父目录确认目标缺席时附目录和缺失名称并取 H(null)。不得任造空路径或失败后改走旧路径。旧环境未设置该父目录变量时保留原行为。个人设备上的历史预览不在本次范围，不访问、不宣称已验证。

**存储契约。** 04 写 `R/evidence/` 下七份 JSON。每份必含 schema、runId、action、candidateId、buildId、status、errorSource、reason。除表中另注均为字符串。status 为 pass/fail/skipped/interrupted，reason 成功为空串，其他说明原因。未取得或阶段不适用的字段保留键用 null，未执行不得虚构 0 或通过。doctor 无两个业务 ID，check 可计算配方但无产物。以下分别列附加必填字段、来源和复核方式。

| 记录 | 字段及类型 | 生成和复核 |
|---|---|---|
| environment.json | locks、adapter、actual。actual 含 runtime 及 paths、cache、permissions 三个字符串到字符串的映射。runtime 固定键 os、arch、python、node、npm、cli、lds、mermaidCli、puppeteer、chromium、browserSha256、locale、timezone 为字符串，fonts、libraries 为名称到版本与摘要字符串的映射，sandbox 为布尔 | doctor 与实装探测，对照锁、浏览器及字体。无构图时 chromium、browserSha256、sandbox 为 null，fonts、libraries 为空映射 |
| inputs.json | origin 对象含 repository、baseCommit、archiveCommit、recordCommit、resourceRoot、lessonId、candidateId、kind（historical/new）字符串及 manifest（F，记录提交相对路径）。另有 files、sourceAfter 两份 F[]、inputDigest、mermaid 布尔 | 04 从独立固定来源核清单与全树，复算前后聚合及历史身份，和 03 回执对照。新课以批准的冻结清单代历史清单 |
| check.json、build.json（分别一份） | mode、render、target、command（元数据相对 R 路径）、exit 整数、diagnostics 对象数组、success 布尔、output 字符串、bytes 非负整数 | 各取对应 CLI 原始日志，核参、原码和 JSON。check 的 target 为 null。未调用时标 skipped，失败阶段依旧保留诊断 |
| outputs.json | target、entry（相对 R）、files（相对 product 的 F[]）、totalBytes 非负整数、inventoryDigest=H(files) | 04 从磁盘重新枚举、求和及核验隐藏清单，失败残片另记路径，不作有效输出 |
| reproducibility.json | peerRunId、peerInventoryDigest、equal 布尔、differences 路径数组、steps 字符串数组、runExit 整数、limitations 字符串数组 | 记录复装、取档、精确调用、回读步骤和未验项。首跑无对照记 skipped，复跑引用已封存首跑，核身份、环境、路径集合、长度及摘要，差异阻断，不回填首跑 |
| protected-paths.json | before、after 按上文完整快照格式，另有 changes 字符串数组 | 按本仓边界前后独立采集，比较文件与缺席集合、索引、引用及外部凭据，任何差异或不可核实均阻断 |
| commands/ | 03 写 `R/evidence/commands/NNN.json`，从 001 递增，每条含 stage、cwd、startedAt（UTC RFC3339）、argv 字符串数组、durationMs 非负整数、exit 整数、signal 字符串或 null、stdout 和 stderr（相对 R 的 F） | 同目录同前缀 .stdout、.stderr 保留原字节，含空流。04 核顺序、命令、完整性和返回值，异常也留存，不写凭据 |

04 校验所有记录间同一运行、来源、ID、命令、清单和退出关系。逐文件同盘临时写、同步后原子封存，交接时另附记录及原始流的完整 F[] 与摘要。崩溃或磁盘不足时保留已有证据，在可写隔离区记录缺件、异常和最后成功步骤，不补造。复验者从固定提交、经核验的包、锁和缓存建新 R，依 steps 与 argv 重放，比较相对清单，保留原运行。失败和成功证据均只读保留，不随升级或回退清除。

## C07 验收边界

按[验证矩阵 V01–V16](verification-matrix.md)逐项留证，并执行[本仓专业核验](domain-boundaries.md)。上游验收、试产记录、夹具、本仓实包联验和独立审查分别标明。缺证不通过。07 比较两仓同版契约、初始实现与测试、环境、产物、诊断及回退，解释差异。无未结 P0/P1、P2 有处置与复验、P3 记影响和接受情况、保护区零漂移才可提出 M2 准入建议。

## C08 显式选路、升级与恢复

M1 只通过 C04 显式进入隔离路径，原入口不变。环境问题回 02/03，内容或绑定问题退取档与专业核证，固定样本不可就地修补。仅页面问题隔离复现，交呈现维护者或上游，重建再审。原因不明先只读定位。不得静默切换、修改产物或替历史签字。

升级另核授权，完整保留旧五件、三锁、规范、环境和缓存、适配器、输入、证据、有效产物。新版本另建目录重做 C01–07，记录差异和批准组合。回退时停用新路径，恢复旧包和三锁及匹配环境，按锁复装并比较版本、诊断、输出和退出码。上游只演练过 rc.2 往返，正式前版回退未证。首接失败继续 legacy，按本仓首课说明恢复并核验证据、页面字节和原入口。原生新稿不能保证交给旧 Builder，保留冻结输入和最后合格预览，待授权修复。

中断时封存最后完整步骤、锁持有者、未决写入与证据。先核原执行者停止及在途效果，只读对账，结果不明即阻断。重核授权、基线、锁、内容与报告后从最早失效点用新 runId 续验，关联旧断点，禁止超时抢锁或复用半成品。

### 仅供 M2 评估的 D06、D07

仅 M2 明确批准后新课才可默认走 Toolkit。两仓保留各自存储，不迁移历史状态。统一语义为 Draft → Reviewed → Content Ready → Built → Verified → Delivered → Published。单一主控查授权、派工、按证据决策与存断点，不代做、代审。实质岗位、整改和复审用全新独立身份，任务区隔离，双审同快照互盲，分别封存后汇合。专业岗位与先修约束见本仓边界。

| 阶段 | 岗位、证据和状态方向 |
|---|---|
| S1–S3 | preflight 核权限、先修与选课，research/design 固定事实和目标，author 冻结原生输入为 Draft |
| S4–S5 | teaching/technical 双审，content-fix 整改，新席复核。同一候选的两席内容报告均有效、适用确定性内容检查通过且无开放 P0/P1 才到 Reviewed，双席均通过、P2 已处置、适用专业门禁及必要复审通过才到 Content Ready |
| S6–S7 | build 复现同一配方和输出后记 Built，functional/visual 双审同一实物，两席均通过、无开放 P0/P1、P2 已处置、适用专业复核和全部 S7 门禁通过才记 Verified。纯呈现问题交 page-fix 重建重审，源问题回 Draft，两类预算独立且恢复不清零 |
| S8 | delivery 独立核证，页面经 Verified 后主控按授权交付并留回执才记 Delivered，未发布。仅内容交付止于 Content Ready，另记范围和交付回执，明确 S6、S7 未执行。正式发布另核授权、事务与索引，由 release-check 独立回读一致才记 Published。调度另授权 |

运行阻塞、中断和学习进度独立记录。断点保留身份、依据、回执、预算和未决效果，失效按 C06/C08 回退。上述方向不修改现行七态之外的运行记录、选择器或授权判断。
