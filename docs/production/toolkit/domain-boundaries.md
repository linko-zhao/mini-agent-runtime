# MAR 接入边界与取证计划 · M1-01

**尚未接入。legacy 仍为默认，无切换授权。** 本文只记录 [#43](https://github.com/linko-zhao/mini-agent-runtime/issues/43) 的设计与静态核对。后续操作均待 [#42](https://github.com/linko-zhao/mini-agent-runtime/issues/42) 对应 Issue 前置通过并获授权，命令只作未来复核说明。公共定义见[接入契约](integration-contract.md)，公共用例见[验证矩阵](verification-matrix.md)。

## 权威事实与尚未解决的冲突

核对基线为 origin/main `c51df8b27774550deee9763c81d5916a648cc979`。依 [AGENTS.md](../../../AGENTS.md)、[STATUS.md](../../../STATUS.md)、[Roadmap](../../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 和[现行生产契约](../README.md)确定权限。Runtime 只有 R0 Accepted，R1 及以后仍属规划或设计基线。制作、工程、发布、阶段标签、调度分别核权。该基线要求原「Agent Runtime 56 天学习」自动化保持暂停，未经授权仍不得修改、删除、恢复或触发。按 [C06 方案 C](integration-contract.md#仓外调度与-cloud-预览补充)，仅此历史个人任务退出 Toolkit 运行时调度保护，核验静态退役决定，不推断平台现状、删除或写权。未来自动化另行授权。

- **选课与 D05。** [Learning Plan §4.1](../../refactoring/03-Learning-System-V2-Plan.md) 将 L01 定为 R0 的 K0/K1/K3 入门，L02 只深化 K1 消息协议，前置 L01。[知识映射](../../course-v2/knowledge-map.json) 对应固定源码及 acceptedEvidence。[manifest](../../course-v2/manifest.json) 的 units 为空，L01 冻结且未发布。按[选课规则](../../course-v2/pipeline.md)推得当前 next 仍为 L01，本轮未运行选择器。指定 L02 也不得越序。历史专项曾以首课为教学参照，不能据此认定交接或正式先修满足。
- **共享工具授权。** Roadmap 要求首次接入、每次升级独立授权，MAR 维护者批准组合并验证 Profile 只读、通用审查、专业门禁与离线、键盘、无障碍行为。现行生产不安装 Toolkit、不启 Worker/Reviewer CLI。历史 Profile 已归档，v1.0.0 的公开 check/build 无该契约。M1 隔离复现不加载它，也不能宣称满足旧条款。M2 须另审条款适用性、替代证据、版本和回退安排。批准前保持现状。
- **工程和发布分离。** [Gate A](../../architecture/stages/R0-Acceptance.md) 证明指定 SHA 的工程事实。[教学规范](../../../TEACHING-GUIDE.md) 的单元 Gate B 覆盖讲解、实验、理解、页面和证据，阶段 Gate B 还需阶段全部计划单元与知识覆盖。单课交付、发布或本专项均不推升阶段。正式发布另按 [pipeline §4](../../course-v2/pipeline.md) 核对先修、Accepted SHA、Scenario、Gate B 及附件，按 (id, version) 事务更新正式页、入口、manifest、证据和同提交 STATUS，独立回读。同键一致只回读，冲突或部分写入即停。M1 不执行。

### 现有接线及 M2 影响

| 现行位置 | 实际依赖 | M2 仅评估的方向 |
|---|---|---|
| [领域脚本](../../../scripts/course_domain.py) 的 _selection/select 与[领域规则](../domain.md) | 读取 course_map.py check/next 的真实状态，限首个未发布、单元前置已发布、阶段 Accepted 且每个 K 有证据。另验 R0 交接 ready、授权基线、范围、Gate A 和 Git 提交。日增量、设计、历史路线不能直接走通 | 教学交接和发布先修分开建证据，先独立核 L01 的版本、有效内容及页面审查、交付原件、未解风险和教学覆盖。资格未定，不能以冻结、旧 Reviewed 或历史交付自动换算。发布仍查正式先修 |
| [主控](../../../scripts/course.py) Session.freeze 和 candidate_files | 冻结当前候选及原件。通过旧 Lesson AST 检查课号、baseSha、sourceSha、附件集合、绑定及固定 Git blob，执行 draft.render()。另绑 Gate A、整个固定 Go 模块和引用来源，排除 DESIGN.md、REVIEW.md | 分开原生输入与 MAR 证据登记，保留来源对照和专业检查。不得在 M1 为过检查补元数据、改选课、复用旧审批或向通用适配器硬编码 L02 |
| [渲染契约](../../markdown-render-contract.md) 与 build_inputs/build_commands | 本仓语言加角色围栏、contract 1.0 bindings、source 行段、mar.scenario、LDS ZIP 与校验器、Python 哈希锁及旧检查器成套使用。与原生语言围栏、章节折叠、完整源码预览和独立 JS 工作台不兼容 | 分别核验静态教学等价、源码和实验行为，保留旧组合，不混配锁或翻译绑定后冒称原生 |
| [生产引擎](../../../scripts/course_engine.py) build、[主控手册](../controller.md)、[MAR CLI](../mar-cli.md) 与[记录契约](../records.md) | S6 比 preview.html 与 repeat.html，核命令、环境、工具树、日志，按候选、构建提交、输入、HTML 及环境生成 pageId。S7 依赖旧页面壳、焦点、截图、轨迹与 smoke。现有 CLI 接续候选，不提供完整自动生产或正式发布 | 评估如何关联新 buildId、目录清单、独立页面审查与交付回执，显式版本化记录和测试。旧 pageId、运行、判词不迁移，不以新证据套旧 schema |

M2 仍要由主控按[岗位提示](../prompts.md)分开工程研究、教学设计、写作、教学与技术双审、构建、功能与视觉双审、独立交付及发布回读。专业席按 Git 原件和真实行为签核，通用页面检查不得代签。主线、授权或先修变化回 S1，工程主张缺证退研究，正文或绑定变化退候选与双审，仅工具变化重走 S6–S8。旧记录无有效同版断点须重新核证。

## #41 只读样本与本轮静态证据

| 指针 | 固定值 |
|---|---|
| [Draft #41](https://github.com/linko-zhao/mini-agent-runtime/pull/41) 的固定头及记录提交 | `e7541a8424e99f5226642a5784c938617d3b64fc`，取 [input.json](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/input.json)、[SHA256SUMS](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/SHA256SUMS) 和[试产记录](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/README.md) |
| archiveCommit 与资源根 | `2be7ae3bcd87a1a87241938233193d371c57e796` 的 `docs/course-v2/l02-candidate/`，不追踪变动 PR 头或分支 |
| 历史 candidateId | `e6a0d7346bb9aa3c54434eeec73a47e9117c8d247c414ac79f9fcd4da1674ad8`，原样保留 |
| 原清单 SHA-256 | `ec527d85be8a1a77198e0633f0a8e4e48633b60ec9d87fa550423499e5d12000` |
| 工程 sourceSha | `78be98ad43752c007767bf1e66d4d8bd3e09ab59`，与课件提交及试产工具提交分别登记 |

本轮静态核对使用 git ls-tree、git show、git diff 及原始字节 SHA-256。资源根恰 11 件，与固定头无差异，逐件匹配清单。七份 Go 文件与工程提交同名映射的 Git blob 字节一致。工程提交与本次 main 在 go.mod、cmd、internal、integration 无差异。上述核对没有构建或运行课件。

04 和 05 应从固定记录提交读取清单，路径以**仓根**为准。逐项验证共同前缀和路径安全，按取档提交的 Git 树与固定头比文件集、模式和字节。核实全部 11 件后仅去掉共同目录前缀，按 C06 在仓外 source 下保持原相对布局和字节。正文 content.md、增强 render.json、workbench/pair.js、workbench/pair.css 加下列七份完整原件。验收记录、历史输出摘要和 Git 工程树不进入转换目录。缺件、多件、字节变化、逃逸或来源不明均阻断，不能从当前工作树补齐。

| snippets/testdata/ 下原名 | 固定工程路径与正文定位 |
|---|---|
| model.go | internal/model/model.go 第 9–58 行，消息和请求字段 |
| scripted.go | internal/model/scripted.go 第 16–42 行，Scripted.Generate |
| document.go | internal/document/document.go 第 9–24 行，文档读取 |
| driver.go | internal/runtime/driver.go 第 13–142 行，Run、暂存与接纳 |
| protocol.go | internal/runtime/protocol.go 第 14–103 行，响应、参数与请求检查 |
| protocol_test.go | internal/runtime/protocol_test.go 第 11–31 行，参数反例 |
| runtime_test.go | integration/runtime_test.go 第 40–110、120–185、220–265、350–387 行，结果与故障断言 |

## 05 联验和 06 独立专业复核

05 每组 check/build 两轮，依 V03–07 比相对文件集合与摘要。[正式上游记录](https://github.com/linko-zhao/learning-toolkit/issues/46#issuecomment-8137729283) 中四组合一轮合计 31 件，重复 31/31，相同 Mermaid 原始尺寸 440×967。试产同计数不保证字节一致。06 除公共矩阵外逐项记录固定来源、步骤、预期、实测、差异、未验限制。以下是未来判据。

| 负责席位与依据 | 复核动作和通过条件 | 失败去向 |
|---|---|---|
| 工程席，Gate A 与[交接原件](../../architecture/engineering/examples/r0-accepted.json) | 比对七份完整 blob、正文行段、预览与实际下载。隔离导出 sourceSha 的真实模块，记录 Go 版本、平台、CGO、命令、退出和断言。按适用范围复跑 `go test -count=1 ./...`、`go test -race -count=1 ./...`、`go vet ./...`、`go test -v -count=1 ./internal/runtime ./integration`，核真实 Runtime 主链、集成与故障 Scenario | 缺工具或失败均保全现场，暂停依赖结论，另交工程方。不得修 Runtime 迎合课件 |
| 教学与技术席，R0-X01A/X01B | 先遮答案手推同题两轮。首轮只有 user U，工具定义另列。第二轮 U → assistant P(Call.ID=c1) → tool T(ToolCallID=c1)，非空、相邻、成组，最终 assistant F 仅进结束历史。正常模型/工具尝试 2/1、历史四条，直接回答 1/0、[U,F] | 请求与历史混淆、角色或计数错误退专业核证 |
| 技术席，R0-X02/X04/X05 | 回指须相等，不同提案号不能重复。提案误带 ToolCallID 即使填 c1 也拒绝，1/0。重复提案 2/1，无新增读取。下一请求超限 ErrBudget 和读取失败 ErrToolFailure 都可为 1/1、历史仅 U，须分清尝试与接纳 | 保存断言、输入、错误和终止原因。工程与讲义不合先定位根因 |
| 功能与专业席，配对实验 | 增强两版以键盘先预测再步进。A 回指 c1 正常作答，B 错指 c2 失败，C 缺 T 在长度判断失败，分别核 4/4/2 步。另手推只删 P、双空编号。脚本可判双空相等，Driver 会拒绝空提案。损坏历史是 Scripted.Generate 副本，不能传入 Run 当真实历史。验证回退、换案、复位、重试、减少动效和脚本失败 | 逐步比较静态答案并附轨迹。模拟不得替代 Go，固定脚本和测试替身也不能证明接入真实模型服务 |
| 视觉与功能席，V08–14 | 七份源码预览、答案折叠和工作台与 Plain、禁脚本的完整两轮 JSON、讲义、三处答案链接、图、下载对照。320px 首表隐藏滚动条时复核局部横滑与聚焦方向键能读末列，记录提示弱的历史 P3。另复核增强单页禁脚本跳转即刷的上游 5/6，比较等标题可见再刷及重选链接 | 存标题位置、焦点、首末列截图和原始失败。实际截断或内容不可达重新定级，不沿用 P3 放行 |

## 保护快照和 L01 恢复

04 在取档前、各次结束或中断后，06 在故障与恢复前后，07 在收尾时复核 C06 快照。记录 HEAD、origin/main、固定引用、归档分支和标签指向，按 C06 保留索引条目、状态原始流、暂存及未暂存差分。全仓重扫 Local，含归档链接文本摘要，不跟随。watch 至少纳入下方仓内路径及 docs/course-v2/l01、docs/course-v2/l02、docs/course-v2/l02-candidate，按实记录缺席。04 另核固定 Git 树、首课与验收记录、归档引用、仓外预览及授权范围内的外部保护项，凭据放 external 对应证据区。对照前后并附差分，保护范围包括以下内容。

- Runtime 的 go.mod、cmd、internal、integration，CI、工程交接、验收与设计、STATUS.md、R1 进度、AGENTS.md、教学规范、Roadmap。
- docs/course-v2 的知识图、选择器、pipeline、manifest、入口、正式单元及候选，docs/acceptance、docs/course-archive、两个历史归档分支、#41 固定对象和当前 Cloud 已核准的仓外预览落点，排除个人设备上的历史预览。
- 生产契约、记录、旧 CLI、Builder、适配器、锁、LDS ZIP、测试及依赖，历史任务退役决定和学习进度（[本轮显式零基线](evidence.md#未来联验的操作边界)）。外部保护项用授权只读凭据核对，不操作个人工作区或调度。不能核验则列缺证并阻断。任何漂移均停止、保留差分并追查，禁止自动回写。

06 按 [L01 冻结入口](../../acceptance/L01/README.md) 和 [baseline.json](../../acceptance/L01/baseline.json) 停用 Toolkit 后验证 legacy。内容 1.0.0、LDS 0.3.0，源提交 `6de8d682755b026d9749fa4f762b7df10155c749`，构建提交 `eb32ab5d4e38d1f2498b688eb4a4ad6fe6a31fac`。状态 Frozen / Unpublished。mar39 的 S8 隔离预览交付不构成发布或 D05 资格。

1. 回读[冻结 HTML](../../acceptance/L01/v030/MAR-L01-LDS-0.3.0.html)、运行记录及交付报告。本轮静态核得正文 SHA-256 `434d478ac3a3a8af0d0ddc52b73bd532aea18246b6ac33bb431d0b01adc4a022`，HTML 为 `4cbadc5450d0a7accf9b573a0426648c1df1d3993284007f08f6023df2964c31`，均匹配冻结清单。
2. 在新空仓外目录按[归档说明](../../course-archive/L01/README.md) 用 `python3 docs/course-archive/L01/restore.py v030 "$dest"` 恢复原证据，核原 SHA-256 清单。严格 `scripts/course.py report` 回放仍要求原提交、路径、运行根和工具环境，缺失时单列未验证。
3. 另取独立环境按旧说明核哈希依赖、vendor-lock.json 和匹配 ZIP，调用 `scripts/build-course-preview.py --source docs/course-v2/l01-candidate/content.md --output "$out/preview.html"`。将新页面与冻结 HTML 逐字节 cmp，断网核对旧入口、章节、答案、源码和 Scenario。复查正式清单仍空。恢复失败封存证据并阻断切换，不能覆盖冻结版。

本轮只作设计与静态检查，未安装正式包，未执行生产、选课、Go 测试、构建、浏览器验收、演练或回归，未判定 M2 准入。
