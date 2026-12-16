# 双仓单课执行契约设计

本页是供实现者采用的接口建议。规则与原始证据约定沿用两个仓库各自的 `docs/production/` 1.0.0，两个目录只有 `domain.md` 不同。MAR 根入口是 `AGENTS.md`，MBI 是 `AGENT.md`。规则回归 `check.py` 仅作参照，真实执行不从合成报告补缺省值。

## 入口与退出

在各自仓库独立运行 `python3 scripts/course.py <verb> --lesson ID [--root DIR] [--run RUN]`。建议记录根默认取仓外同级的 `.<repo>-production/`。操作同课存在多个无法唯一判明的运行时拒绝模糊匹配。兼容规范的 `run --lesson ID|next --authorization FILE`，`status|resume --run RUN` 从已核实的同仓记录取课号。显式 ID 也查前置。授权文件和轮次只允许首次建档提供，续跑不得改变原目标、越权、清零或隐式开新轮。

| 动词 | 范围 |
| --- | --- |
| status | 无副作用，读取运行索引和断点，重验并区分已记状态、实际仍有效的状态及待核事项。无运行时返回空状态，不创建目录 |
| resume | 首次带 `--authorization FILE --controller ID [--target preview\|content\|publish] [--content-rounds N --page-rounds N]`，恢复从可信断点自动推进到下一个需要外部证据的任务。输出下一条可执行指令和主控所需任务包位置 |
| review | S4/S5 双审、汇合、整改、复审与内容决策，缺 S1–S3 或越阶段时只指出最早缺口 |
| build | 仅 S6，要求有效 Content Ready 及本次新构建者派工。使用冻结输入在隔离目录调用现有构建器、静态回归和双构建比对，独立日志，不替构建者签名 |
| verify | 仅 S7，要求同一 Built 页面与对应候选，验真实页面双席和证据。禁止用静态回归补足操作和视觉 |
| report | 只读汇总所有轴、实际检查结果、问题处置和证据位置。不得触发 delivery 或发布 |

命令统一输出 UTF-8 JSON，包含版本、运行 ID、课号、目标、阶段、运行状态、内容/构建/验证/发布状态、候选与页面 ID、预算、产物与证据、未验证项、残留、阻断原因和下一动作。状态查询成功及请求目标经 S8 完成为 0，参数错误 2，阻断 3，可继续的任务交接或中断 4，内部错误 1。S1 无法证实主线最新时阻断。当前两个适配器只支持预览及内容交付，发布请求即使有允许位也阻断。任何入口均不启停调度、不改发布或学习进度。

## 记录与交接

- 每个运行位于 `<root>/<runId>/`。独占锁覆盖同仓同课，跨记录根仍需同一锁域。单命令锁之外保留活跃主控归属。新主控须有旧主控已停止、现场一致及交接证据，超时不删除占用。锁冲突不碰运行。派工、接收、汇合、失效、决策和外部写入前后持锁，先封存不可变附件和历史，再在同目录临时文件校验、同步、原子替换 `run.json`。保持单一权威断点，孤立临时文件不得作为已提交动作。
- `run.json` 只用原 schema 字段，扩展记录放在 `checkpoint.evidence` 或 `decisions[].evidence` 引用的不可变附件。禁止 UTF-8 JSON 重复键、非有限数值、路径别名、点段、软链接及越界。校验 Draft 2020-12 子模式时保留完整根 `$defs`。仓根相对路径仅用于 writeRoots、候选 files 和页面 inputs，授权原件路径初始相对授权文件父目录，存入 `authorization/` 后改为相对运行目录。其他证据相对运行目录。所有文件引用均重读原字节核 SHA-256，路径权限按完整目录段与真实路径双校验。
- 首次校验授权原件、时限、范围、课号、动作、目标、可写范围、工程基线和主线，缺权时仅在获准根保存 S1 Blocked、authorization:null、tasks:[]。无可选课不占号。S1 未选定时 lessonId:null 的任务包和报告永远保持原值。S1 固化目标、课型、依赖及各席适用的必检矩阵，后续报告不可自行删项。
- 主控预登记 `tasks/<taskId>/packet.json` 及 assigned 任务，包内只给单个角色提示、当前任务头、必要规范、可见只读输入及摘要、允许的写入路径、检查矩阵、交付格式、复核条件。审查席分开只读副本与输出路径，初审不见作者、自评、历史判词或对席，复审仅增加去身份的合并问题与差异。双席同版并行，槽位不足可排队。不要给审查者整个运行根、原 Git 作者历史或状态文件。
- Codex 主控按包直接启动全新空上下文子 Agent，禁止继承会话、复用、嵌套派工或脚本伪造。建议 `resume --task ID --receipt FILE` 回填实际平台创建回执，校验任务包摘要、平台 ID 或独立可查启动凭据、空上下文、隔离和时间，封存 `receipt.json`，再将任务转 running。平台不提供 ID 才可用 null 和独立可回查凭据。拒主控自身、历史任务或同轮任一身份、上下文、启动凭据复用。无隔离、无可信凭证或无必要工具时 Blocked。脚本能核验字段、引用及重复，真实平台回执来源和隔离事实仍由主控核对。
- 子 Agent 只写本席 `evidence/`、`artifacts/` 和 `review.json` 或 `result.json`，亲自跑本席脚本。主控 `resume --task ID --collect` 验收。teaching、technical、functional、visual、delivery 用 review，其余用 result。逐项对齐 version/runId/lessonId/taskId/role/agentId/candidateId/pageId/round，ID 绑定输入。报告的 result 与任务收件结果一致。执行 completed 可以是 fail。报告本身与全部产物摘要登记在 task.artifacts 中，任务自身不得给报告循环引用。所有证据校验归属、时间、对象、摘要、命令、版本、实际结果和覆盖。缺项、重复检查、必做项未执行/未验证/不适用均不能通过。
- 无效收件留档拒收，故障排除后换任务、换人、换上下文、换凭据。排队中已有的有效一席不得当作双审结论。只有两席独立封存、绑定当前同一输入、属于同一次有效汇合时才能合并。确认泄露则废弃所有受污染席。恢复时重复收件不得再推进一次。

## 领域适配器

建议每仓提供同名 `scripts/course_domain.py`，公共核心仅导入本地模块。以下 repo 和 out 均为已核实的绝对 pathlib.Path，lesson 是 str，返回路径除命令参数中的 out 外一律为仓根相对 POSIX 字符串。失败抛 ValueError，带明确原因，不以空集合降级。adapter 返回数据，由公共层执行受控 argv、记录证据、校验快照与计算状态。

| 函数 | 返回类型及语义 |
| --- | --- |
| `select(repo, lesson, authorization)` | `dict`，输入 lesson 可为 next，authorization 是 schema 已验 dict。返回 `{"lessonId":str或null,"eligible":bool,"reason":str,"source":str或null,"baseline":str或null,"prerequisites":list[str]}`。source 为主 Markdown 路径，可指向尚待制作的位置。判断授权集合、先修、现行索引和可交接工程证据，不能证实则 eligible=false |
| `candidate_files(repo, lesson)` | `list[str]`，完整唯一正文、教学元数据、来源、绑定、图和附件、目录外依赖。缺件拒绝。排除独立审查意见、状态、历史和进度 |
| `build_inputs(repo, lesson)` | `list[str]`，实际读取的非教学输入，含构建器、领域适配器、模板、工具和资源锁、LDS ZIP、依赖清单，及构建器读取的状态版源文件或审查索引 |
| `build_commands(repo, lesson, out)` | `list[list[str]]`，从 repo 按序执行、shell=False，out 是全新空目录。校验资源、静态回归、两次构建到 out/preview.html 和 out/repeat.html、专业校验。核心独立复比字节及保护路径，任一失败不切换有效预览指针 |
| `required_checks(role, lesson)` | `list[str]`，返回该席不可豁免的唯一 checkId，下限为 S1 矩阵和适用领域检查的并集。build 覆盖 C01–C06，页面席共同覆盖 C07、C08，另含实际专业项，未知角色拒绝 |
| `protected_paths(repo)` | `list[str]`，正式入口、索引、成品、归档、调度、工程与学习进度等禁止写入的根路径或文件。额外检查授权白名单和实际新增、删除、忽略文件 |

MAR 使用 `course_map.py check/next`，解析 ready 和已验收阶段、K 证据、真正的交接与 Gate A。授权 baseline 是工程 sourceSha，与开工 mainCommit 分别核实。源为 `docs/course-v2/<小写课号>-candidate/content.md`，以 Python 现有预览构建器构建。旧 L01 Reviewed 从 S1 重验。MBI 顺序 01A 至 32C，核根索引、进度和知识地图。源为 `content/<课号>/content.md`，用 Node 的 build-lesson.mjs。lesson-source.json 全文参与候选，只有合法顶层 status 迁移且其余字节完全相同时保留原候选。review.md 独立核验，初审排除。Git 对象名支持 40 和 64 位。

## 推进与失效

依次为 S1 preflight → S2 research、design → S3 author 冻结 Draft → S4 teaching + technical → S5 Reviewed、Content Ready → S6 build 达 Built → S7 functional + visual 达 Verified → S8 独立 delivery 通过才 Completed。content 从 S5 直接到 S8，明确后两关未执行。候选和页面按 records.md 从实际固定提交校验全清单，按 UTF-8 路径排序，去自身 ID 后键排序、无空白非 ASCII 原文 JSON 计算 SHA-256。页面还绑定候选 ID、构建提交、工具环境、参数和原始 HTML 引用。

合并问题保留每个 taskId/findingId、证据及根因，分歧取高风险，不能判明先独立只读核查，不直接授权改写。P0 先止险。P0/P1 均需整改及全新双审闭环。P2 自动试修，残留需尝试、影响、原因、风险和建议证据，末轮后新发现只在副本试修。P3 只记录。首次授权可写整改时与 fix 决策、派工原子登记对应预算 +1，默认内容和页面各 3 轮，不借用、不重置。无效任务重派、复验、重建不扣。源问题即便在 S7 暴露也退 Draft 并清当前页面，content-fix 后重跑内容和页面。纯构建问题 page-fix 后新构建者重建并重新页面双审。两者并存先源后页。相同轮次禁止复用旧汇合。S3/S6 无快照失败使用 null 和失败证据，不虚造 ID。

恢复先对账未决外部写入，结果不明只读阻断。再验授权、主线、规则、工程事实变动回 S1，源、附件或绑定变化退 Draft，构建器、资源、锁、环境或 HTML 变化退 S6，浏览器或页面证据变更退 S7，交付报告失效退 S8。其他证据从所属最早阶段失效。保留历史与有效上游成果，记录 invalidate 决策。多项变化取最早缺口。不可变封存记录遭篡改应拒收并保全现场，不能将被篡改字节自动登记为新可信输入。

## 14 项公共行为测试

用独立临时 Git 仓库和仓外记录目录驱动真实公共入口。假身份、模拟浏览器和合成证据仅用于测试，禁止进入真实生产。每例比较退出码、状态轴、任务身份、预算、证据和保护路径。另运行原第一批合成回归。

| 编号 | 操作与断言 |
| --- | --- |
| 01 | 两份有效内容报告自动登记 Reviewed、Content Ready，下一步 preview 为 build，content 为 delivery。页面双审通过后自动请求 delivery |
| 02 | 任一席开放 P0/P1，另一席通过也不放行。P0 未止险不得派写任务 |
| 03 | 有权且有预算时自动登记整改，修订后派两位全新独立复审者。拒绝原人、重复凭据或错版报告 |
| 04 | 对应类别预算用满仍有必修项则 Blocked，另一类别不得被扣。仅复验可继续 |
| 05 | 改 Markdown 后原双审失效，退 Draft，清 Built、Verified、delivery，历史仍可查 |
| 06 | 改锁、模板、Builder 或 LDS 资源后仅 Content Ready 保留，重走 S6–S8 |
| 07 | 第二次构建失败或字节漂移不得登记新 Built，旧有效产物路径与字节保留 |
| 08 | 浏览器失败、原生缩放未完成或任一席缺证，保留有效 Built，不能 Verified |
| 09 | 单席收件或整改预算登记后中断，重启从缺口继续，无重复扣费或重复收件 |
| 10 | 重复 resume/collect 已完成运行，无新增有效任务、决策、轮次或副作用 |
| 11 | 必做项 not_run、unverified、not_applicable、漏项、证据被替换均不得放行 |
| 12 | 两仓同版场景逐条比对阶段、状态轴、预算、下一角色和退出码，忽略仓库特有的路径和哈希 |
| 13 | 单仓适配器故障、缺资源或锁冲突，另一仓仍可独立执行，记录与产物互不变化 |
| 14 | 全程比较正式索引、入口、产物、归档、调度和个人状态。请求 publish 即使允许位为真也阻断，所有保护路径原样 |
