# 生产记录与证据 · production 1.0.0

V3 日常沿用身份、摘要、冻结、首败、差异和实测证据记录，按 [1.1.0 日常规则](README.md#日常生产v3) 记录实际席位与定向复核范围。下文旧控制器模式、席数、整改和放行判据只用于原流程及相应专项。

[流程](README.md)决定放行条件，[领域规则](domain.md)决定专业输入和检查范围。以下约定供新会话落盘、交接和恢复。结构合法仅表示字段满足约束，仍须逐项核验身份、文件及判断依据。

## 文件与授权

使用获准的持久隔离记录根，默认放在仓外，只允许主控写全局记录。以 `<runId>/` 为起点，UTF-8 JSON 不允许重复键。采用 JSON Schema Draft 2020-12。

| 相对路径 | 写入者与格式 |
| --- | --- |
| `authorization/` | 主控保存输入授权及可核验原始依据。输入按 [run.schema.json](run.schema.json) 的 `#/$defs/authorization` 校验 |
| `run.json` | 主控维护，按完整 run.schema.json 校验。旧快照和决策附件不可覆盖 |
| `tasks/<taskId>/receipt.json` | 主控归档实际创建回执、上下文隔离依据及任务包摘要。平台无回执时不得伪造 |
| `tasks/<taskId>/review.json` | teaching、technical、functional、visual、delivery 分别按 [review.schema.json](review.schema.json) 独立交付 |
| `tasks/<taskId>/result.json` | 其余角色按 run.schema.json 的 `#/$defs/result` 交付，含检查、产物和结论 `summary` |
| `tasks/<taskId>/evidence/`、`tasks/<taskId>/artifacts/` | 本任务的原始日志、截图、观测记录及交接产物。跨任务只读引用封存文件 |

验证子模式时保留根的 `$defs`，将根入口指向指定 `$ref`，无需联网。所有文件引用为 `{path, sha256}`，摘要取原始字节的 SHA-256 小写十六进制。路径默认相对本次运行目录，`writeRoots`、候选的 `files` 与页面的 `inputs` 相对仓库根。只用正斜线，禁止绝对路径、控制字符、空段、点段、路径别名和符号链接逃逸。核对实际解析位置，按完整路径段判断权限，目录名的字符串前缀不能授权。

- 预授权列全 `lessons` 课号、`writeRoots` 可写文件或目录（空数组禁止仓内写入）、`scope` 的仓库、动作、期限与隔离范围、`baseline` 工程提交、`policy` 发布条件及目标位置。开工的主线提交另记 `mainCommit`。无法取得时 S1 填 null 并阻断。
- 输入 `evidence.path` 相对授权文件所在目录，登记时把对应原件连同输入文件安全归档，重算摘要并转换为相对运行目录的引用。原件须能逐项核定范围及独立授权，必要时包含多份授权的可回读索引。隐去凭据，保留可核验来源。无可用授权时仅可在允许的位置记 S1 Blocked、`authorization:null` 和原因，不派工、不补造原件。
- `target` 是本次请求，缺省预览须显式登记为 `preview`。命令请求和授权文件目标必须一致。发布要求 `publish` 且 `allowPublish:true`，定时触发另须 `allowSchedule:true`；两者均须原件支持。只有课号在授权集合内且符合先修才能选择。S1 尚未选定时 `lessonId:null`，无符合条件项则保留前置证据并记 Blocked。

## 可复算身份

所有 Git 提交用仓库对象格式的全长小写十六进制（40 或 64 位），核对本地对象及对应文件。分支名、浮动链接、未提交的工作树和缩写不能代替固定快照。只在获准的隔离范围冻结提交，不隐含推送权限。

1. **候选**。在 `candidates[]` 追加 `{lessonId, sourceCommit, files, candidateId}`。以冻结提交逐一核对唯一正文、教学元数据、适用绑定、来源、声明附件、图解、实验和本课依赖的工程原件。包含课目录外的依赖。外部来源在清单内的来源文件固定版本与定位，并在研究证据中保存核对记录。对照领域清单、实际引用和 Git 树查漏，禁止遗漏或偷换。
2. **页面**。在 `pages[]` 追加 `{candidateId, buildCommit, inputs, environment, html, pageId}`。构建提交固定工具，`inputs` 列全 Builder、Adapter、模板、依赖锁、LDS ZIP、vendor lock 及实际读取的其他非候选输入。记录工具链、系统、LDS 及依赖版本和有效构建参数到 `environment` 字符串，实际命令另随检查归档。`html` 指向封存的离线产物。每次核对构建所读候选与原始输出字节，交付副本另验相同摘要。
3. **计算**。分别取上面对象，候选只移除自身 `candidateId`，页面只移除自身 `pageId`。清单按路径的 UTF-8 字节升序，路径不重复。对象键递归按 ASCII 升序，紧凑 JSON，不转义非 ASCII 字符及斜线，不做 Unicode 规范化。UTF-8 无 BOM、无尾换行。计算等价于下式，结果必须与记录 ID 一致。

```python
hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":")).encode("utf-8")).hexdigest()
```

**状态与证据单列**。运行状态、审查意见、进度与批准记录不纳入候选清单。只追加合法记录时保持原 `sourceCommit`，另存差异和前后文件摘要，逐项证明教学输入未变。若使用 Source v1，冻结时纳入完整 `lesson-source.json` 原件及其声明资源。后续只允许顶层 `status` 按领域规则迁移，核实除该值外其他字节不变，禁止过滤嵌套状态。`review.md` 等独立审查记录仍按本仓要求提供、归档和校验，首审隔离其结论。构建若读取更新后的状态文件或审查记录，把实际读取版本另列页面输入。任何逾界差异按[失效表](README.md)回退。不得据旧 Reviewed 推导新批准。

## 派工、报告与检查

- `runId` 唯一，`controllerId` 绑定唯一主控的实际会话或可查执行凭证。每次派工追加一条 `tasks[]`，继承本次运行与课号，`taskId` 全程不复用。记录派发时的任务头、时间、角色、冻结输入与可见文件摘要、可写边界、隔离及执行回执。S1 选课前的报告保持当时的空课号。每个 Agent 只执行一次一个角色，拒绝复用上下文、标识、回执或主控身份。
- `agentId` 取平台真实标识，缺失写 null，此时必须由 `receipt` 引用实际创建凭证，能回查本次独立派工。标识与回执都不可得时两项如实填 null，不得通过。双审默认同版并行，槽位不足可排队串行，仍须核实同版、互盲和独立封存，不能给审查者整个运行目录。只把任务包、仓内只读输入和必要的去身份材料交给新 Agent。
- 两类报告的 `version, runId, lessonId, taskId, role, agentId, candidateId, pageId, round, result` 必须与派工和收件记录一致。ID 表示**输入**，新版本用产物清单交接，由主控复算后追加。无候选的前置任务或尚无页面时相应填 null。内容审查只绑候选，页面审查和发布回读同时绑候选与页面，交付仅 `content` 可不绑页面。
- 按根因记录整改输入。`content-fix` 只绑待改候选，`pageId:null`，S7 的原页面和发现经决策证据追溯。S3 未形成候选时可填 `candidateId:null`，附失败任务和实际输入清单。`page-fix` 必须绑定候选，仅能修改获准的非候选构建或呈现输入。S6 尚无页面时填 `pageId:null`，附构建失败凭证。缺少必需身份时不得虚设 ID 或越权派工。
- `execution` 表示执行过程，`completed` 可对应失败结论。仅完成、证据有效且 `result:pass` 才能作为通过依据。主控在任务 `artifacts` 中同时登记产物和报告摘要，`reportPath` 指向该报告。报告自身的产物数组不含报告本身。无报告则路径填 null，如实记录失败、取消或在途原因。
- `checks` 对照 S1 检查矩阵逐项核销，`checkId` 在报告内唯一。写实际 `command`（直接阅读或手动检查写具体操作）、`environment`、定位、预期、实见、退出码与理由。定位、预期、实见及适用的退出码写入 `reason` 和原始证据。记录版本、参数、场景、浏览器视口与缩放等复验条件。回读每项 `evidence`，核实来源、时间、对象及摘要。历史结果、计划、模拟和本轮实测须标明类别。
- `pass` 与 `fail` 均须实际执行并有证据。`not_run` 是未做，`unverified` 是无法确认，`not_applicable` 必须说明不适用依据。无实际命令或环境填 null。总体通过至少一项通过，其余仅可有理由充分的不适用。缺项或必做项未通过不能放行。范围外阶段在运行决策中注明未执行，不虚拟派工。
- 每个发现以 `taskId + findingId` 唯一追踪。记录 `location`、判据、问题及影响、级别、修复与复验建议、证据及处置理由。汇总附件按对象、定位、判据与根因去重，保留原 ID、冲突证据、裁决和复核链。P0/P1 从 `open` 到 `fixed` 必须有新审查确认。`m2.v1` 仅内容目标的新 P2 留在原审查报告，记录影响及建议，不派试修。其他目标 P2 自动尝试，未解决记 `residual` 并附尝试、影响、风险、原因及建议。P3 记 `suggestion`。不可改写原报告关闭问题。

## 决策与断点

`stage` 指当前阶段，`status` 区分 Running、Interrupted、Blocked 和 Completed。当前候选、页面分别以顶层 ID 索引唯一清单。内容（Draft、Reviewed、Content Ready）、构建（Built）、验收（Verified）、本次发布（Published）独立登记，未达到或失效填 null，保留历史。每次迁移在 `decisions` 追加阶段、对象、轮次、依据任务、结论、理由和证据，附变更前后状态、时间与必要的合并问题单。发布前封存事务范围、目标、预期摘要及幂等键，发布后保存实际结果和独立回读。

`budgets.content` 和 `budgets.page` 各自冻结正整数 `limit`（默认 3），`used` 从 0 开始，不得超限。`round` 取相应预算当时的 `used`，不表示审查次数。按以下规则逐条复算。

1. 只读查因不扣预算。将根因、原问题、输入归属、可写范围与预算变更依据存入 `decisions` 的 `reason` 及 `evidence`。首次登记每轮可写整改任务时，连同 `fix` 决策原子递增对应的 `used`，任务、决策和对应复审用新值。`content-fix` 只增内容轮次，`page-fix` 只增页面轮次，S3、S6 未形成快照也照计。两类并存先处理内容，再核对下游问题，按实际派工分开记账。
2. S1–S5 用当前内容轮次，S6 构建或重建及 S7 双审用当前页面轮次。跨阶段整改及其 `fix` 决策按整改角色取值。S8 内容交付取内容轮次，预览、发布及发布后核验取页面轮次。尚无对应整改时初审为 0。无效任务重派、仅复验、重建或末轮隔离试修不递增，回退或恢复不清零。
3. 轮次相同不能证明报告有效。按 `invalidate` 决策保留原身份、失效范围及证据。修订候选时，已有候选退 Draft，顶层 `pageId`、`buildStatus` 和 `verificationStatus` 置 null，保留历史清单，原页面和交付报告不得再用于放行。重审从失效点起，核对新的派工、独立身份、实际输入与报告。两席必须绑定本次同一快照，并在同一次有效汇合中按各自新 `taskId` 验收。

例如 S7 发现图解源文件错误时，内容已用 1 轮，页面已用满 3 轮。可用的第 2 轮内容整改及教学、技术复审均记 `round:2`。重新批准后，新构建和两席页面复验仍记 `round:3`，绑定修订后的候选，页面复验另绑重建后的页面。不得沿用上次第 3 轮的页面报告。

派工、收件、状态变化、汇合和外部副作用前后持锁原子保存。断点 `checkpoint` 的 `next` 记录下一动作或恢复条件（完成填 null），`reason` 说明依据与阻断点，`evidence` 引用未决事务、差异和可恢复版本。跨会话交接前确认旧主控已停止写入，记录新旧主控标识、时间、交接凭证和锁的转移，再更新 `controllerId`，始终仅一个活跃主控。

恢复时若有未决外部写入，`next` 优先记录只读对账。即使基线或输入同时变化，也须先在读权内按原幂等键、回执、目标与预期摘要核实实际结果。目标显示缺失不能抹去已尝试写入或发布后回读的记录。同键冲突、部分写入、回读失败、结果不明或无法核实均记 Blocked，保存差异，不得重写。对账完成后重核权限、主线、任务及预算，重算清单与证据，按最早失效点续行。只有目标所需阶段均有有效证据且交付通过才可完成。

## m2.v1

**M2 记录约定。** 以下为[迁移流程](README.md#m2v1)的逻辑接口，不要求新服务、重复台账或作者维护状态文件。

### 五区与保护

S1 按授权逐根绑定稳定根标识、解析后的绝对路径、实际对象、允许岗位和相对范围，逐层拒链接、别名、嵌套、逃逸与越权。启停及每次写前后复核。授予某区不推定其他区。仅下表写方可写，审验席只读必要原件、各写自己的记录。

| 根标识 | 读写边界 | 清理与恢复 |
|---|---|---|
| main | 主仓只读，预检与复核席核远端、基线和保护快照 | 永不由生产清理，变化留证停写，退 S1 |
| git | 独立 Git 副本，独立对象库、索引和引用。作者及获权整改席写候选，冻结席封存，S6 适配器和复核席只读 | 主控保留冻结对象及引用，恢复核三提交，失联不得以新头替代 |
| log | 仓外记录区，主控持锁写状态与决定，各获权席独占任务路径，封存后只读 | 主控按留存授权保管原始流、报告、快照、实物副本及断点，不随临时区删除 |
| temp | 仓外临时区，构建席独占新调用目录，复核与验页席只读产物 | 构建席经主控确认封存并回读后清理获权副本。失败先隔离，不续用半成品 |
| out | 最终交付区，独立交付席只读对账，主控在获准位置无覆盖交付并回读 | 主控无另权不得清理。目标部分写入或未知时先停，不靠临时区验证 |

S3 在实际运行适配器的 git 根内完成清点与提交，然后开始保护扫描。保留 [C06](toolkit/integration-contract.md) 的 origin，锁定完整 baseCommit、archiveCommit、recordCommit 及清单 blob。清单在资源根外，领域证明与管理凭据另存，运行证据入 log。S6 取源与复核分别从同一 Git 查提交、清单及实读全树。C04 每次调用的控制、输入、暂存、产物和取证子目录均归 temp，封存到 log 后核摘要，不把日志打包给读者。

转换期间main 与 git 两个根内零写。调用前、提升前、结束及异常时按 C06 尽力独立核 Local 与 external，保留初败和差分。逐根查根权限、全树含忽略与空目录、模式、类型、链接原文、字节、watch/absent、HEAD、分支与全部 refs、索引原流摘要及状态原流。逐项比对[领域](domain.md#m2v1)外部见证的键、来源、类型和摘要。仅证实缺席可用 H(null)，方案 C 只核静态退役依据。保护漂移隔离留证，无法核实同样停交，禁止覆盖回滚。

### 身份、状态与断点

沿用 C06 的 H 和 F[]，路径相对各自根，含隐藏文件，按 UTF-8 字节排序。授权记录冻结 target、builder、mode、render，内容目标后三项为空。页面目标缺省 toolkit。选择 toolkit 才适用下列新页算法，旧身份按原算法回读。

| 身份 | 生成与关联 |
|---|---|
| runId | 主控独占小写 UUIDv4，续跑沿用。每次适配另开新 UUIDv4 作为 C04 的 runId，关联外层运行 |
| candidateId | 冻结席 S3 计算，主控核存。新稿取 inputDigest = H({schema:"candidate.v1",files})，files 为冻结全树。历史 ID 保留，另算 inputDigest |
| buildId | S6 构建席按 C06 取 H({schema:"build.v1",candidateId,inputDigest,mode,render,tool})，tool 严格取 locks、adapter、runtime 原定义，标识配方 |
| pageId | 构建席提交实物，主控算 H({schema:"page.v1",candidateId,buildId,entry,files})，entry 和完整文件清单相对本次产物根 |
| deliveryId | S8 主控算 H({schema:"delivery.v1",courseId,lessonId,version,candidateId,pageId,target,destination,files})。version 为课件版本，destination 为授权根标识及相对路径，files 为交付全清单。内容目标 pageId=null |

交付席在交付前按实物与预定位置独立复算适用的页面和交付身份，主控交付后从目标盘再算。审批另绑授权、选择、来源、门禁、审验版本和凭证。相同 candidateId 不继承批准。分存内容（Draft → Reviewed → Content Ready）、构建（Built）、验页（Verified）、交付（HTML Delivered 或内容回执）、发布（Published）、运行与个人学习。Blocked、Failed、Skipped 只记当次结果，不抹历史，不代写个人进度。

派工与副作用前后持锁原子存档。重启先证原执行者停止，按原根、锁、课号与身份只读对账，同键同物不重写，异物、未决或证据不全停，禁止超时抢锁。以下按最早命中点重做及复核所有受影响下游，保留旧版事实。

| 变更 | 最早恢复与失效范围 |
|---|---|
| 授权本身、主线或规则基线、映射、外部先修、工程准入 | S1 重核原课及全部资格，不在原运行换课 |
| 工程事实、研究来源或教学依据 | S2 重做研究设计，即使正文未变也重审 |
| 正文、附件、增强脚本、配置或绑定 | S3 重冻及双审，旧页面不可用 |
| 内容审查依据、人员污染或报告错版 | S4 重派受影响审查，S5 重判 |
| 仅主控判定错 | S5 复算批准 |
| 授权内配方、工具、构建环境或纯呈现输入 | S6 重建并重新验页交付，内容依据不变才保留批准 |
| 仅验页浏览器环境或页面验收依据 | S7 重验同页 |
| 仅授权内交付位置或交付核验依据 | S8 重新核对与计算回执 |

现行 scripts/course.py 的 rules() 对 README、domain、records 等取全文凭据，不含 tests。追加章节也会改变摘要。Session.audit 校验 origin/main、规则、完整选择和矩阵，旧运行跨版 S1 拒续。按原检出和凭证只读回查，无法满足原条件则重新授权开新运行，禁止移动引用或改旧批准绕过。

### 函数归属与集成

下表 D、E、P 依次指 scripts 下的 course_domain.py、course_engine.py、course.py（含 Session 方法）。每行责任任务仅写所列分支，负责替身回归，接入方合入后重测调用链。以[文档夹具](tests.md#m2v1)为界，按原 Issue 白名单实施。

| 唯一任务 | 当前接口及目标分支 | 调用方与回归替身 |
|---|---|---|
| 02 | D.select、身份识别与 D.required_checks 课号守卫（MBI 保留旧 _directory 校验，MAR 现按角色查表，课号守卫在选择层）从旧编号分流到固定选择与四资格重核 | P.start/audit、03 冻结。模拟授权图、目录及锁 |
| 03 | D.candidate_files、来源校验及 S3 输入冻结从旧结构扩展至独立原件清单 | P.freeze、06 取源。模拟固定选择与 Git 对象 |
| 04 | P.import_auth、owner、start 的授权记录和状态初始化、freeze 的身份落账、save、audit、recover 与 E.workspace。扩展记录与锁，audit 从整对象强等改为核不变量、调用 02 重算动态项。运行与报告模式仅在身份、状态及授权范围扩展，为 S7 预留独立岗位身份 | 各阶段调用。模拟资格、清单、外锁与中断 |
| 05 | P.start 的早期派工、import_role、packet/dispatch/act/advance 与 E.receipt/report 的 S1–5 分支，从整批导入扩至逐岗发包收件，保留旧导入 | Codex 主控调用。模拟缺早期回执与重复身份，集成真实 02–04 |
| 05 | P.merge/remediate/repaired 内容分支负责内容问题汇合、可写整改和新候选复审，从批准后直接派构建改为 S5 持原锁重核同课动态资格。建页达标才交 S6，内容交 S8 | P.advance 汇合同版双审。模拟 S6 接收端、异锁与失效先修，核 S5 不重选 |
| 06 | D.build_inputs/build_commands、E.build、P.packet/dispatch/act/advance 的 S6 分支，从旧预览扩至显式 Toolkit 构建派发、执行与收件 | S5 后调用。模拟已批准快照与错包，接 03/04 |
| 06 | toolkit_evidence_inputs.freeze/verify_inputs 与 toolkit_evidence_domain.archive 由限定历史输入扩至按来源分流，历史路径原样保留 | S6 取源与独立复核分别调用。替换三提交或清单 blob 必须拒绝，回归历史固定样本 |
| 06 | D.protected_paths 保留只读，由 04 的 E.workspace 用作基础保护。06 仅写 S6 取证消费与全量比对 | E.build 及独立取证。模拟树、引用、外证漂移 |
| 07 | D.required_checks 页面项、P.packet/dispatch/act/advance、E.receipt/browser/report 的 S7–8 分支及 run.schema.json、review.schema.json 的角色校验，从页面双席扩至三席派工与收件。E.browser_log 按目标验日志，MAR 独有的 D.validate_smoke 按新旧页面分流，MBI 沿 E.browser_log 核实物 | 主控调用。模拟漏席、错页与错回执，接 05/06 |
| 07 | P.merge 页面与交付分支、remediate/repaired 页面整改与重建分支，从页面双审及交付问题汇合扩至三席同版通过、独立交付复算及主控交付后回读 | P.advance 触发，调用 04 身份与记录接口。模拟未决交付、重复回执和目标漂移 |

04 在运行记录中区分同角色的子职责，以 taskId 关联独立检查矩阵、写权和回执，不共用 agentId 或沿用另一任务的结果。05 为 S3 发两个 author 类任务，写作席仅写稿，冻结席只读稿件、仅写获准冻结提交与清单。06 为 S6 发两个 build 类任务，执行席写临时产物，复算席只读候选、产物与保护证据，无执行或提升权。每席另写自己的记录。05、06 各在本阶段核任务包摘要、身份、子职责、独立检查结果与回执，漏席、换席冒用或复算席执行构建均拒收。S6 使用现有回执校验，复算结果由 P.act/advance 分支收取。

02、03、04 可并行后按号合入。05 与 06 独立接线，07 汇合。08 只依赖 02–04，09 等 07、08 通过，双方 10 各等两仓 09，无相互等待。

### M2-04 离线记录接口

本节仅供 05–07 接线。生产 CLI 仍走 1.0.0。用 run.schema.json 的 `m2Authorization` 校验规范化授权，新页面未选 builder 时登记 toolkit。原授权摘要仍取 02 收到的原值。新版 `m2Run` 按 version 分流，`m2Task` 以独立 taskId、agentId、检查矩阵、写界和回执区分 author 的 write、freeze 及 build 的 execute、verify。S7 专业席预留 domain 与 review.schema.json 的 `m2DomainHeader`，完整收件规则留给 07。

1. 主控在获权五区就绪后调用 `M2Run.reserve(auth)` 独占外层 UUID。将该值交给 02，首选时 lock 为空。用 `with M2Run.start(auth, current, controller=..., basis=..., run_id=...)` 登记 02 的选择、检查矩阵、规则、根对象和主仓快照。运行目录、按课程及课号分开的锁均存 log。保留持久占用凭据，释放进程锁不代表允许另一个运行接管。外层身份、课号、主控不允许就地替换。
2. `freeze(frozen)` 接 03 原始结果。主控重查 Git 提交、清单、全件、来源和身份。阶段责任方独立核准任务与回执后才调用 `record` 归档 S4–7 的有效证据引用。记录层不作业务裁决。S5 后 `audit(auth, basis, select=domain.select, context=...)` 从当前有效记录重建本课状态，使用原锁与固定选择重核。通过后 `adapter_id()` 给每次适配分配新编号，追加到 calls 并登记为 activeCall。S6 落账时把当前编号绑入批准并清空 activeCall。退回 S6 或其上游会清空当前编号，重建必须另取新号。构建实装及环境另由 06 查验。
3. basis 必含 engineering、research、contentReview、approval、destination、delivery，页面目标另须 recipe、browser。各项取当前独立核准的原件版本或摘要。交付位置用 `{"root":"out","path":"相对目录"}`，S1 首选及恢复先核对授权显式列出的 destinations，越界即阻断。E.m2_page 和 E.m2_delivery 读取实际根全件。派工或写入前 `begin(key, expected)` 落盘，返回 false 时不得重做。完成后 `reconcile(observe=...)` 只读核原键及实物，交付由主控直接读 out，其他操作须由调用方交只读取证函数。
4. `with M2Run.recover(log, run_id, controller=...)` 在原执行者停止后重取排他锁，核存档链。存在 pending 时先对账，再 audit。发现依据漂移时保留原件并撤下受影响批准，按返回阶段交回责任方。缺少原件、根或锁不符时隔离，不以当前树补档。因稿件变化退 S3 时再次 audit 仍须核清旧 Git 对象及其引用，原件失联继续阻断。复核通过后用 03 的新清单调用 freeze，按新稿实物重验后回到 S4。旧运行用 E.legacy_snapshot 只读查验原身份、原提交中全部候选和历次页面输入及归档别名，不据旧完成状态授予交付、发布、Gate B 或个人学习结论。

#### 失效与恢复约束

- 重核时，主控从本运行记录重建本课状态。仅当 `context.states[lessonId]` 的 courseId、version、target、candidateId、approval 与本课和当前 S5 回执摘要完全一致，且页面目标另有匹配的已验 pageId，才向 02 传递 materials、professional、practice、transfer 四类有效摘要。缺项或错版只表示交接证据不足，不能借用外部状态补记批准、验页、交付或发布。
- 先 reserve，02 首选与重核均绑定同一 runId。既有矩阵必须全部保留，任务只能增列检查。主仓与隔离 Git 都按基线查 HEAD、索引、状态与引用。隔离区仅豁免原选择的草稿目录与 S3 按完整对象号登记的专用引用。除合成课程 C 外，授权须携带已独立核准的 protectedRefs 和 protectedTrees（main、git 两份受保护快照的 H），并核对本仓固定归档指向。外部实时见证仍由获权方另核，不能由本地引用推定。
- 断点须与 log 锁区的独立链头、完整无分叉的 history 相符。部分存档、回退或断链先隔离。恢复先对账，再 audit，阻断中不得继续派工、冻结或写入。audit 比对到当前最早未完阶段，逐一复核任务回执和批准依据。核准的新依据与作废范围同次落盘，旧凭证不得重用。后续阶段单独变化不会跳过未完项。内容目标不依赖 recipe 和 browser。
- 交付的 destinations 必须显式授权。begin 先查新目标确实缺席、父目录可枚举、Git 候选与实物全件一致，再记未决意图。交付前每次审核 S6 批准时从登记的 temp 相对目录重算页面入口与全件，缺件或错件退 S6。交付后沿原断点链取同一构建或内容批准下最近的交付回执，从 out 回读。即使当前交付状态已撤下，缺件仍停 S8，不再依赖 temp。原件恢复且依据和审批均未变化时才恢复原交付状态。授权内换址先核旧实物，再按新位置复算，交付后独立回读新目标。真正交付仍须由 07 在写入时保证独占无覆盖。对账只读 out，原键同物不重写。旧运行按 L01 的 pageId 分别核对 lds-0.1.0、lds-0.2.0/v020、iterations/header 及验收版 v030 的原始 run.json 与提交。即使 runId 相同，改变清单或基线也不能自行重算续用。
