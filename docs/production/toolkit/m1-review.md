# MAR M1-07 · 跨仓复审与准入建议

**建议 MAR 准入 M2，暂缓生产切换。** 固定范围内两仓均有独立审查、整改复验及验收依据。未见未结 P0/P1 或未经授权的契约偏移。准入对象限本仓 S1–S8 接入工作，前提是本轮独立复审通过、M1 经确认收尾、固定基线与风险处置仍有效且另获 M2 授权。页面仍有六项 P2、七项 P3（按两仓 06 登记计数），恢复方法仅支持隔离样本。现行生产最早在 **S1** 就不能以 L02 续课。L01 教学交接资格待独立复核，发布先修未满足，共享工具接入条件也尚未满足。

本报告仅回应 [MAR #49](https://github.com/linko-zhao/mini-agent-runtime/issues/49)。[总跟踪 #42](https://github.com/linko-zhao/mini-agent-runtime/issues/42) 的 #43–48 和 [MBI #26](https://github.com/linko-zhao/modern-backend-infrastructure/issues/26) 的 #27–32 均已按完成关闭，#48、MBI #32 两项依赖已解除。只读对仓，未取对仓 07 成果。此建议待本轮独立复审及所有者决策，不签 M1 收尾或 M2 执行。legacy 默认不变，不升级任何候选或状态，不授权切换、制作、发布或调度。

## 固定范围和复核路径

从两仓首轮前主线到 06 合并树，按第一父链核 PR 元数据、第二父提交、逐次差分及全树（含 ZIP）。[MAR 范围](https://github.com/linko-zhao/mini-agent-runtime/compare/c51df8b27774550deee9763c81d5916a648cc979...90e8f884829d77e87c64c3d3e43eae9766a26006) 和 [MBI 范围](https://github.com/linko-zhao/modern-backend-infrastructure/compare/3672bdedd06860b6efdc70f0aec021a6d1dceacab485f6f3d0ac3a6ae581ebfd...e8af6d09d3a0103e07de99b98006389fef9f74b668a1f01258d3ac6d886638be) 各净增 27 件，限本目录 9 件、`tools/learning-toolkit/` 7 件、`scripts/` 的 Toolkit 实现和测试 11 件。19 件同字节，差异限领域模块与测试、领域边界、取证说明及两轮报告与索引。04 原 PR 并行于 03，合并树相对送审头仅多已验 03 三件，其余七次各自与送审树相同。本次仅新增本报告。

下表为本轮回读的历史结论。PR 后列合并提交前缀。历史独立验收、跨仓复审及可得的分仓审查和复审记录按对应送审版本核对，失败版不享用后继通过结论。01 的独立性依据为分仓验收和跨仓复审，未凭 Issue 勾选推断。

|阶段|MAR|MBI|独立审验、整改和剩余条件|
|---|---|---|---|
|01|#50 `3756f212a633`|#34 `c8598ae9b62f`|补保护快照、路径、异常与双席门禁，MBI 明确外部取证来源。MAR 引源 P3 据正式发行说明复核关闭。只验设计，首表与历史导航风险转 06。|
|02|#51 `81a4db2a7f3d`|#35 `f2c29f1b706d`|两仓说明类 P3 复审关闭，区分缺包、错包、退出码，核构图节点与中文样图。首装、搬移、离线复装通过。|
|03|#52 `95435d4e6921`|#36 `292d638e819b`|首审未过。工作树及 Git 目录漏防、日志写入目录绑定两项追加 P0，来源、诊断、实时信号、硬链接用例四项 P2 和 doctor 覆盖 P3 均经整改复审。两种 Git 对象格式各 21/21，另有实包合成正负例。|
|04|#53 `2f636559e7a1`|#37 `dbf6a767e28f`|根隔离 P0，回执丢失、外层流失败、空 peer、残留 stage 等按较高等级 P1 复验。短对象号、错误归因、中断、工具重读失败、早期缺流掩盖后续命令及缺目录误记跳过等 P2，空 file 和异次声明 P3 均整改。MBI 首验 A01 失败后两端再修，最终证据测试 31/31、33/33。|
|04 兼容|#54 `c29b84e82c15`|#38 `491b334b602f`|Cloud 预览同摘要换类型漏报（MAR P0、MBI P1）初审失败。增加来源、类型复核及 `test_preview_kind_with_equal_digests`，复审关闭，37/37、40/40。保留暂停和独立核准删除的不同举证要求。|
|04 方案 C|#55 `bb7a8553fcf9`|#39 `34808ac2f74b`|所有者批准的单项历史任务静态退役投影，复核错误身份、混用删除凭据及降级均拒收，40/40、43/43。无平台删除或写权结论。|
|05|#56 `bb9e2f12d0b9`|#40 `eb82dfd38bfc`|独立验收与跨审通过。保留跨审环境 P3（03/04 的 Git 环境继承不同，可能安全拒收），由环境席用独占副本、空 HOME、固定 PATH 对齐原流。MAR-RV-01 P3 仅首次浏览器预检缺完整双流和精确原码，接受补记的局限，后续预检同录双流及退出码。正式八轮各有独立凭据。|
|06|#65 `90e8f884829d`|#54 `e8af6d09d3a0`|功能、视觉、专业、故障、回退分别留证，分仓审查、独立验收与跨审附限制接受。页面取 05 首轮搬移件，专业另取第二轮，06 新双轮核同字节。初测离线标记、缩放重置、下载或选区取证失误以修正后复测为据，保留首败。|

### 实现与实物复算

- 以 [MAR 03 首稿](https://github.com/linko-zhao/mini-agent-runtime/commit/43fe089aa623c0e7937d773572e63249fb9c5cae) 和 [MBI 首稿](https://github.com/linko-zhao/modern-backend-infrastructure/commit/e60350d8e276ccf6bc403f08d6c23ff9e28f7791048a36739c08f6f49f24a6f9) 分别取 `scripts/toolkit_adapter.py`、`test_toolkit_adapter.py`。首稿 SHA-256 前缀依次为 `226c73b3904e / ad8636d810c4`、`14b71d3323bb / bcda0b2a73ec`。MAR 允许 40 或 64 位且未限清单对象类型，MBI 要求与 HEAD 同长、清单为 blob，另多一项缩写拒绝测试（14 对 15）。整改头 `6077e633930f / 4aa25921ca07`、首次合并和当前两树的[实现](../../../scripts/toolkit_adapter.py)及[测试](../../../scripts/test_toolkit_adapter.py)均为 `a0f496ddc748 / 6a142709e81f`。D01 交付基线一致，首稿偏差已消除。
- 固定 [MAR 05](https://github.com/linko-zhao/mini-agent-runtime/blob/bb9e2f12d0b9c48fad7b7ed5e22cd1797add4ea1/docs/production/toolkit/reproduction.json)、[06](https://github.com/linko-zhao/mini-agent-runtime/blob/90e8f884829d77e87c64c3d3e43eae9766a26006/docs/production/toolkit/acceptance.json) 与 [MBI 05](https://github.com/linko-zhao/modern-backend-infrastructure/blob/eb82dfd38bfc6af615880a6a0d3dcc0f1ab9a9ce7c7a61fe72dc6bd15376c2f9/docs/production/toolkit/reproduction.json)、[06](https://github.com/linko-zhao/modern-backend-infrastructure/blob/e8af6d09d3a0103e07de99b98006389fef9f74b668a1f01258d3ac6d886638be/docs/production/toolkit/acceptance.json)，06 索引摘要前缀 `1e2e713b5efa / 061c516fccd1`。获权后按 06 的 `reproductionSha256`、`reports` 与各组 `sampleRunId` 回查 05，按各轮 `runId` 定位原件。先核主控清单、封条和回执，再流读归档。摘要用于核完整性，岗位独立性另查报告和交接。
- 本席用 `git ls-tree -r`、`git show` 和独立只读脚本核两版输入树与清单、发行原件、旧首课正文、HTML 和 LDS ZIP。实核每仓两批各八次，共 32 个不同 UUIDv4，各份 handoff 与所列 35 件的长度和摘要、四条命令元数据、输入与产物全清单、配方、同组 peer 和保护前后值均相符。首轮 skipped，次轮 equal 且差分空。以下按普通单页、普通目录、增强单页、增强目录列每轮件数和复算的 `buildId / H(files)` 前缀。

|组合|MAR|MBI|
|---|---|---|
|Plain single|1 · `3755d633ae8c / e7865b979c56`|1 · `2756add8be91 / 91b246823eb3`|
|Plain directory|14 · `f21fb466c254 / be8701644106`|37 · `29a088c17954 / 204220ea639d`|
|Enhanced single|1 · `9d53a8b38de1 / 9fa51b252b7b`|1 · `f8072fe2d400 / aa3208192c36`|
|Enhanced directory|15 · `1e1b412261cc / 2643c52fbb50`|38 · `751cdcbe2f05 / fdbaaf9597b8`|

## 契约对照

按[接入契约](integration-contract.md)与[验证矩阵](verification-matrix.md)编号，区别于旧渲染器检查。A 表示公共一致，B 表示独立实现或取证等效，C 表示必要领域差异，D 表示未经授权的偏移。D 须退责任仓整改，本次未见未处理的 D。D01–D07 均沿用方案 B，后面三项只评影响。

|契约与决策|MAR|MBI|分类、责任与处置|
|---|---|---|---|
|C01 D02 工具|[发行锁](../../../tools/learning-toolkit/toolkit.lock.json) `e56653c6fe44`，项目与消费锁 `8cfc920d05db / bfa11e92a780`|三件及相对 file 依赖相同，独立项目|A 工具维护者只取核准正式包，坏包、坏缓存停装，禁全局回落。|
|C02 D02 规范|[作者规范](../../../tools/learning-toolkit/authoring/learning-toolkit-authoring-1.0.md) 1.0 `a46230ed7483`|发行独立件、包内及两仓原件相同|A 规范席隔离试产同版 `7ee0b18f`，重审章节精确绑定、Mermaid 限制、可信脚本整页权限和许可，异摘要须重验再批准。|
|C03 D01/03 输入|[#41 固定记录](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/input.json)，取档 `2be7ae3bcd87`，11 件|[#25 固定记录](https://github.com/linko-zhao/modern-backend-infrastructure/blob/0a0b525740eaf89c1c5f01e13e4c2accc88e0fcedb328bf8a6284568264d6137/docs/acceptance/01B/toolkit-38.md)，取档 `d2f5648d239f`，33 件|C 取档席只收原生 content.md、显式可选 render.json 与资源。管理记录另存，连 Plain 也先验全量。两 Draft 头未换样，漂移即停。|
|C04 D01 调用|[适配器](adapter.md) doctor 可选 --mermaid，check/build 必带 --input、--mode，可选 --render，build 另带 --output|同 m1.v1、本地 .bin 公开 CLI 参数数组，先预检、核源、check，再 build、盘点、复核|A 两仓各维护。失败停止，保留原始流与归因，禁手改 HTML、调用内部模块或接生产默认。|
|C05 D03/04 输出|增强主单页 SHA-256 前缀 `9f4ab0f01ba5`|增强主单页 `c423915f700b`|B 构建席限独占仓外根，stage 无覆盖提升至 product，单页 lesson.html 或目录 lesson/index.html。目录整体按需交付，失败封存，保留旧版。|
|C06 D01/06 身份|历史 candidateId / inputDigest 为 `e6a0d7346bb9 / 114d73c3d9d3`，base 为 02 主线|分别 `bb820ce6cbea / 1b7f1acb6c12`，base 为历史课程起点，另核 42 件教学快照|C 来源与实际 Local.head 分记。证据席按同一算法复算，缺证拒收，历史审批不转移。|
|C07 D05/07 验收|Gate A、知识与 Scenario、单元和阶段 Gate B 分判|T01–14、适用 D01–10、K 与 L1–3 分判|C 公共页面和领域专业席分审，不能互代。教学前置回本仓复核。|
|C08 D04/06/07 恢复|Python 旧链，L01 v030|Node 旧链，01A v030|B 恢复席停新路，先核最后完整预览、旧锁和环境，按 V16 回读。原生稿另候修复，禁止自动改送旧链。|

[身份实现](../../../scripts/toolkit_evidence.py)与[回执校验](../../../scripts/toolkit_evidence_receipt.py)相同。H 为 C06 排键紧凑 UTF-8 JSON 的 SHA-256。NFC 相对路径按 UTF-8 字节排序，每件记路径、长度、原始摘要。新候选 ID 与输入摘要均为 `H({schema: candidate.v1, files})`，现入口仅收固定历史样本。build.v1 另绑定两身份、mode、render 及三锁、适配器、实测 runtime，排除绝对位置、时间和输出。每次换 runId。以 environment、inputs、check、build、outputs、reproducibility、protected-paths 七份记录和 commands 原流核回执，配方相同仍须另比产品。

## 公共验收对照

历史实测详见 [MAR 05](reproduction.md)、[06](acceptance.md) 和 [MBI 05](https://github.com/linko-zhao/modern-backend-infrastructure/blob/eb82dfd38bfc6af615880a6a0d3dcc0f1ab9a9ce7c7a61fe72dc6bd15376c2f9/docs/production/toolkit/reproduction.md)、[06](https://github.com/linko-zhao/modern-backend-infrastructure/blob/e8af6d09d3a0103e07de99b98006389fef9f74b668a1f01258d3ac6d886638be/docs/production/toolkit/acceptance.md)同编号。页面项为回读历史观察，含下节例外。

|项|MAR|MBI|分类、责任与处置|
|---|---|---|---|
|V01 发行|[正式 v1.0.0](https://github.com/linko-zhao/learning-toolkit/releases/tag/v1.0.0) 五件，清单 `dbfce02ec469`、包 `0b2602b0dd5c`，包内 31 件 152452 字节|同发行 `9ee87a14b352` 与构建 `b2b59e271805`，记录同树 `7875aaf93a15`|A 工具席核名称、大小、摘要及包清单，错件隔离。上游[试产](https://github.com/linko-zhao/learning-toolkit/issues/38)和[正式验收](https://github.com/linko-zhao/learning-toolkit/issues/46#issuecomment-8137729283)仅作参照。|
|V02 安装|Debian 13 x86_64，Node 22.13.0 / npm 10.9.2，CLI 1.0.0、LDS 0.3.0，实装 295|同版，Mermaid CLI 12.2.0、Puppeteer 25.19.0、Chrome 158.0.8127.88、Noto CJK|A 环境席按锁禁脚本离线重装。普通免浏览器，图稿缺沙箱或字体先修环境。|
|V03 输入|SHA256SUMS 11/11，七 Go 对固定提交|inputs.sha256 33/33，教学快照另加研究、实验说明及七 labs|C 取档席核两树模式、路径和字节。增删改、越界重取。|
|V04 普通|两形态静态三题及原件|讲义、答案、诊断卡可读|C 构建席不传 render，无配置和旁置坏配置对照同字节。静态缺口退作者。|
|V05 增强|7 预览、1 折叠、1 工作台|20 预览、3 折叠、1 工作台|C 绑定席核唯一目标，冲突 BINDING_CONFLICT 1，禁止暗转 Plain。|
|V06 形态|单页自含，目录 14/15 件|同，目录 37/38 件|B 构建席连隐藏清单与相对资源整组核，缺件重建。|
|V07 重复|05、06 各双轮，每轮 31/31|同批次每轮 77/77|A 复现席核 check/build 均 0、无诊断，同组产物一致，绝对 stage 路径随运行变化，差异停验。|
|V08 离线|中文空格路径搬移，32 格，首读 108 项本地或内嵌|同样 32 格，无隐式外联|B 功能席 CDP 离线 file://，四组 × 320/390/768/1440 × 脚本两态，外联阻断。|
|V09 降级|每格 108 块，禁脚本可作答|214 处文字及两图，可查卡|C 功能、专业席另测禁动态执行和单实例失败，失效须局限本实例，静态断裂退内容。|
|V10 导航|键盘目录 448、答案 96，展开历史有错位|逐格 DOM 激活共 1056，另测键盘，F01 留险|B 导航维护人复测片段、标题和焦点，见 P2。|
|V11 图示|440×967，关闭返回 32 次|自然 536×895 与 880×1359，关闭返回 64 次|B 视觉席验原始、适屏、双轴与返回，首图取整差小于 1 px，图名另记。|
|V12 下载|7×32，224/224|29×32，928/928|C 功能席逐项点击、空目录核原名及字节，错件停交。|
|V13 源码与工作台|112 次预览，三案 48 路径|320 段预览及正文 256 段，三案 96 轮|C 专业席核预测、换案、复位及静态对照，复制例外另记。|
|V14 滚动|2644 纵向采样、480 局部|5780 纵向、1184 局部|B 视觉席各 32 格常规及原生 200%，回读倍率 2，固定宽无整页横溢。跨宽与长目录须复验。|
|V15 失败|61/61，31 件哨兵前后 228 对|64/64，77 件哨兵前后 231 对|B 故障席核错包、缺件、越界、同目标持锁再入、拒写、启动和信号。旧版不变，缺证另建运行。|
|V16 许可及回退|恢复 5118 件。仅导出文件缺 Git 来源首败，固定检出重建 L01 与 `4cbadc5450d0` 相同|先恢复旧两卷再覆盖五卷，2089 件，重建校验 01A 与 `4d9b9b8cb7d4` 相同|B 恢复席断网查首课八案/五案。各四入口第 7–46 行 MIT 注释 1657 字节。保留 LICENSE、LDS、NOTICE 与素材限制，缺许可停交，不另分发组件。|

**异常与保护。** 03 原始诊断须含 severity、code、message、file（仅 USAGE 可空），位置为正行列或 target，可兼有。成功 0 可带 warning，内容错 toolkit 1，运行错 toolkit 2。缺引用 MISSING_RESOURCE 1 停 build，冻结后删件、错锁或提升拒写为 adapter 2，CLI 原码另存。启动异常或信号保留 null 原码和已有流。04 缺流、错版、证据写失败或漂移按 evidence 2 阻断，不将已执行阶段改写成跳过。详见 [03](adapter.md) 与 [04](evidence.md)。

两批逐轮保护前后相同。03/04 查全树（含忽略项、空目录、模式、链接文本）、缺席集、索引、引用和状态。MAR 核工程、知识映射、清单、两归档分支、冻结首课和授权零进度，不从发布量推算。MBI 核课序、content/STATUS、根索引、拓扑与 npm 根依赖，外部另核 #25，不采学习进度。主控另核远端与固定候选。Cloud 仅核准仓外目标，缺席须举证。automation / schedule 仍必填，方案 C 核退役决定，不能由查无记录推断删除。上述保护对象在主线差分中未见越界变更。

## 页面残留和复验责任

以下沿用两仓 06 的缺陷编号、等级及隔离范围，**均未修复**。当次恢复不计整改。学习受阻、数据丢失、无法恢复或硬门禁不明时停验升级，获权修订后用新实物复测受影响组合并保留初测。

|登记项|影响、恢复依据和复验|
|---|---|
|MAR-01 P2|增强两版展开七源码与答案，选配对实验及复跑章，后退前进再刷。开脚本 8/8 越标题，等 1250 ms 仍复现，320 顶距 −1423.84 px，重选 16/16 恢复。工具页面席复测四宽、两脚本态、即刷及稳定刷新，要求标题可见且脚本移焦正确。上游禁脚本即刷 5/6 本次另测 6/6，保留时序风险。|
|MAR-02 P2|回页首选章再后退，三档窄宽 12/12 回目录，可能错读；不先回目录 16/16 正常，新开深链 32/32 恢复。页面席对照两路径及 1440 宽核历史位置、片段、焦点。|
|MBI-01 P2|历史 F01 上游 64/64 不抵扣。320/1440 下从验收题到讲义到源码，后退、前进、刷、重选源码再后退。初次前进与刷新正常，增强再退 8/8 错位，重选讲义或新开可恢复。Toolkit/LDS 导航席按 350/1250 ms、两形态、两脚本态复验，含逐步 Tab、普通版焦点和新开双深链。|
|MBI-02 P2|长章到 78% 和页尾时目录高亮出界，目录内滚找回。页面席复测 1200/1440/1600、收展及 200%，活动项可见且正文焦点稳定。MAR 同测未见。|
|MAR-03、MBI-03 P2|两增强形态 1/4 步从 320×640 到 1440×850，焦点顶距各 −1083.11、−2913.48 px，步骤仍在，Tab 后反向 Tab 可恢复。页面及各仓工作台作者复测三案、宽窄往返、字号、200% 和双向 Tab，焦点应保持可见且不抢滚动。|
|MAR-04、MBI-04 P3|隐藏滚动条时首表末列易漏。键盘分别可达 915/607 px，接受发现性限制。页面席补提示后查 320 首尾与焦点。|
|MAR-05、MBI-05 P3|手动整段少末尾 LF，分别 112/112、160/320，接受以原件下载保真。源码预览席分开复测选区、默认权限回退、获权复制按钮和下载字节。|
|MAR-06、MBI-06 P3|图窗泛称 Mermaid 图示，窄屏字小。暂用原图和邻文。作者与页面席补具体图名和来源后查两态窄屏。|
|MBI-07 P3|工作台直接写颜色值，增加维护成本，主操作 9.59:1、焦点 7.22:1。暂留，工作台与页面席统一令牌后复测各状态。|

## MAR 最早失效点与恢复

[STATUS](../../../STATUS.md)、[知识映射](../../course-v2/knowledge-map.json)及[课序](../../refactoring/03-Learning-System-V2-Plan.md)仅支持 R0 Accepted。[Gate A](../../architecture/stages/R0-Acceptance.md) 固定 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。七份 Go 与之逐件相同。06 专业席用 Go 1.27.4 实跑普通、race、vet 及详细测试，均退出 0。X01A/B、X02、X04/05 分辨第二轮 U→P→T、c1 相邻配对、F 只入最终历史，正常与直答尝试 2/1、1/0，重复提案不再读，超预算或读失败不入半组。错 c2、缺 T 为副本推演，Scripted 可接受的双空等反例不能外推 Driver。L02 没有独立讲义章，[单元 Gate B](../../../TEACHING-GUIDE.md) 的讲解、实验、理解、页面与证据仍待验。阶段 Gate B 另需全部计划单元及知识覆盖，R1 不推进。

对仓 W01 01A 已 Verified、冻结未发布，32 周 A/B/C 和 K01 衔接仍须核提交前后时间线与独立读窗口，发布 0/96。Source v1 的 status 与进度表、来源及审查记录仍耦合。01B 工作台 L1 三案含未知，L2 两批 7+10 发，B1 五组保留缺口，B2 首次均 504，before 回滚后首读 0/0，after 提交后首读 1/1，补采不回填。L3 仅历史引用。Plain 缺默认折叠遮答，T10/11、T12 及适用 D 和旧模板差异交对仓判定。

[现行选择器](../../../scripts/course_domain.py)仅选首个符合条件的未发布课，前置须已发布。[manifest](../../course-v2/manifest.json) 为空，按规则仍从 L01 开始。指定 L02 也不越序。[L01](../../acceptance/L01/baseline.json) 1.0.0 / LDS 0.3.0 的 mar39 第三轮 S8 只交付预览。[交付报告](../../acceptance/L01/v030/reports/delivery-f45ab94efb03.json) 仍有 I7 图字过小和 I11 静态表断词两项 P2，页面 3/3，试样未消除，现靠原尺寸与局部滚动。D05 若另获授权，教学和技术席须复核同版候选、页面双审、交付原件、K0/K1/K3 到 K1 的实际迁移及八例在窄屏、禁脚本和 200% 下的可读性。未签资格，不以旧 Reviewed、冻结或 S8 代替发布先修。

按[生产契约](../README.md)、[领域规则](../domain.md)和[记录契约](../records.md)判最早失效。D06 七态仅作语义对照，各仓独立存证，不迁旧判词。D07 唯一主控依证决策，实质岗位、整改和复验均用全新独立席，双审同快照互盲、分别封存。

|阶段|失效和责任|
|---|---|
|S1|主控与预检席重核授权、主线、规则、先修、ready 交接和 Gate A。任一变更退此。[Roadmap](../../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 要求首接及每次升级独立批准组合，现行只读 Profile 与通用审查条件未由公开 CLI 证明，须 MAR 维护者裁定适用性并验专业及无障碍证据。|
|S2|研究、设计席重核固定工程事实、源码与 Scenario、学习目标，缺据先补研究。|
|S3|作者按获准输入冻结 Draft。现行 Lesson AST、角色围栏、附件和 mar.scenario 与原生配置不兼容。正文、来源、附件、绑定变化退 Draft，作废下游。|
|S4|教学、技术席同版双审，确定性内容检查通过且无开放 P0/P1 才可 Reviewed。缺席或错版重派。|
|S5|主控核双通过、P2 处置、专业门禁与必要复审后才可 Content Ready。源问题由 content-fix 修后重新冻结双审。|
|S6|构建席核锁、环境、同配方双构建与实物才可 Built。旧 preview/repeat 和 pageId 不由 buildId 替代。纯构建变更从此重建。|
|S7|功能、视觉席对同一真实离线页面双审。仅验证环境变重做相应检查，呈现问题由 page-fix 修输入回 S6，重做双审。无开放 P0/P1，P2 已尝试修复并复核残留且适用硬门禁全过才可 Verified。|
|S8|delivery 独立复算，主控交付页面有回执才可 Delivered。仅内容止于 Content Ready，注明 S6/7 未做。发布另核目标、授权和正式链，按[发布事务](../../course-v2/pipeline.md)复查已发布先修、Accepted SHA、Scenario、附件及 Gate B，同提交核正式页、入口、清单、证据与 STATUS，经 release-check 回读才可 Published。调度另核权。|

先停写并只读对账未决效果。同键一致只回读，部分写入、冲突或不明即阻断。确认原执行者停止、无在途写入后才可交接锁。重验断点、身份、授权和回执，内容与页面各默认三轮，恢复不清零。仅复用仍有效的同版证据，无有效旧断点回 S1。Toolkit 失败保留两套原件与锁、日志和最后完整预览，另启新 UUID，禁止抢锁续用半成品。

**未验边界。** 本轮抽查了历史导航、改宽坐标、Go 和实验复算日志及故障测试记录，未重跑安装、构建、浏览器、Go、实验或选课。未独立重放全部截图、旧 report 与全套首课 S7，未验正式前版回退、跨平台或真机、读屏、系统剪贴板、断电、真实满盘或并发压力。未查询平台调度、个人设备或执行生产事务。不能据此补签后续岗位或作发布承诺。
