# MAR L02 固定候选的构建复现

本记录只覆盖 [M1-05 #47](https://github.com/linko-zhao/mini-agent-runtime/issues/47)。前置 Issue [#45](https://github.com/linko-zhao/mini-agent-runtime/issues/45) 和 [#46](https://github.com/linko-zhao/mini-agent-runtime/issues/46) 已关闭，PR [#52](https://github.com/linko-zhao/mini-agent-runtime/pull/52) 和 [#53](https://github.com/linko-zhao/mini-agent-runtime/pull/53) 已合并。使用合并后的适配器和证据入口完成四组各两轮。每轮共 **31 件，重复比对 31/31 一致**，与[正式发行验收](https://github.com/linko-zhao/learning-toolkit/issues/46#issuecomment-8137729283)件数相同。8 次 check、8 次 build 和 8 次原位 verify 均退出 0，check/build 诊断均为空。legacy 仍为默认。L01 冻结未发布，L02 仅作隔离样本，未发布。

## 产物和证据怎么找

以授权交接的仓外运行根为起点，在[复现索引](reproduction.json)按组取 `runs[0]` 或 `runs[1]` 的完整 `runId`，得到 `R=$TOOLKIT_RUN_ROOT/$runId`。**主预览**取 Enhanced single 的首轮 `78ab8944-086e-4f05-9b3a-27d88c520cb5`，入口为 `R/product/lesson.html`，SHA-256 为 `9f4ab0f01ba5cc7f2973e3e5b4971194179c17ae032452e502ac63e58b09bb1f`。两次均保留，复跑件与首跑件等同。

| 配置与形态 | 相对 R 的入口 | 每轮文件数 | 每轮总字节 | 同组 inventoryDigest 前 12 位 |
| --- | --- | ---: | ---: | --- |
| Plain single | `product/lesson.html` | 1 | 181,865 | `e7865b979c56` |
| Plain directory | `product/lesson/index.html` | 14 | 197,203 | `be8701644106` |
| Enhanced single | `product/lesson.html` | 1 | 474,896 | `9fa51b252b7b` |
| Enhanced directory | `product/lesson/index.html` | 15 | 490,369 | `2643c52fbb50` |

每组两次的完整路径、大小、SHA-256、构建身份、首跑关联及封存摘要见索引。每轮的 `entry` 相对 R，`files[].path` 相对 `R/product`。单文件可单独取用。目录须整体保留 `lesson/`，包括 `assets/` 和隐藏的 `.learning-toolkit.json`。实物与证据不在 GitHub。运行根、失败根、外层调用日志、远端前后核验和独立摘要由主控私下交接，只供授权原位复验。在私下交接的本仓外层记录目录，按 `batch1/batch1-配置-形态-轮次/` 查参数、两路流、时间、退出码和 `handoff.sha256`，按 `remote/batch1-配置-形态-轮次/` 查 before 和 after。配置和形态使用小写英文，轮次为 1 或 2。用 `build.out` 首行与索引核对 UUID。请保留封存原件，移机重建另开新 UUID。

## 固定输入和工具

| 身份 | 核验依据 |
| --- | --- |
| 运行基线 | 本轮 HEAD 和 origin/main 均为 `bb7a8553fcf97a680e070fdb9f489a40ed3b31da`。记录中的 `origin.baseCommit` 是 M1-02 后的保护基线 `81a4db2a7f3da5769bd2496970cb479ee1283998` |
| 只读候选 | [Draft #41](https://github.com/linko-zhao/mini-agent-runtime/pull/41) 固定头 `e7541a8424e99f5226642a5784c938617d3b64fc` 的 [input.json](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/input.json) 与 [SHA256SUMS](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/SHA256SUMS)。原清单 SHA-256 为 `ec527d85be8a1a77198e0633f0a8e4e48633b60ec9d87fa550423499e5d12000` |
| 取档 | [2be7ae3bcd87a1a87241938233193d371c57e796](https://github.com/linko-zhao/mini-agent-runtime/tree/2be7ae3bcd87a1a87241938233193d371c57e796/docs/course-v2/l02-candidate) 的 `docs/course-v2/l02-candidate`，只剥离共同前缀 |
| 历史身份 | `candidateId` 保留 `e6a0d7346bb9aa3c54434eeec73a47e9117c8d247c414ac79f9fcd4da1674ad8`，全量冻结的 `inputDigest` 为 `114d73c3d9d3dd1758e328127ab2390f34e45ebc5606af14c1bd3949ba5657eb` |

**V03 输入。** 取档与记录两个 Git 树的文件集合、模式和 blob 一致，原清单 11/11 通过。正文、配置、工作台 JS/CSS 和七份 Go 文件以原字节放入 `R/source`，文件 0444、目录 0555，管理记录在外。两种配置均冻结全部 11 件。按[领域映射](domain-boundaries.md)比对七份附件与 [R0 Gate A](../../architecture/stages/R0-Acceptance.md) 的 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，逐字节一致。各次输入和复核后的清单一致。缺件、增件、改字节和路径逃逸的拒绝证据来自 M1-04 已通过的[取档测试](../../../scripts/test_toolkit_evidence_inputs.py)与[证据测试](../../../scripts/test_toolkit_evidence.py)，沿用的脚本与当次测试提交 `788c77b902e6f6aa9ae2564e59614a158cbaa7af` 相同。05 未改动固定样本来注入故障。

**C01–02 工具。** 使用 [Toolkit 1.0.0](https://github.com/linko-zhao/learning-toolkit/releases/tag/v1.0.0)、LDS 0.3.0 和[作者规范 1.0](../../../tools/learning-toolkit/authoring/learning-toolkit-authoring-1.0.md)，规范 SHA-256 为 `a46230ed7483abb2146af9597a009d857147436f3c167f1825294fc28db91707`。按[安装说明](../../../tools/learning-toolkit/README.md)与[发行锁](../../../tools/learning-toolkit/toolkit.lock.json)核五件、包内 31 件、许可文件、依赖版本与 CLI。课程 Git 对象为 SHA-1，上游为 SHA-256。仓外额外核对时，本地读取上游构建提交失败，该对象未随本地副本提供。改按留存的 GitHub 提交记录核对构建和发行提交同树，另用发行 Git 对象复核树、开发锁和规范。未采用历史试产包、同版旧规范或试产 HTML 作为字节基准。

复用准备期在隔离副本按锁断网重装的安装树。三锁运行前后 SHA-256 如下。

| 相对 `tools/learning-toolkit/` | SHA-256 |
| --- | --- |
| `package.json` | `8cfc920d05db188f1470be96fc3b9974ab180f9889e8859fa75fdc1323a951c1` |
| `package-lock.json` | `bfa11e92a780a5cfe16b2fca6fff504b0e445aa0c80310dd2d21ac7bb55ae60e` |
| `toolkit.lock.json` | `e56653c6fe445afbef4c7adf7786d7deb6368acfd3808204a3bf148dc6273930` |

实测 Debian 13 x86_64、Python 3.12.14、Node 22.13.0、npm 10.9.2、Mermaid CLI 12.2.0、Puppeteer 25.19.0、Chrome Headless Shell 158.0.8127.88、fonts-noto-cjk 1:20240730+repack1-1、C.UTF-8、UTC。304 个依赖路径中实装 295 个，其余为可选项。每次非 root，在 Chrome 内置沙箱开启时完成本地探测与构图，45 个动态库和字体的版本及摘要见 `environment.json`。准备期用户映射及本轮预检的 Chrome 启动曾受外层隔离限制。经许可在支持该沙箱的环境复验，未关闭浏览器沙箱。

## 如何复跑与回读

1. 按[证据说明](evidence.md)备齐上述 Git 对象、只读引用和获准的隔离工作树。按安装说明从已核缓存干净重装，使用锁定 PATH、空白独占 HOME、普通用户和 `umask 077`。指定已验 `PUPPETEER_EXECUTABLE_PATH`，分别指定可信且互不重叠的仓外 `TOOLKIT_RUN_ROOT`、`TOOLKIT_FAILURE_ROOT`。按 [C06](integration-contract.md) 提供显式退役决定、授权学习进度、Cloud 预览父目录和目标。不得设置 `TOOLKIT_DELETION_SHA256`。
2. 每次调用前单独核对远端 main、候选、归档和冻结引用，核对通过才运行。仓根执行下列命令，分别取 `mode=single`、`mode=directory`，Plain 令 `options=()`，Enhanced 令 `options=(--enhanced)`。每次独占，记录 UTC 起止、参数、两路原始流与返回码。无论成功失败，调用后立即独立重查远端与外部保护项。任一失败或漂移即停，保留现场。
3. 首轮 stdout 首行给出本组 UUID，保护复核通过后另存 `R/handoff.json` 原字节摘要并回读。复跑传该 UUID 为 `first`。同样核证后，按本次 stdout 取 `second` 回读，下一组重设参数和首轮身份。

```bash
export GIT_OPTIONAL_LOCKS=0
python3 -B scripts/toolkit_evidence.py build --mode "$mode" "${options[@]}"
# 完成后核证、保存摘要，取 first
python3 -B scripts/toolkit_evidence.py verify --run "$first"
# 下一次前核证
python3 -B scripts/toolkit_evidence.py build --mode "$mode" "${options[@]}" --peer "$first"
# 完成后核证、保存摘要，取 second
python3 -B scripts/toolkit_evidence.py verify --run "$second"
```

[04 入口](../../../scripts/toolkit_evidence.py)每次新建 R，冻结并写 `control/request.json`，调用 [03 适配器](../../../scripts/toolkit_adapter.py)。03 从 R 调本仓项目的 `node_modules/.bin/learning-toolkit`，顺序为版本、帮助、check、build。两阶段均传 `source/content.md --resource-root source --mode MODE`，仅增强另传 `--render source/render.json`，均带 `--json`。build 追加 `-o stage/lesson.html` 或 `-o stage/lesson`。原始 output 逐次匹配本次 R 下的绝对暂存路径。复扫通过后原子提升到 product，04 从磁盘重算清单并回读。

原位复核时先确认对应 UUID 在失败根无记录，核对索引 `handoffSha256` 和独立保管的摘要。每份 handoff 覆盖 control 与 evidence 共 35 项，含调用、请求、回执、原始流、前后见证、`evidence/commands/001–004` 各自的 JSON 与两路原始流，以及 environment、inputs、check、build、outputs、protected-paths、reproducibility 七份 JSON。再按同版仓库、解释器和原位置执行 `verify --run`，另对 source 和 product 逐件比字节与清单。封存摘要只证明一致性，不能代替授权或独立验收。

## 静态复核与保护结果

- **V04 Plain**。从 Markdown 逐块核对四组正文顺序与内容。剔除展示控件并归一普通文本空白后，66 块一致，含 15 个唯一标题、两轮请求 JSON、两段复跑命令、两张表、配对实验与三组静态答案。14 个目录项及三处答案链接均有唯一目标。Plain 无增强绑定，也未载入工作台。
- **V05 Enhanced**。两形态各有七个源码预览、一个“参考答案”折叠和一个“配对实验”工作台。核对绑定位置、预览原文和内含的脚本、样式与固定件一致，未执行工作台脚本。准备期仓外 `synthetic3/` 独立 CLI 合成夹具的两种形态均验证了无配置与旁置坏配置的 check/build 退出 0、产物逐件相同。显式坏配置和折叠与工作台同章冲突的 check 分别报 `INVALID_CONFIG`、`BINDING_CONFLICT`，均退出 1。夹具早期因目标父目录缺失及重复建源目录失败，已保留原件，分别在新目录改正后复验。
- **V06 双形态**。单页内含 CSS、脚本、图与下载，目录版的 CSS、脚本、图均以相对路径解析，隐藏清单逐件覆盖其余文件。七份下载均由内嵌数据提供，目录版另用 `data-asset` 指向 `assets/files/` 下的相对副本。逐件核对原名、内嵌字节与副本。各组 SVG 相同，宽度 440，`viewBox="4 4 440 967"`，SHA-256 为 `806f71ca6159bec2972e90aad15e261e3d033e54a4ccbc192dc798f3903c4b67`。仓外核对脚本初版假设图有独立 height 属性、目录下载 href 使用文件路径。查看原件后改按 viewBox、节点文字及两份下载数据复核，未修改产物。
- **V07 重复**。按 [C06](integration-contract.md) 的规范 JSON 重算 inputDigest、四个 buildId 和产物清单摘要，实测 runtime 相同。8 个 UUIDv4 各异，四组内分别同配方、同诊断、同相对路径、同长度、同 SHA-256。首跑 reproducibility 为 `skipped`，复跑均引用同组首轮，`equal=true` 且差异为空。外层失败根为空。
- **前后保护**。逐次核对本地 HEAD、引用、Git 索引及状态原始流，含忽略项、空目录、链接和权限的全树 36,943 项一致。缺席集合不变，`changes` 和 `entryDiff` 均为空。远端 main、#41 头和草稿状态、两条归档分支与 L01 冻结标签前后相同。获准 Cloud 预览目标在可枚举父目录中两端均缺席。授权学习进度零基线与方案 C 历史任务退役决定两端一致。未查询或操作调度，未核实平台删除或写权，未访问个人设备。

本轮范围到 [V03–07](verification-matrix.md) 的 M1-05 联验为止。未执行移动断网、禁脚本、键盘、实际下载、缩放、视觉、专业复核、Go 回归或回退演练。历史 320px 首表横滑提示 P3 与刷新定位仍待后续独立复验。未推进 Gate A/B、知识映射、选课、学习进度或 R1，未进入 06/07，未切换 legacy 默认入口，未发布。
