# 从已存在的 Markdown 候选接续生产

第七批 L02 的 [M2-09 A](L01-L02.md) 使用下文 M2Content，显式传入 limit=2、page_limit=2、target 为 content。内容审查发现 P2 时只在 reason 写清影响与建议，保留在原报告，免试修和专门复验。P3 记录影响与暂缓决定。

在 Codex 中给唯一主控以下指令，替换尖括号中的值。提供授权原件，明确课号、仓库、版本、预览目标、可写范围及有效期。无需转交席位报告或手工签字。

> 请作为唯一主控，按本仓 docs/production/ 契约，在 <记录根> 恢复 <课号> 的隔离预览生产。依据本次授权和现有 Markdown，未有有效断点时用独立的 preflight、research、design、author 依次核证和冻结。按 controller.md 调用本仓 CLI，逐次创建空上下文子 Agent，自动完成双审、整改、构建、验证和交付。禁止发布或调度。缺证时保留原件并报告具体恢复条件。

## 执行边界

- 本地 CLI 处理版本、摘要、证据引用、任务交接、门禁、重试和断点。用 Python 3.10+ 和 `jsonschema==4.26.0`，另按 [domain.md](domain.md) 安装本仓工具。使用有完整历史和最新 `origin/main` 的隔离检出，记录根放在仓外。在本次隔离检出中使用同一工具环境和路径恢复。所有写命令必须提供主控身份，子任务使用任务包对应的主控 ID 并独立登记自己的身份。
- 主控负责核对当前远程引用、授权原文与时限、角色隔离、真实启动凭证和实质证据。CLI 无权创建平台身份，也不能凭回执文本证明对方确实看过截图。子 Agent 不委派。没有真实调度环境不能完成审查。
- 当前入口面向已有候选。S1–S3 的研究、设计、写作由主控按 [提示词](prompts.md) 组织。独立常驻执行器、自动选下一课并创作、正式发布与调度均未接入。

本仓说明见[领域操作补充](mar-cli.md)。

## 首次导入

`ROOT` 是授权的仓外记录根，`RUN` 是本次唯一 ID，`ID` 是课号。`CTL` 使用当前主控真实身份。运行目录记作 `R=$ROOT/$RUN`。

1. 主控在 `$R/authorization/` 保存授权 JSON 与原件，字段见 [记录契约](records.md)。本批目标为 `preview`，两项权限均为 false。核实主线，保存 `git ls-remote origin refs/heads/main` 原始输出为同目录的 `main.txt`。按 [领域规则](domain.md) 区分开工主线和工程基线。记录本次允许的所有仓内路径，包含相对主线已获授权的工程变更。
2. 在 `tasks/<role>/` 依次为 preflight、research、design、author 预登记任务。每次仅将对应角色提示、任务头、允许写入范围和必要上游材料交给新 Agent。保存 `dispatch.json`（含 UTC 时间 at、范围和任务头摘要）、`receipt.json` 和实际 `result.json`。任务 ID 使用角色名，初始轮次 0，候选与页面 ID 为空。按 S1 适用矩阵在授权目录 `matrix.json` 记录各前置角色必检 checkId 数组。每项实际检查附本席日志或其他原件。旧版 Reviewed 的判词不随输入传递。
3. 核验四项回执和证据。提交批准范围内的源和工具，禁止直接编辑生成的页面。已冻结的源文件不得只留在未提交的工作树。

```sh
python3 scripts/course.py resume --controller "$CTL" --root "$ROOT" --run "$RUN" --lesson "$ID" \
  --authorization "$R/authorization/preview.json"
```

## 断点循环

```sh
python3 scripts/course.py status --root "$ROOT" --lesson "$ID"
python3 scripts/course.py resume --controller "$CTL" --root "$ROOT" --run "$RUN"
python3 scripts/course.py report --root "$ROOT" --run "$RUN"
```

按 JSON 中的任务清单处理。退出 4 表示仍有工作，3 表示阻断，2 表示参数错误。查询的 0 只表示读取成功。收齐并独立封存同轮两席后才汇合。

1. 为每条新任务用 `collaboration.spawn_agent` 且 `fork_turns="none"`。只给该席 `packet.json`、过滤掉旧审查意见和身份的实际教学输入、所需固定原件以及该角色提示。独立副本按清单复算 SHA-256。复审只加匿名问题与变更。页面每席使用单独目录中的同版单文件。严禁传递整个运行目录给双审席。
2. 将真实派工工具名、`fork_turns`、真实返回值 `response.task_name`、`agentId`、`taskId`、UTC `registeredAt`、所发 packet 原始字节的 `dispatchSha256` 保存为独立 JSON。前置任务使用 dispatch 原始字节。主控登记回执，任务报告按 packet 头绑定实际身份。
3. 席位按 [记录契约](records.md) 和任务包检查矩阵执行。审核席只交 `review.json` 与证据，其余交 `result.json` 与原件。主控复验覆盖范围与真实凭据后收件。不得把自行填写的通过标志用作证据。

```sh
python3 scripts/course.py resume --controller "$CTL" --root "$ROOT" --run "$RUN" --task "$TASK" --receipt "$RECEIPT"
# 仅已派工的独立构建者在 S6 执行下一条
python3 scripts/course.py build --controller "$CTL" --root "$ROOT" --run "$RUN" --task "$TASK" --execute
# 主控在该任务实际完成后收件
python3 scripts/course.py resume --controller "$CTL" --root "$ROOT" --run "$RUN" --task "$TASK" --collect
```

## 各席交接

- 将问题定位前缀写作 `content:` 或 `page:`。前者包括正文、附件、图与绑定。后者限构建、Adapter 或呈现输入。无权处理的上游故障或无法判断的根因须阻断查因。修订只能改获准的输入，按任务包在 `artifacts/fixes.json` 对每个匿名问题登记 findingId、before、after、regression，保留试修依据及风险。提交修订后再收件。每次复审两席都须逐项复核所有待验 ID，同时重做各自完整检查。
- S6 由构建席先按领域要求准备依赖，再执行双构建。报告的 artifacts 登记两份 HTML 与 evidence/build.json，逐项核对 C01–C06 和领域回归。无输出时保留失败日志，不借用以前的预览。
- S7 两席各自断网运行，逐条核对 `requiredChecks`。在至少一项检查中引用 `evidence/browser.json`。登记 HTML 的 htmlSha256、含版本的 browser、单文件 url、offline、nativeZoom、widths、keyboard、reducedMotion、noJS、screenshots 数组与 log。截图和日志按运行相对路径与 SHA-256 引用。分别附宽度为 320、390 和宽屏的 PNG。log 引用 MAR 原生 smoke JSONL 或实测 JSON，后者含相同的 htmlSha256、widths、nativeZoom 以及 exitCode，另附原始浏览器日志。实测 320、390、1440 CSS px、断点与原生 200% 缩放。视觉席必须自行逐图查看。
- S8 独立交付席可读全部报告和证据，复算内容与页面身份、门禁、授权、最新主线及保护路径。主控仅在交付席通过后交付已验收原字节。查看 `run.json` 各状态轴和下一动作，不能把一次构建成功或单席通过报作完成。

跨机复制的运行包可离线复核。继续执行还要恢复完整 Git 历史、基线和工具路径，核对授权时效及原主控已停止，不能把复制件当作新的写入授权。

## 中断与排错

- `review`、`build`、`verify` 分别限定 S4–S5、S6、S7。跨阶段使用 `resume`。课号有多个运行时必须显式指定 `--run`。在默认仓外根启动的运行可省略 `--root`。
- P0 先保全证据并停止受影响操作。主控核实根因与隔离情况后，将 UTF-8 JSON 记录交给 `resume --controller "$CTL" --root "$ROOT" --run "$RUN" --containment "$FILE"`。记录包含 issues（匿名问题 ID 数组）、at（带时区时间）、action（实际止险动作）、target（本次候选或页面 ID）和 evidence（实际证据引用数组）。此操作触发后续整改，不能批准交付。
- 任务失败后保留原回执和证据。已消除故障时用 `resume --controller "$CTL" --root "$ROOT" --run "$RUN" --task "$TASK" --retry "$RESOLUTION"` 登记原因并换新席位。每次均重新检查输出的任务、轮次、身份和实际摘要。若规则、授权、工程事实或主线已变，先重新核证。原记录不得用新报告覆盖。
- 本地命令仅校验本地引用和留存证据。提交结果前由交付席重新查询远端主线，主控比对受保护路径及交付副本的字节。全自动外部调度、独立外部凭证认证和正式发布均未提供。

## 前置适配器的文件接口

每个角色在自己的任务目录内交接下列 JSON。引用路径以运行目录为基准，教学输入的路径以仓库为基准。启动回执必须来自实际派工。可在验收包的 `tasks/preflight/` 对照完整实例，不能重用其中的身份或结果。

| 文件 | 必要数据 |
| --- | --- |
| header.json | version 为 1.0.0，runId、lessonId、taskId、role、agentId、candidateId、pageId、round 与本次派发一致。预分配的 Agent 名必须与平台返回的标识相符 |
| dispatch.json | at 为带时区 ISO 8601 时间。header 为 header.json 的文件引用，baseline 为授权工程提交，mainCommit 为主线提交，scope 为仓库相对的课件目录，prompt 为 `docs/production/prompts.md#<role>`，fork_turns 为 none，write 为路径数组 |
| receipt.json | tool 为 collaboration.spawn_agent，response 为真实返回对象，taskId、agentId、fork_turns、registeredAt 和 dispatchSha256 按上文登记 |
| result.json | 使用 run.schema.json 的 $defs/result。每项必检 ID 与 matrix.json 对齐。产物、日志和引用证据均保留原始字节 |

write 只列本席的 `tasks/<role>/evidence`、`tasks/<role>/artifacts` 与 `tasks/<role>/result.json`。author 可另列获准的课件目录。每步都先实际核查结果再派下一步。为防止误把历史任务视作本次通过，缺任一有效前置记录时不能启动 S4。

## 主控交接

本地恢复沿用同一个隔离检出。S7 需要明确的完整 Chromium 和 Playwright 路径，主控在 S6 收件前按本仓领域操作补充准备并持续使用相同环境。收件时核对真实证据和指纹。若前置导入未成功，先保留失败记录并修复前置材料再重新导入。尚未成功建档时没有可用的运行断点。

仅当旧主控已停、无在途任务且获准交接，使用 `resume --controller "$NEW" --root "$ROOT" --run "$RUN" --handoff "$FILE"`。JSON 记录 from、to、at、stopped、noInFlight、当前 head、runSha256 和证据引用 evidence。先核对实际锁和现场，缺证即停。不要靠删除锁接管。

在仓库根分别运行 `python3 -B tests/test_course_recovery.py` 与 `python3 -B tests/test_course_retry.py` 复查异常路径。测试仅用临时数据，不会启动正式生产。

## 主控核查与复现

派单前核对工具返回的独立身份、上下文是否从空白建立、可用并发数和历史角色清单。同一轮可以排队，只有一个空闲席位时顺序派工，第二席仍使用新的空白上下文。缺少隔离能力时停止，并保存阻断原因。主控不得向下一席转述上一席意见。上下文隔离依赖实际平台，本地收件只能比对身份及凭据。

遇到必须通过的检查未执行、两席对同一事实的证据矛盾且无法裁定，或问题根因不明时，不得自行代签。主控保留已完成任务的原件，在进入下一步前阻断并安排独立核证。记录失败条件、实测对象和补证范围。对有定位和证据的缺陷，即使另一席未发现也需按严重性处理。不得将补派用于绕过整改预算。恰好用完最后一轮仍可复验，禁止继续扣减已经用完的预算。预算计数异常必须查清并恢复可信断点。

在仓库根安装上文所需依赖后运行下列命令。公共行为使用临时 Git 仓库和隔离夹具。两仓的标准输出可逐行比较，日志单独保留。

```sh
python3 -B docs/production/check.py
python3 -B tests/test_production_contract.py
COURSE_TEST_TRACE=1 python3 -B tests/test_course_cli.py
COURSE_TEST_TRACE=1 python3 -B tests/test_course_recovery.py
COURSE_TEST_TRACE=1 python3 -B tests/test_course_retry.py
COURSE_TEST_TRACE=1 python3 -B tests/test_budget_guard.py
```

第一条检查规范自身。第二条把同一组用例交给本地控制器，SKIP 标明无法由本地接口完整观察的项。正式发布、调度平台与外部裁决均不在本地执行范围。后四条测试用新进程驱动 CLI，独立于真实课件的 Agent 结论。

## 封存审查的复核与补证

- S5、S7 和 S8 按各自任务包的每个 `findingId` 复核，提交本席证据。既有 P2 残留仍存在时写 `residual`，须有原整改的试修、影响、风险、原因和建议。两席结论不一致或另报同一问题仍开放时，按开放问题重新分流。漏核、缺试修依据或硬检查不通过均不得放行。
- 双审已收齐且因必检项 `unverified` 或 `not_run` 阻断时，先核实环境问题及修复凭证。仅在双席均无发现、无待复核问题、其余检查全通过，且每个未通过的报告均有必检缺口时，才可对未完成验证的席位执行下列命令。主控必须核实缺口原因，CLI 只能验证记录中的状态和证据。

```sh
python3 scripts/course.py resume --controller "$CTL" --root "$ROOT" --run "$RUN" \
  --task "$TASK" --retry "$RESOLUTION"
```

`TASK` 填原席位任务 ID，`RESOLUTION` 写已排除的故障及依据。按新任务包另派全新独立身份，重新执行完整检查并封存。另一席结论保留，旧报告、回执和证据继续校验，候选、页面及预算不变。若两席都需补证，先完成一席再处理另一席。不得用此入口替换实际失败、交付独审或已有发现。主线、规则、授权或冻结输入变化仍按原契约重新核证。

运行 `python3 -B tests/test_course_followup.py` 验证。测试在临时 Git 仓库用真实 CLI 进程和模拟席位、浏览器证据运行。

运行 `COURSE_TEST_TRACE=1 python3 -B tests/test_course_followup.py` 验证残留复核、阻断条件、补证回执和旧证据保全。

## 末轮试修边界

同一根因预算已满又发现新的 P2 时，控制器只派空写权的隔离试修。原产物保持不变，并重新派发独立双审。试修后同一问题仍开放或两席无法一致关闭时，恢复命令返回阻断并保留原因，禁止在同一条件下重复试修。使用 `COURSE_TEST_TRACE=1 python3 -B tests/test_trial_stop.py` 验证末轮试修、复验分歧与新问题隔离。

## m2.v1 · 获权 S1–5 派工

仅供显式获权调用，既有 1.0.0 CLI、构建缺省、发布和调度不变。主控先核本次授权原件、时限、工具版本、真实源与门禁，按[记录接口](records.md#m2-04-离线记录接口)准备五区。嵌套根的父目录须在预检前获权准备好。传给脚本的 context、basis、research 为本次核实的领域事实、批准依据与原件证明，缺证不代填。入口为 scripts/course.py 的 Python 接口。

1. 主控使用 `with M2Content.start(auth, requested, context=context, controller=controller, basis=basis, research=research) as flow`。保管 flow.session.root.name 和 flow.context，重启时以原 ID、原课锁和当前核准证据调用 `M2Content.recover(auth, run_id, context=..., controller=..., basis=..., research=...)`。待对账或有在途任务时先核对实物，不能凭超时接管。
2. 从 `flow.next_roles()` 取待派职责，按 `flow.dispatch(duty, agentId)` 预留新席，确认落盘再用全新空上下文直派。仅给本席 tasks/任务号/packet.json、该职责说明及获准输入。真实启动后按上文 receipt.json 留 tool、fork_turns、平台返回原件、UTC、任务与派工摘要。执行者只写自己的 result.json 及 packet 所列授权对象。退出失败、报告缺失、证据错版均不作通过。
3. 用 `flow.receive(duty, agentId, launch)` 核实际派工回执与本席产物。主控仍须核实真实来源、空上下文和检查实质。S4 两席先分派再收件，审查污染时先停原席，`flow.reject(duty, agentId, reason)` 封存错件，换新席。P0 先隔离，未知原因派 diagnose 只读，硬伤按最早阶段重做。内容和页面预算默认各三轮，首派 repair 时落账，不因恢复重置。超限、输入无进展或未知写入先停。
4. 同版双审及专业项齐全自动记录 Reviewed 和 Content Ready。内容目标另派 delivery 复算既有内容清单与目标身份，不向 out 写入，不记正式交付。页面目标只在原锁重核建页资格后交 flow.session 给 S6。未实现阶段不以派工成功代签。

S4 收件细则优先于旧版仅凭问题清单判断的约定。每席须在 `m2_submit` 另交 `verdicts`，键与 `findings` 一样完整覆盖任务包检查和逐项复验，值只能为 PASS、FAIL 或 BLOCKED。每项均需独立证据。FAIL 必须关联 P0/P1 整改，BLOCKED 停止批准，不接受省略、默认通过或不适用。旧式报告不得沿用为新版结论，变更 contentReview 依据，重派两席。只变更研究批准依据时重走研究、设计、同稿冻结核对和盲审，不派可写整改，不扣次数。

S3 冻结异常由冻结席的 `m2_freeze` 封存原始错误。主控先查旧席已停和写入副作用，确认后方可用 `receive('freeze', agent, launch, stopped=True)` 收失败记录。仅可定位为 S2 或 S3、且临时稿件及 Git 对象和冻结引用均与派工时相符时允许重派。否则保留现场、停止写入。首冻失败同样保留首败，退至对应阶段后按首次派可写整改扣预算。

### m2.v1 的 S4 调用与试修

本节替代 prompts.md 中 S4 的旧调用示例和 P2 填表方式。教学、技术两席独立提交 `course_engine.m2_submit(packet, findings, verdicts=verdicts, defects=defects, blind=True, enhancements=enhancements)`。每项检查在 findings 填具体证据，在 verdicts 独立声明 PASS、FAIL 或 BLOCKED。未指定增强检查时 enhancements 给 None，有增强检查时逐件给出核验依据。不得省略复验项。

- 新 P2 只给 severity、reason 和 resume。主控按根因退回，整改席在 attempt-N 记录第 N 项具体尝试，改稿须重冻并重派双审。预算用尽后仅允许一次 trial，将原稿及资源复制到本任务 result.json 同级的 trial 目录，只改副本并保留全件。不得改动交付输入、重置预算或用旧审查结论。原件不变也须重派两席；仍需试修则停止。
- 两席对原问题分别填写 retest-N 及证据。确认残留时沿用原 reason 与 resume，补 decision 说明保留原因、risk、impact、recommendation，并填 retest 为对应 retest-N、attempt 为本包 attempts 中该项的 digest。主控核对同一尝试和两席该项 PASS 后才可保留。占位说明无效。P3 列出具体影响 impact，decision 只收“采纳”或“暂缓”。

### m2.v1 候选 S6（M2-06，显式授权的隔离入口）

现行 CLI 和缺省 legacy 不变。新稿缺省 legacy 时暂停，禁止强喂旧渲染器。限同一运行 S5 已批准，控制席经 M2Run.audit 同课重核建页资格后，按以下步骤使用 Python 接口。无授权或保护凭据退 S1，事实变化退 S2，改源或换件退 S3，漏审增强退 S4，配方、输出、调用中断或证据损坏退 S6。保留原始双流、退出码、现场及合格预览，查清未知副作用后重新派工，不覆盖旧调用目录。

1. 按 [M1 取证](toolkit/evidence.md) 备好外证、固定版本及只读实装。由于 04 要求课程主仓和 S3 副本保持原清单，先在授权临时根下准备独立 Git 转换副本 `adapter`，用只读导入方式从 S3 副本取齐固定三提交和 `refs/m2/<recordCommit>`，不共享对象目录，不修改工作稿。扫描开始后至复核结束全区禁写，临时根下另建互斥的 0700 `runs`、`failures` 分别设为 TOOLKIT_RUN_ROOT、TOOLKIT_FAILURE_ROOT。三个锁、作者规范、正式五件及安装证据按 C01，缺证拒绝。
2. 控制席 `task = course.dispatch_build(session, duty, agentId)`。先 execute，再 verify，按上方身份规则各派新席。每席只取自己的任务及相应只读证据，核包内矩阵，以 `course_engine.build(session.root, session.run, task, execute=(duty == 'execute'))` 生成独立结果。执行席独占两个新调用，各按同一授权配方进行 check 和 build；复算席只读取档、保护、实物、原始流和七份 C06 记录，禁止再次转换。无增强只验 Plain，四组合仅在接入迁移或相关条件失效时执行。
3. 每席返回后，主控用 `course.receive_build(session, task, launch)` 核本席结果及真实派工凭据，launch 的 dispatchSha256 取 task.receipt.sha256。重启先在原锁下重新 audit。仅双席同版且实物一致记 Built。停于 S7 入口，不签页面、专业、交付、默认切换或发布。专项回归用 `python3 -B -m unittest discover -s scripts -p m2_test_build.py`，真实四组合、双引擎和外证另核。

S6 收件细则（显式候选路径）

- 发包和复核都要求 S4、S5 同一选择与输入摘要。只读复核两席原包、真实启动凭据及本版逐项 PASS。增强还要逐件核对所审字节、整页权限和离线绑定。执行与复算席各自按任务包列出的检查项核实物，完成 `build` 读回后分别调用 `course_engine.s6_submit(root, run, task, checks)`。每项格式为 `{"C01":{"verdict":"PASS","evidence":"独立核实的原件位置及依据"}}`，按实际结果写 PASS、BLOCKED 或 FAIL，缺项、未过或同一回执串用均不记 Built。
- 任务写界中 `temp/runs/<id>` 与 `temp/failures/<id>` 相对于临时根，仅执行席可写。其余相对本次运行记录根。每席独立存观察和判断，执行席另将 control、evidence、handoff 及外层失败材料按调用独占存至 `build/evidence/<id>`，不复制页面。复算和收件要重读两轮档、比对日志副本，重扫当前 Local 及外证，拒绝轮间和收件前漂移。未通过时归档首败并隔离，不能覆盖已有产物。
- 先恢复原运行、审计并读回已有结果。中断须核实旧席停工、读取获权写界全部实物，用独立观察与 `course_engine.s6_effects(root, run, task)` 结果对照后才可 `course.stop_build(session, task, stopped=True, observed=独立观察, reason=处置依据)`。未知写入保持阻断。执行中断重派新号，复算席中断只换新席核原输出。双方收件核准后才写 Built，重送须用同一原始启动凭据。
- 已收执行回执后若实物截断，先停工，未收的复算席先按上条 stop_build 对账。调用号已落账、尚未登记任务时也须排除在途写入。由独立席调用 `course.build_attempt(session)` 只读清点本次所有调用的日志、失败区和产物，主控确认全部旧席已停后调用 `course.quarantine_build(session, stopped=True, observed=独立清点结果, reason=损坏或中断依据)` 重新逐项对照。缺证或漂移保持阻断。同配方重建保留 S5、旧调用和首败记录，只撤销当前调用，原课在 S6 重新派执行和复算席。仅复算席中断且实物完好时不要隔离调用，直接按上条换席。
