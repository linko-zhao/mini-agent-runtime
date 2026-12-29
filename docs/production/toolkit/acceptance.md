# MAR L02 隔离验收与回退记录

## 结论与边界

[总跟踪 #42](https://github.com/linko-zhao/mini-agent-runtime/issues/42) 已确认本项唯一前置 [#47](https://github.com/linko-zhao/mini-agent-runtime/issues/47) 已验收关闭。本记录只覆盖 [M1-06 #48](https://github.com/linko-zhao/mini-agent-runtime/issues/48)。**建议附限制接受隔离复验结果。** 新构建双轮各 31/31 件与 05 封存样本逐字节相同。五岗未发现未结 P0/P1，保留三项 P2 和三项 P3，均未修复。多项展开后刷新或后退可能错位，重选目录项或新开深链恢复。工作台跨宽后可用 Tab 找回焦点。接受范围仅限本轮隔离使用。

legacy 仍为默认。R0 Accepted、Gate A/B、知识映射、选课和 R1 进度不变。[L01](../../acceptance/L01/README.md) 冻结未发布，[manifest](../../course-v2/manifest.json) 的 units 仍为空。L02 仅作 K1 消息协议样本。未签 D05、生产、发布、切换或调度资格。

## 样本与证据入口

- 以 main `bb9e2f12d0b9c48fad7b7ed5e22cd1797add4ea1` 的[接入契约](integration-contract.md)、[公共矩阵](verification-matrix.md)、[领域边界](domain-boundaries.md)和[正式作者规范 1.0](../../../tools/learning-toolkit/authoring/learning-toolkit-authoring-1.0.md)为准。只读 [#41](https://github.com/linko-zhao/mini-agent-runtime/pull/41) 固定头的 [input.json](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/input.json) 和 [SHA256SUMS](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/SHA256SUMS)，只从[取档提交](https://github.com/linko-zhao/mini-agent-runtime/tree/2be7ae3bcd87a1a87241938233193d371c57e796/docs/course-v2/l02-candidate)读取资源。
- [本次索引](acceptance.json) 保留历史 candidateId、全量 inputDigest 和[原索引](reproduction.json)摘要。每组 sampleRunId 指向 M1-05 首轮，runs 指向本次新构建。功能、视觉使用 05 首轮搬移副本，专业席另取 05 第二轮。主预览为增强单页，入口 `product/lesson.html`，SHA-256 `9f4ab0f01ba5cc7f2973e3e5b4971194179c17ae032452e502ac63e58b09bb1f`。目录版须整体保留 `product/lesson/`，从 index.html 打开。
- 仅新增本记录与索引。原件、预览、依赖、脚本、日志和五岗签署报告均在仓外。按索引 reports 的相对路径和 SHA-256 从授权交接根回读，只取 MAR 段。下文岗位路径以该根为准，省略前缀时沿用同一岗位目录。原件定位见[05 交接说明](reproduction.md)。两批分别从对应运行根按 UUID 定位 R。
- 回读本次归档时，先按 `mar/seal.sha256`（自身 SHA-256 `00e53ff3561b19389618357c4da93ac619c2ea59e806ebd885c91b9ed3f61cb4`）核 `runs.tar.zst` 和 `receipt.sha256`。流式比对归档与原位 runs、failures，再用 receipt 核八份交接清单。归档只供回读，换位置重跑另建运行。

## 四组合复跑

| 配置与形态 | 件/轮 | 字节/轮 | 本次两轮 runId 前八位 | 与 05 原件逐件同字节 |
|---|---:|---:|---|---:|
| Plain single | 1 | 181,865 | `f75072b7`、`b299dc30` | 1/1 × 2 |
| Plain directory | 14 | 197,203 | `df037530`、`183b9c0a` | 14/14 × 2 |
| Enhanced single | 1 | 474,896 | `e298b350`、`972ba364` | 1/1 × 2 |
| Enhanced directory | 15 | 490,369 | `42bd430b`、`fd3af15a` | 15/15 × 2 |

按[安装说明](../../../tools/learning-toolkit/README.md)和[证据契约](evidence.md)准备独立检出、已核缓存、仓外运行根与失败根，使用非 root、空 HOME、固定 PATH 和保留沙箱的 Chrome。每组先用 `mode=single` 或 `mode=directory`，普通版 `opts=()`，增强版 `opts=(--enhanced)`。在仓根依次执行以下命令。每次 build 前核定远端、全树和外部保护，返回后立即复核并独立保存 handoff 摘要。first、second 分别取对应 build 的 stdout 首行。任一步异常即停并封存。

```bash
python3 -B scripts/toolkit_evidence.py build --mode "$mode" "${opts[@]}"
python3 -B scripts/toolkit_evidence.py verify --run "$first"
python3 -B scripts/toolkit_evidence.py build --mode "$mode" "${opts[@]}" --peer "$first"
python3 -B scripts/toolkit_evidence.py verify --run "$second"
```

查 `mar/batch1/batch1-配置-形态-轮次/` 的参数、时间、两路流、退出码和 handoff.sha256，配置取 plain 或 enhanced，轮次取 1 或 2。对应 `mar/同标签/{before,after}/` 保留保护记录。用摘要核 `R/handoff.json`，再核 control 与 evidence 的 35 项，含 environment、inputs、check、build、outputs、reproducibility、protected-paths 和 commands/001–004 原始记录。逐件比 source 和 product，目录含隐藏清单。本次逐轮重算及归档逐项回读统计见 `marimpl/complete01/out`，SHA-256 `d874e997c2248bdfec84f14f253d5c2fdb90f0d0bdce2933a2fd6342cdd5daf9`。岗位交接校验见 `marimpl/reports04/out`。

## V01–V16 逐项复核

| 项目 | 方法、实测与证据 |
|---|---|
| V01 发行 | 先验 SHA256SUMS 自身摘要 再核四件，[发行锁](../../../tools/learning-toolkit/toolkit.lock.json)所列五件、包内 31 件共 152,452 字节相符。留存发行和构建提交记录同树，发行 Git 对象还核开发锁。仓内、独立发行件、包内和发行 Git 的规范字节一致。C02 同名试产规范的绑定和目录差异见[版本对照](integration-contract.md#c02-规范原件和兼容性)。 |
| V02 安装 | 本次隔离副本按锁 `npm ci --ignore-scripts --no-audit --no-fund --offline`，两端三锁不变，三份摘要见 environment 的 locks。实装 295/304，其余可选。Python 3.12.14。本地 CLI 1.0.0、LDS 0.3.0、Node 22.13.0、npm 10.9.2、Mermaid CLI 12.2.0、Puppeteer 25.19.0、Chrome Headless Shell 158.0.8127.88、Noto CJK。见 `mar/install.out`、`mar/batch1/install` 和 environment。首装、搬移复装及隔离网络中文样图沿用 M1-02 的 `mar-proof` 安装记录。 |
| V03 输入 | 两棵 Git 树的路径、模式、blob 和固定清单 11/11 一致。仅去共同前缀，Plain 同样冻结正文、配置、JS/CSS 和七份 Go。增删改、越界拒收见 `fault/mar-fault01/cases.err` 的取档与证据测试。 |
| V04 普通 | 两形态不传 render，正文、步骤、静态答案和下载齐全。回查 05 的 `synthetic3/`，无配置与旁置坏配置均 check/build 0 且产物相同。 |
| V05 增强 | 显式传 `--render source/render.json`，两版均只绑定七个预览、一个答案折叠与一个配对工作台。05 同组夹具显式坏配置和同章冲突分别报 INVALID_CONFIG、BINDING_CONFLICT，check 1。 |
| V06 形态 | 单页自含，目录隐藏清单逐件对应资源。正文两轮 JSON、唯一 SVG、七份下载及目录内相对副本一致。 |
| V07 重复 | 八次 check、build、原位 verify 均退出 0，诊断为空，原始 output 均指向本次绝对暂存位置，失败根为空。按 C06 重算四个 buildId 与 05 相同，八个 UUIDv4 各异。首轮 skipped，次轮关联首轮、equal=true、差异为空。 |
| V08 离线 | 单页改名，目录整体搬移至含中文及空格的新路径，核对 31 件。HeadlessChrome 158.0.8127.88 用 CDP 断网并拦目录外访问，直接用 `file://` 打开。四组合 × 320/390/768/1440 CSS px × 脚本两态，共 32 格。首读请求 108 项均本地或内嵌，无页面报错，见 `marfun/dl1`、`dl2`。 |
| V09 降级 | 每格 108 个可见块逐项匹配。禁脚本仍可原生展开并完成三题。增强开脚本八格另用 CSP 禁动态执行、令三实例中第二个初始化失败，局部报错，静态答案和其他实例仍可用，见 `marfun/lab2`。 |
| V10 导航 | Tab、Enter 走目录 448/448、正文答案 96/96。常规前进、后退、即刷、稳定后刷、重选和新开深链各 32/32，脚本开时焦点同步，禁用时保留原生焦点。多项展开时另见 MAR-01、MAR-02 和 `marfun/verify/handoff.out`。 |
| V11 图示 | 图源、viewBox、自然尺寸均对应 440×967。320 宽原图窗口 294×529，方向键到 (146,438) 再归零，适屏完整，Esc、按钮和遮罩可关闭。两档共 32 次返回原按钮及阅读位置。禁脚本静态图结合邻文可读，见 `visual/detail/actions.ndjson`。 |
| V12 下载 | 每格逐一点击七件，各用空目录。224/224 建议名、保存原名、长度、原字节和 SHA-256 对齐冻结 Go。另核内嵌数据和目录副本，见 `marfun/summary.json` 指向的 download 记录。 |
| V13 原文与实验 | 增强 16 格展开 112 次，核全文、行号、高亮、首尾及换行，复制差异见 MAR-05。开脚本八格减少动效，三案各正反预测，48 条路径共 160 正向步骤，回退、换案、复位和重试与静态答案相符。 |
| V14 滚动 | 完整 Chrome for Testing 同版本，100% 和原生 200% 各 32 格。200% 时逐页 setZoom 回读 2、DPR 2、视觉视口比例 1，按缩放后 CSS 宽对齐。展开长章往返，2,644 次纵向采样、480 次局部滚动，固定宽无整页横溢、跳章或遮挡。见 `visual/cells.tsv` 和 MAR-03、MAR-04。 |
| V15 保护 | 隔离注错按来源拒收，旧预览副本不变。见下文故障记录。 |
| V16 许可与回退 | 对照 LICENSE、vendor/lds/LICENSE、NOTICE 和课程素材。四组入口第 7–46 行的 MIT 版权与许可注释均匹配，含 Mermaid、Pele、CLI、Shiki 和主题。注释共 1,657 字节，见 `rollback/mar-rollbackl1/entries.json`。未见嵌入字体、Font Awesome 图标或需另行可见署名的材料。课件输出例外限授权范围，不外发工具与独立组件。首课恢复见下。 |

## 专业门禁

按[领域映射](domain-boundaries.md)逐件对齐 model、scripted、document、driver、protocol、protocol_test、runtime_test 七份 Go 与 [R0 Gate A](../../architecture/stages/R0-Acceptance.md) 提交 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。专业席独立导出该模块，用 Go 1.27.4（linux/amd64）、CGO 开、GOPROXY 关运行 `go test -count=1 ./...`、`go test -race -count=1 ./...`、`go vet ./...`、`go test -v -count=1 ./internal/runtime ./integration`，均退出 0，详细流 60 个测试及子例。见 `pro/go.log`、额外 Go overlay `probe.log` 和作答记录 `predictions.md`。

- 首轮请求中的消息仅含 user U，306 字节，Tools 独列。读取后先暂存，试算通过才成组接纳。第二轮 [U,P,T] 530 字节，assistant 提案 P.Call.ID=c1 邻接 tool 结果 T.ToolCallID=c1。最终 assistant F 只入结束历史。正常结束为 [U,P,T,F]，模型/工具尝试 2/1。直接回答为 [U,F]，尝试 1/0。
- 提案自带回指即使是 c1 也拒绝，1/0。重复提案 c1 在再读前拒绝，2/1，保留首组。下一请求恰限可过，预算减一报 ErrBudget，读取失败报 ErrToolFailure，后两者均 1/1 且只留 U。
- 工作台只演示 Scripted.Generate 如何检查副本。A 同号作答，B 错指 c2，C 缺 T 在长度检查失败，对应 4/4/2 步。只删 P 也因长度失败。双空或改用 a7 并换成 other 可让脚本作答，真实 Driver 拒空号或错误参数。换文只改第二轮 T 正文并改变最终回答，两个 c1 保留。Run 从问题建历史。没有独立讲义章，以正文、图和三节静态答案核对，未签生产讲义门禁。

## 故障与首课恢复

- `fault/mar-fault01/` 的 cases.err 记录合并测试 61/61。另查 trace.jsonl、focus.json 和逐案回执。翻转 tgz 副本令锁核验 1、doctor 2。冻结后删件报 adapter 2，完整夹具缺引用由真实 CLI 报 MISSING_RESOURCE 1 并跳过 build。普通稿 check 0，图稿浏览器路径失效报 adapter 2。以目录权限拒绝日志或产物提升均报 adapter 2，保留残流或 stage。
- 参数、越界、链接别名和同目标持锁再入均被拒绝。测试替身覆盖启动异常、信号、写满及证据缺损。异常或信号的原码留 null，外层失败为 2。31 件哨兵共 228 对前后核查，含嵌套调用，另有终检。若中断，先核进程、在途写入及最后完整副本，从最早失效点另建 UUID，禁用半成品。
- 停用显式 Toolkit 路径，按[冻结指针](../../acceptance/L01/baseline.json)和[归档说明](../../course-archive/L01/README.md)在空目录运行 `python3 docs/course-archive/L01/restore.py v030 "$dest"`，核清单和 run.json。首跑 `rollback/mar-rollbackb1` 仅导出文件，旧构建器无法确认 sourceSha，退出 1。另取含 R0 Git 对象的隔离检出，切到固定构建提交，验 LDS ZIP、锁和哈希依赖，再用 `python3 scripts/build-course-preview.py --source docs/course-v2/l01-candidate/content.md --output "$out/preview.html"` 重建，b2 退出 0。cmp 与冻结 HTML 相同，SHA-256 `4cbadc5450d0a7accf9b573a0426648c1df1d3993284007f08f6023df2964c31`。两次恢复的 5,118 件清单一致。见 `rollback/mar-rollbackb2/recovered.json`、`mar-rollbackl1/entries.json`。按 `mar-rollbackp1/trace.jsonl` 断网回读冻结页，1440×960 开脚本，八章、随身讲义、答案、13 处源码、两张图和八例 Scenario 共 33 个状态可复核。

## 缺陷处置与复验

| 编号与影响 | 复现、实测恢复、责任与复验 |
|---|---|
| MAR-01 P2 多项展开后刷新越过标题 | 增强两版打开七个源码和答案，选“配对实验”再选“怎样复跑和改动”，后退、前进并在标题可见后刷新。脚本开 8/8 因折叠重置越过标题，片段和焦点正确仍可能读错章，320 宽顶距 −1423.84。禁脚本 8/8 正常。另开 16 格等 1,250 ms，启用脚本仍有 8/8 复现，禁用脚本 8/8 正常，重选 16/16 恢复。复验两版四宽两态，要求刷新后标题可见、开脚本时移焦正确。由工具页面维护者跟进。 |
| MAR-02 P2 窄屏后退回到目录 | 同上展开，先回页首目录选下一章再后退。320/390/768 宽 12/12 片段正确但回到页首，开脚本 6/6 焦点仍在后一章。1440 宽 4/4 正常。再前进 16/16 可见，两目标新开深链 32/32 恢复。直接激活锚点而不先滚回目录时后退 16/16 可见。按上述两种滚动路径复验，核历史位置、标题和焦点。由工具页面维护者跟进。 |
| MAR-03 P2 工作台变宽后焦点出屏 | 增强两版预测 A 至 1/4，320×640 改到 1440×850，等 1,250 ms，步骤框顶距从 298.17 到 −1083.11。状态保留但当前操作不可见，Tab、反向 Tab 可恢复，缩回窄屏再 Tab 也可找回。见 `visual/axes/actions.ndjson`。复验三案、正反 Tab 与原生 200%，重排后焦点应可见且不抢主动滚动。由工具页面维护者与 MAR 工作台作者跟进。 |
| MAR-04 P3 首表缺少横滑提示 | 320 宽隐藏滚动条，首屏仅两列，读者可能漏看回指。聚焦后方向右键 8/8 从 0 到 915，末列完整，无截断。本轮保留历史限制，补提示后同条件核末列和聚焦。由工具页面维护者跟进。 |
| MAR-05 P3 手动全选少末尾换行 | `marfun/src1` 全选粘贴 112/112 和默认按钮回退手动粘贴 56/56 均少一个末尾 LF，严格比对退出 1。src2 前四行选区 112/112 相同，无行号。授予临时浏览上下文写权限后按钮 56/56 保留 LF。需原字节时用下载。复验须分开默认权限、写权限、选区、按钮和下载。由工具页面维护者跟进。 |
| MAR-06 P3 图窗缺具体图名和来源 | 打开图窗仅见“Mermaid 图示”，窄屏小字难辨，可切原图，或关闭后结合正文图例和推演。补图名及说明后复核两脚本态与窄屏。由内容作者与工具页面维护者跟进。 |

上游禁脚本即刷曾为 5/6。本次增强单页 320、1440 宽各走三处正文答案，即刷、等 1,250 ms 再刷及重选均 6/6 可见，保留原时序风险。功能岗 nav1 离线状态未生效，改用双重网络控制后 nav2 一格超时，nav3 延长等待重跑。lab1 误选目录同名链接，lab2 限定正文复测。专业岗 download 首轮轨迹路径有误，download2 复验。视觉预检曾遇受管浏览器拒读、跨页缩放复位和禁脚本帧回调超时，改用独立测试浏览器、逐页核倍率、禁脚本用调试端采样。汇总初查误取禁脚本不存在的按钮字段，另一次选区复算误纳非测试格文件。分别按脚本状态和格级轨迹复验，见 `marimpl/reports01`、`reports02`、`lf.err` 和 `lf2.log`。

## 保护与未测

逐次比对本地及远端 main、#41 固定头及草稿状态、两条归档分支和首课标签。构建副本 36,945 项 Local，验收工树 587 项，外部均 17 键。含忽略项、空目录、权限、链接、索引和状态原始流。构建及专业、故障、恢复各批次前后无差异，授权 Cloud 预览目标均缺席。进度零基线不变。方案 C 仅核历史任务静态退役决定，未查询或操作调度，不推断平台删除或写权。

未测 Firefox、WebKit、真机触控、读屏器、桌面跨应用剪贴板、真实模型或外部工具服务、双进程压力竞速、断电或实际耗尽磁盘。未重做 L01 全部 S7 或禁脚本矩阵，未严格回放依赖原路径和环境的旧 report，未验证正式前版 Toolkit 回退或原生 L02 可交旧 Builder。若新路径失败，保留原件、锁、证据和最后完整预览，暂停该稿，不静默降级。
