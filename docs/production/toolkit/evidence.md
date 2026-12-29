# MAR M1-04 取档与证据

仅供 [#46](https://github.com/linko-zhao/mini-agent-runtime/issues/46) 隔离验收。遵守 [C03–06](integration-contract.md)、[本仓边界](domain-boundaries.md) 与 [V03/07/15](verification-matrix.md)。legacy 仍为默认。当前分支独立测试，不带 03，不运行 05，不修改现行记录、选择器、课件、工程、发布或调度。

## 本轮只读复核

在含固定 Git 对象、origin/main 和两条 origin/archive 引用的完整工作树用 Python 3.12 执行。测试先用临时库和合成进程回执做故障注入，指定历史开关后另在仓外独立冻结真实原件。真实取档测试的调度、进度与旧预览凭据为夹具，不代表已查外部实况。

```sh
TOOLKIT_VERIFY_HISTORY=1 python3 -B -m unittest discover -v -s scripts -p 'test_toolkit_evidence*.py'
```

[领域代码](../../../scripts/toolkit_evidence_domain.py) 将 02 验收后的主线固定为 baseCommit，另记实际 HEAD、索引、引用、状态和全仓前后清单。取 [固定记录](https://github.com/linko-zhao/mini-agent-runtime/blob/e7541a8424e99f5226642a5784c938617d3b64fc/docs/acceptance/L02/input.json) 的原 SHA256SUMS，与 2be7ae3bcd87a1a87241938233193d371c57e796 和固定记录提交的资源根逐项比对，七份 Go 文件另比工程 SHA。11 件含增强全量进入只读 source，原清单单存 control/manifest。任何缺件、增件、换字节、模式变化或路径逃逸均阻断。

C06 的 H 为规范 JSON 的 SHA-256。新候选以 H({files,schema="candidate.v1"}) 为 candidateId 和 inputDigest。历史 L02 保留 e6a0d7346bb9aa3c54434eeec73a47e9117c8d247c414ac79f9fcd4da1674ad8，另算 inputDigest 为 114d73c3d9d3dd1758e328127ab2390f34e45ebc5606af14c1bd3949ba5657eb。buildId 按 C06 绑定这两个值、mode、render、三锁、适配器文件和实测 runtime，排除时间、路径和产物。每次独占新 UUIDv4。身份算法可验新候选，当前入口只放行固定样本，不转移任何审批。

## 未来联验的操作边界

以下需另行授权 05，且 03、04 均验收通过。按[安装说明](../../../tools/learning-toolkit/README.md)在隔离仓内项目核验实装、环境和缓存。固定只读工作树，运行期间禁止其他进程改仓或写运行区。使用新建的可信本用户 0700 仓外目录，绝对路径无链接。TOOLKIT_RUN_ROOT 与 TOOLKIT_FAILURE_ROOT 分别为运行和外层失败凭据的父目录，两者及缓存、受保护对象不得交叠。

主控在脚本外前后只读核对远端 main、#41 固定头与候选状态、两条归档分支和 L01 冻结标签，留存实时证据。本地 Git 引用不能代替远端核验。另由获授权的只读采集方提供以下绝对路径。除静态退役决定外，均须在两端反映当时实况，采集时间、授权、来源和采集过程另留供独立复核。缺证或漂移即停，不能用测试数据替代。不要提交凭据或将令牌写进状态。

- 本次只保护当前 Cloud 获授权的仓外预览。按 [C06 补充](integration-contract.md#仓外调度与-cloud-预览补充) 设置 `TOOLKIT_CLOUD_PREVIEW_ROOT` 和 `TOOLKIT_PREVIEW`，前后核同一落点的文件、树或可证缺席。个人设备旧预览不纳入、不访问。
- `TOOLKIT_AUTOMATION` 显式指向 C06 方案 C 的仓外只读退役决定投影。历史身份依据为 `63ae49f8d2ad2ea8ad74bfae35f6630ad496d972:docs/refactoring/04-Refactoring-Roadmap.md`，以本仓 `AUTOMATION_ID_SHA256` 校验。独立验收方核对合并契约中的所有者授权与任务范围。可复用同一静态投影，两端各自读取并封存 automation 见证，离线复核 H(完整对象)。无须调度查询或删除回执，禁止设置 `TOOLKIT_DELETION_SHA256`（含空值）。若显式使用暂停或已删除兼容路径，仍按 C06 逐端核实实况，仅删除路径须取得独立核准指纹并复核原件及当前权威缺席证据。查不到任务不能判为删除或自动改走退役路径。
- `TOOLKIT_PROGRESS` 仍须显式指向获授权的非空学习进度 JSON 对象。用户确认本轮从零开始，两端采集零基线时只用 `{"completedLessons":0}`，以 H(该对象) 留证。completedLessons 只收非负整数，零值不可混入其他字段，不接受布尔值或字符串。其他合规旧投影继续按原授权核对。缺失不补零，不以发布数量、候选、工程进度或历史课程推算学习进度，也不据此更新选课、发布或工程状态。

下列为未来命令示意。doctor 可加 --mermaid；check 和 build 都必选 --mode single 或 directory，加 --enhanced 时显式传 render.json，构图标记来自原件。先保全外层 stdout、stderr 和实际退出码。每次新调用 stdout 首行给出 runId。复跑把同组已成功封存首跑的 UUID 作为 --peer 传入，不能覆盖旧记录。

```sh
python3 -B scripts/toolkit_evidence.py doctor --mermaid
python3 -B scripts/toolkit_evidence.py check --mode single
python3 -B scripts/toolkit_evidence.py build --mode single --enhanced
python3 -B scripts/toolkit_evidence.py build --mode single --enhanced --peer "$first"
python3 -B scripts/toolkit_evidence.py verify --run "$second"
```

先看外层同 UUID 的 failure.json，有则拒收。缺封存或进程被杀也拒收，保留现场并由外层按 C06 记录中断。检查 R/handoff.json 的完整文件表与摘要，交接时独立保存该文件摘要。摘要用于完整性核验，不提供签名。verify 在原位置、同版仓库和解释器下重读 control/call.json、request、result、外层流、命令元数据和原始流，重算七份记录、输入与产品清单及同组对比。不可用外层失败区时检查外层 stderr。所有阶段均保留已有原件，修复后换新 runId。

退出 0 仅表示本次成功，首跑复现状态仍为 skipped；1 为证据完整的 Toolkit 内容失败；2 含 Toolkit、适配器或证据失败，分查 errorSource 和原始返回。保护漂移或必需凭据缺失优先阻断。复现成功仍须另做专业、交付和回退验收。

## 故障回读

等待适配器期间发生中断，即使没有外层调用结果，仍按请求回读已落盘的完整命令前缀。保留原异常和各阶段实测结果，不推定外层退出码，不补写回执，总判 2。诊断的 file 字段仅在 code 为 USAGE 时允许空串。

- 两个仓外根均须避开当前仓登记的所有工作树、独立 Git 目录和公共 Git 目录。Git 对象号按本仓对象格式核对完整长度。
- 只有省略 `--peer` 才是首跑。空串、非规范 UUIDv4、本次 UUID 或非 build 动作指定 peer 均阻断。
- 回执缺失、外层 stdout 不符或任一命令日志不全时，逐阶段核验到最后有凭据的命令。先从 result.json 与 adapter.stdout 分别识别已声明的命令，再按磁盘日志核实结果。中间整组缺失或任一方列出但未留日志的阶段按缺证拒收，即使 commands 目录整体缺失也记 fail，不补造退出码。stderr 缺损仍保留已核验的 stdout 诊断，其他完整阶段照实记录。成功回执不能留有 stage，含失效链接。CLI 原码与适配器归因不同时，另核适配器 stderr 的异常信息。无依据的错配按证据失败处理。
- 两路外层日志分别封存。写失败时保留调用结果与另一流，尽力把原始流和 failure.json 写往外层失败根，运行内不封存 handoff.json。外层也无法写入时从调用端 stderr 核对失败信息。
- 信号沿用 Python 标准名。SIGRTMIN 与 SIGRTMAX 之间的实时信号用 SIGRTMIN+十进制偏移表示，例如 SIGRTMIN+1。范围内无标准名的其他信号用 SIG 加编号。信号中止时 exit 与 launchError 均为 null，保留已捕获的原始流。
