# MAR 单课生产的领域规则

按 V3 等级仅核验设计所需能力，不强制切案、复位等功能。涉及相应动态推演时，S3 明确场景、预测、分步反馈与复位，保留静态推演路径。S7 在实页检查答案默认隐藏、切案和复位清除旧状态、键盘焦点可达；支持自动播放时验证暂停和切到后台后停止推进。下载和承诺原件复制时逐字节核对。普通复制仅允许不改变语义的系统换行转换，行尾有教学意义时严格保真。

[单课生产契约](README.md)统一决定流程、派工、状态和回退。本页与[角色提示词](prompts.md)一起使用。日常按 README 的实验、派工和审验规则，仅取下表适用的专业检查，构建用 build-personal，页面由一席完成，共享问题按实际核心影响处理。历史控制器主控按以下索引把对应章节、检查和原件分给各席，按[记录契约](records.md)验收回执。课件任务只消费已核准的工程事实，不能批准阶段、修 Runtime、改 CI、创建 Issue、打标签或操作调度、个人工作区与归档。

## 选课和恢复

日常按 [V3 S1](README.md#日常生产v3) 核对[总纲 §4.1](../refactoring/03-Learning-System-V2-Plan.md)、[阶段路线](../curriculum/runtime-roadmap.md)、前课归档与生产交接。核实知识和必要练习材料覆盖，按课型查固定工程证据，不查个人完成情况。保持通用 Agent Runtime 主线。下列旧版选课及构建限制仅适用于历史恢复。

- `preflight` 对照最新 main、[STATUS](../../STATUS.md)、[课程入口](../course-v2/index.html)、[正式清单](../course-v2/manifest.json)、[知识映射](../course-v2/knowledge-map.json)及 [Learning Plan §2、§4](../refactoring/03-Learning-System-V2-Plan.md)，执行 [MAR 选课检查](../course-v2/pipeline.md#1-一次只准备一个单元)。核对目标 K ID 的局部范围、前置发布、上一课已讲内容、未完运行和候选。主控只选授权范围内符合顺序的一课。当前选择器仅返回阶段 Accepted 基线。新课即使有日增量验收、批准设计或固定历史证据，若未选出匹配基线和证据范围的单元，S1 即阻断，不得借用整阶段 SHA 或提前制作候选。
- 实现课按 [ADR-004](../architecture/adr/004-stage-baselines.md)、[工程交接](../architecture/engineering/pipeline.md#6-机器可检查交接)核对固定基线。R0 在仓库根运行 `python3 docs/architecture/engineering/check_handoff.py check docs/architecture/engineering/examples/r0-accepted.json` 并核对 ready 与 [Gate A 原件](../architecture/stages/R0-Acceptance.md)。后续阶段用对应交接及验收原件，不复用 R0 样例。理论、设计和复盘按[证据路线](../course-v2/pipeline.md#证据路线)查证。
- 同一授权、课号、版本和目标先核对运行记录，已交付且仍有效时直接回读。首课见 [L01 冻结基线](../acceptance/L01/README.md)。预览不推进选课顺序。遇旧版候选（如 [L01](../course-v2/l01-candidate/content.md)）且无有效新记录，从 S1 重新核证。旧 Reviewed 仅是历史事实，保留原文件、设计与审查记录。按 S2 重新研究设计，在获准隔离副本核对或修订源，S3 冻结为本次 Draft，重新双审和决策。不得传入旧判词、沿用历史摘要算法、补签、重复占号或直接构建。旧稿的开工 SHA、候选时态与当前用途不符时在源头处理。

## 专业门禁索引

| 任务 | 本仓判据与交接物 |
| --- | --- |
| `research` | 按[证据路线](../course-v2/pipeline.md#证据路线)核读原件，交主张与固定源码、调用关系、测试断言、Scenario、观测和限制的对应表。 |
| `design` | 用 Learning Plan §5–8 的课型、实验与理解标准和[教学规范](../../TEACHING-GUIDE.md)交设计稿，围绕同一文档助理问题解释机制、取舍、反例与迁移，区分运行图、知识依赖和实际调用。 |
| `author`、`content-fix` | 按[候选输入与检查](../course-v2/pipeline.md#2-写作-markdown-并检查来源与附件)和[渲染契约](../markdown-render-contract.md)交唯一正文、绑定及附件，重跑内容检查并交证据。 |
| `teaching`、`technical` | 按[阅读与专业门禁](../course-v2/pipeline.md#3-mar-阅读复核与质量门禁)分别交可见正文推演与逐条工程核验，覆盖[单元 Gate B](../../TEACHING-GUIDE.md#gate-b-教学质量检查)的适用内容项。 |
| `build` | 执行下方构建与静态回归，交独立离线 HTML 和可复核构建证据。 |
| `functional`、`visual` | 按[页面设计验收](../../DESIGN.md#7-生成者与设计验收)及单元 Gate B 核验真实页面，分别交操作与视觉证据。 |
| `page-fix` | 仅改获准的构建与呈现层输入，交差异、复现和回归证据。页面暴露的候选源问题（含绑定、图解）回内容环交 `content-fix`。禁止手改 HTML 产物。控件或共享资源缺陷超出范围时报告阻断。 |
| `delivery`、`release-check` | 交付席复算适用门禁和证据，核对正式区及个人进度未被提前改动。正式目标另核对[发布事务](../course-v2/pipeline.md#4-发布事务与-manifest-规则)与[授权](../refactoring/04-Refactoring-Roadmap.md)，发布后核验席回读实际结果。单元验收与阶段 Gate B 分开。 |

## 隔离构建（历史回退）

在仓库根按[本地构建与验证](../markdown-render-contract.md#本地构建与验证)准备散列锁定环境。以下 Bash 示例中，`py` 为该环境的 Python，`src` 为冻结的 `content.md`，`out` 为已授权且位于候选和 Git 工作区外的新建空目录。

```sh
set -eu
vendor=scripts/course_render/vendor
zip="$vendor/learning-design-system-0.3.0.zip"
node "$vendor/verify-vendor.mjs" "$vendor/vendor-lock.json" "$zip"
sha256sum "$vendor/vendor-lock.json" "$zip" scripts/course_render/requirements.txt
"$py" -m unittest discover -s scripts -p 'test_*.py' -v
"$py" scripts/build-course-preview.py --source "$src" --output "$out/preview.html"
"$py" scripts/build-course-preview.py --source "$src" --output "$out/repeat.html"
cmp "$out/preview.html" "$out/repeat.html"
sha256sum "$out/preview.html"
"$py" scripts/check-course-structure.py
"$py" docs/course-v2/course_map.py check
```

逐项记录版本、命令、退出码、正负例与正式区前后差异。检查跳过项和 C01–C06 覆盖，缺项须在隔离副本补验。页面两席对同一 `preview.html` 实测 C07、C08。现有 Builder 只生成预览。生产 CLI、正式发布链路与真实全流程验收的状态见 [STATUS](../../STATUS.md)。

## m2.v1

**MAR 迁移记录。** 第十一批日常已授权按工具锁使用 Toolkit，原 R06 对旧组合的历史判断不追改。配合[公共判定](README.md#m2v1)、[保护与恢复](records.md#m2v1)和[共用反例](tests.md#m2v1)阅读。

### 授权差分与保护登记

从 [M1 结项](https://github.com/linko-zhao/mini-agent-runtime/issues/42#issuecomment-8239286937)对应合并点 `5f714be22437306ecd6845c31ba22324b4bfc19e` 到 [本次 main](https://github.com/linko-zhao/mini-agent-runtime/commit/79d43d67cd9fcacb7d09aff019b9196986f0a784) 仅有以下获权教学差异。

- [PR 67](https://github.com/linko-zhao/mini-agent-runtime/pull/67) 新增 [design-decisions](../curriculum/design-decisions.md)、[learning-outcomes](../curriculum/learning-outcomes.md)、[runtime-roadmap](../curriculum/runtime-roadmap.md)、[velora-extension](../curriculum/velora-extension.md)，修改 [03 总纲](../refactoring/03-Learning-System-V2-Plan.md)。
- [PR 75](https://github.com/linko-zhao/mini-agent-runtime/pull/75) 调整前三篇与 03。获准设计不授予工程或生产资格。旧选择器仍读旧表，03 全文又是 [build_inputs](../../scripts/course_domain.py) 原件。04 恢复旧运行须回原检出，跨主线从 S1 重核，不替换批准。若只改变获权构建配方，从 S6 重建。

01 仅追加四份未来契约，其他对象以该 main 的 Git 树 `fdadb227f705ded55f213b4507b6a8655432d8e5` 和下表固定原件为准。下列本仓短摘要均为该树内对应路径 Git 对象前缀，核验取完整对象并另按 C06 留全量差分。[保护清单](toolkit/domain-boundaries.md)与 [WATCH、REFS 和固定值](../../scripts/toolkit_evidence_domain.py) 全部保留。04 核工作区，06 核转换前后及异常。未经授权漂移一律先停 S1，表内另列证据失效后的复核责任。

| 保护对象 | 权威依据与摘要 | 失效与处置 |
|---|---|---|
| Go、工程交接与治理 | go.mod a90255bf、cmd 1fb442e5、internal ae5c1360、integration dac17c9e、.github cb060e3f、docs/architecture b2d102fd、docs/refactoring 7756631a，含工程设计与验收。AGENTS、DESIGN、教学规范按固定树 | 02 核授权及 Gate A。工程事实变更 05 退 S2，不能为教学补改工程 |
| [STATUS](../../STATUS.md) 与入口 | STATUS a54e9400 含 R1 进度，docs/course-v2 dc77332c 含知识图、选择器、pipeline、index.html ea8ce081 和 [manifest](../course-v2/manifest.json) 2af720a7。正式发布为零，查 l01、l02、l02-candidate 实际缺席 | 02 重核映射与先修，10 核发布事务。工程、课程与个人进度互不推算 |
| 首课与审验 | docs/acceptance c76bea5e、l01-candidate 7137c356，[冻结清单](../acceptance/L01/baseline.json) 固定源、LDS ZIP、页面 SHA-256 及两身份 | 08 按原版本逐件核对，缺件先追原件，禁止拼版 |
| [L02 固定头](https://github.com/linko-zhao/mini-agent-runtime/pull/41) | `e7541a8424e99f5226642a5784c938617d3b64fc`，归档 `2be7ae3bcd87a1a87241938233193d371c57e796`。[原清单与身份](toolkit/evidence.md) 核 11 件、七份 Go，inputDigest 为 `114d73c3d9d3dd1758e328127ab2390f34e45ebc5606af14c1bd3949ba5657eb` | 03/06 取同源重核，任一件错拒冻或拒建，不改旧 candidateId |
| 归档与工具 | docs/course-archive 025469e4，两个 archive 分支指向按 REFS，另核 L01 冻结标签。scripts 5bc96c0f、tools/learning-toolkit 54468bcc、docs/production/toolkit 316849a4，含 CLI、Builder、适配器、LDS、锁。契约、记录、测试及依赖按固定树 | 04 核 refs 和规则，06 对照实装，07 复验页面。不移动归档或标签 |
| 仓外见证 | 按[外部证据](toolkit/evidence.md#未来联验的操作边界)查远端引用和候选状态、获权 Cloud 预览与进度，分别取文件 SHA-256 或树、对象的 H。旧零值仅限该次获权记录 | 06 两端实取，未知不得补零或当缺席，不访问个人设备。01 未采生产实时值 |
| 方案 C | 同一依据中的静态退役决定。历史任务 ID 的 SHA-256 为 `2ed9d9de1a494745598f57d0c9f1332018c5118ee9648b39e7b3ae6e0c51b30f` | 06 逐端验完整决定投影 H，缺证阻断。不得查询、推断删除、恢复或触发调度 |

### 领域准入与交接

1. **02 选择。** 现行 [course_map](../course-v2/course_map.py) 对首个未发布单元检查已发布先修、阶段 Accepted 和知识证据，受阻即停，不跳选。若仅缺工程交接，地图仍可返回 ready，[领域选择](../../scripts/course_domain.py) 另核 R0、ready 工程交接及对应 Gate A 后拒绝。空清单仍从 L01 开始，指定 L02 不能越序。新路按版本分流，自动与显式同判，空和非空清单均须回归。隔离判例中首个未发布实现单元所属阶段未 Accepted，后续独立实现单元已获权且 R0 证据与其他先修齐备。旧 next 返回 blocked，新 next 按表序可选后者，显式请求前者仍拒绝。重名旧号只按已授权映射定位隔离根，错路拒绝。正式发布仍查已发布先修。
2. **02 工程与学习图。** 逐阶段核 STATUS、Accepted 完整 SHA、ready 路径和 Gate A。目前仅 [R0](../architecture/stages/R0-Acceptance.md) `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 的已证局部可用。R1a 至 R7 仅规划，R8 无工程验收行，一律拒选为已实现。理论、增量与复盘另查批准原件。按 03 总纲复算 K0–K18 的首教、先修、迁移及局部 Scenario，19 点 30 边，去 K18 应余 18/29。基础 13 站到 R8，R3 先做 K6 内存暂停、审批绑定、去重恢复与 X05，R6 即使跳过 Multi-Agent 仍做有界并发和脱敏观测。
3. **03 冻结和 05 双审。** 旧路保留 Lesson AST、角色围栏、mar.scenario、渲染检查和再选流程。新路只重核原选择，以 Markdown、完整模块、逐行出处和附件保真。对照固定 Git blob，保留 Scenario ID、输入、预测、步骤、计数、状态快照、反馈、答案、实测或推演标识。错工程事实退 S2，漏附件退 S3。禁止将 Scripted 行为外推为 Driver。S5 只批准内容。
4. **07 专业与 08 首课。** [单元 Gate B](../../TEACHING-GUIDE.md#gate-b-教学质量检查) 逐项核讲义推导、源码原件、实验与理解迁移、独立双审复验、实页和适用交互。页面席与专业席按[M1 历史](toolkit/m1-review.md)重测 MAR-01–06，含刷新越标题、窄屏后退、改宽焦点、末列提示、末尾 LF 和图窗。四组合每轮 31 件的历史复现及 3 P2、3 P3 的隔离接受均不代签。L01 内容 1.0.0、LDS 0.3.0 的 mar39 S8 仅为冻结未发布预览。08 独核同版审验、I7/I11、八例窄屏、禁脚本、200% 及 K0/K1/K3 向 K1 消息协议迁移。证齐保留，局部呈现缺口建议局修，目标或基线失配建议重制，补证和改动另授权。原审计时真实交接尚未证明，后续补件见下条。
5. **09 次课。** 第七批按[内容授权与教学交接](L01-L02.md)分流。08 教学交接获独立确认并具备本次内容授权即可生产 L02 Markdown。07 约束适用的 HTML 建页与交付。已交接未发布可在其他条件齐备时备课。固定候选缺独立讲义章，不直接提升。新课按 X01A/B、X02、X04/05 验 U→P→T、CallID 相邻配对、重复提案不再读、读失败不入半组。错 ID、缺 T 仅作副本推演。独验陌生场景迁移，获权后另在副本验 L01 回退。
6. **10 阶段与发布。** 阶段 Gate B 另需 Gate A 后全阶段计划单元及知识覆盖，禁止以单元替代。复核 R8 文档研究 CLI 与工程评审服务两个仓外消费者三版逐版同库同摘要、正常与故障、兼容升级、拦截及回退判据。Velora P0–P7 仅能单向依赖通用 Runtime，不能替代消费者或注入业务。上述是毕业设计，未提前验证。另核[发布](../course-v2/pipeline.md)授权及正式页、入口、manifest、证据与 STATUS 同事务、独立回读。

### M2-R06 维护方裁定单

依据[工程路线](../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链)、[只读 Profile 历史候选](../course-archive/main-2026-12-14/course-v2/toolkit-profile/README.md)和 STATUS。以下仅为 m2.v1 对 Toolkit 1.0.0 的建议，六项均待 **MAR 维护方**逐项书面裁定。需留责任人、日期、版本、适用范围、结论依据及补证条件。01 文档授权、R06 设计选择、AI 意见或 CLI 成功均不构成裁定。

| 原条件与当前能力 | 推荐结论及依据 | 责任任务、补证与未裁定限制 |
|---|---|---|
| Profile 只读，现仅归档引用 | 等效替代为 MAR 只读映射，直接查权威原件 | 02 验同版选课、06 验只读差分。BLOCKED，不认接口等效 |
| 历史 Worker 隔离，现无此生产服务 | 等效替代为 Codex 主控与全新执行席，保留独立工作区 | 05 留任务身份、权限与隔离证据。BLOCKED，不认历史派工兼容 |
| 通用 Reviewer，现有检查只验证转换输入 | 等效替代为 S4 教学与技术双审，保留确定性校验 | 05 留盲审、反例与复验凭证。BLOCKED，不以 CLI 代审 |
| MAR 专业门禁，Toolkit 不判 Runtime | 保留领域原件核对与 S7 专业独验 | 07 复算 Scenario 与 Gate B，09 实课复验。BLOCKED，不签专业通过 |
| 离线、键盘、无障碍，M1 仅样本 | 保留 S7 真实浏览器验收 | 07 留焦点、缩放、禁脚本与离线轨迹，09 重核。BLOCKED，不认实页达标 |
| 固定工具组合，M1 仅隔离锁 | 保留固定组合，以发行锁、LDS、环境和适配器为凭 | 06 核维护方批准组合、命令、结果、未测与回退，09 重验。BLOCKED，不启用新链 |

若六项获明确书面批准且与工程路线相容，只解除本裁定缺口。06、07、09 逐段核各自授权与实测，首接及每次升级单独批准，缺权即停。若需修改工程路线，由 MAR 维护方另授权路线变更并复审。此前 01 及共同结项 BLOCKED，禁止放行后继，不恢复 Worker 或 Reviewer CLI。

### S1 只读重核接口

按[维护方 R06 裁定](https://github.com/linko-zhao/mini-agent-runtime/issues/77#issuecomment-8247860814)直接读取领域原件。旧入口和课号规则照旧。只有授权显式指定 `contract=m2.v1` 才用 `course_domain.select(repo, lesson, authorization, context=..., selection=...)`。本接口不查远端、不申请锁、不写目录、不生产内容或签发凭据。

- `course_map.projection(root)` 从 03 总纲、路线表派生 MAR v3 单元、首教、迁移、局部场景及证据要求。`electives=False` 去掉 K18 和选修目录。Lab、Opt 条目为设计投影。容量以获权片段数计，`parts` 按表序列单元与从 1 起的段号。`legacy_lookup` 按旧版与旧号反查各段。退役号登记在 `retired`。新增映射须重新核权。R0 只接受已核 SHA 和原件范围，L06 复盘等非实现课另核单元范围、原件提交、审批记录摘要及文件摘要。
- 授权固定命名空间、main、baseline、门禁适用目标、五区、课件白名单及逐课隔离根 `resources`。按 C06 的 H 对全图取 `mappingDigest`。课件 ID 与旧号同名时须完整对应。只读 `context` 提供 graph、main、gateVersion、lock、runId、engineering、facts 和 states。共同夹具 C/g1 仅演示隔离输入，MAR 使用 `mini-agent-runtime`。示例见 [fixture](../../scripts/m2_test_selection.py)。
- 调用方按同版原件先验真，传入已核凭据的 SHA-256。未验、过期、PARTIAL 和缺失均不得提供通过凭据。`facts` 按知识键或单元键分列 knowledge、handoff、practice、publish。拆段续制另取 `segments[单元:前段号]`。个人进度不作为隐含先修。`states[lessonId]` 绑定课程、版本和目标，按轴给出审批、原件、签核、练习、迁移、页面与交付证据。授权内的环境和锁由调用方逐次重核。无签发或继承审批功能。
- 先预留小写 UUIDv4 作为 runId 并传入 context。新选只取授权内目标未达且当前可推进的首课。内容尚未达标时允许续制，内容达标而建页条件不足时跳过。持锁重核时锁、context 与固定快照的 runId 须相同。无结果返回空 selection 及逐课 rejected。原锁恢复须传原 selection，改课、身份漂移或先修失效退 S1。只更新 qualifications。进阶或高级按 enter 指定课件，授权与 context 须绑定相同的基础 checkpoint（unitId、snapshot、isolation）。完成、失败或中止均先由隔离执行方封存改动、回到原快照并复验，再由 `return_to_base` 核对快照与隔离、正常、故障凭据。返回的断点不含选修改动。

v3 的单元及选修键绑定已批准的 03 总纲和路线表两份原件的完整 SHA-256，任一原件变化均须重新核准。局部引入只需相应阶段的知识，mastery 按完整主题图另核，逐站可达不构成工程验收。授权可细分单元并相应扩展旧号范围，合并仍逐项核原先修。资源目录须使用主仓基线和当前树均未占用的新顶层路径，避开全部保护区。
