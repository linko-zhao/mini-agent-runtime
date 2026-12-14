# 独立审查 2 · 自动执行与证据交接

本次按封存版本审查。两个首课运行均展示了由 Codex 主控接续派工、CLI 按双审结论推进、不同身份修订与复验的过程。未见要求用户逐次签字、沿用旧版批准、单席放行或越权发布。**两份取样断点均在 S7，不能据此认定 Verified 或 S8 完成。** 有一项可复现的恢复限制，以及一处被拒收材料的历史引用差异。

## 版本与复核方法

| 仓库 | 封存实现 | 当时的 origin/main | 取样的运行历史文件 |
| --- | --- | --- | --- |
| MAR L01 | 67a9980 | 159ba6fc | mar-20261214/history/39ae663d557fffc1d7528d2eb1828fe74e642d3e9d2efcb38fb8a5aae829e2b8.json |
| MBI 01A | 0e7be56 | db9ad744 | mbi-20261214/history/50057aaaeb62596f60dfbd3695094b880453ba2f1595e47ff4cacea7efda1543.json |

按各仓 Agent 入口、生产契约、角色提示、记录模式、领域及渲染规则、控制器手册与本仓 CLI 说明检查。执行 `git ls-remote origin refs/heads/main`，两端均与本地引用及运行记录相符。用 `git diff --name-only origin/main..HEAD` 核查正式目录、索引、归档和工作流，未见变更。两仓 `scripts/course.py`、`scripts/course_engine.py` 分别字节一致。目标为 preview，两项权限均关闭，发布轴为空。入口拒绝 publish，操作前重查工作区和授权路径。未访问或操作调度平台。

在原检出和匹配的 Python、Go、Chromium、Playwright 路径下，直接执行以下只读命令。各命令独立退出 0，表示查询成功。未对真实运行写入或代行任务。

```sh
python3 -B scripts/course.py status --root "$ROOT" --run "$RUN"
python3 -B scripts/course.py report --root "$ROOT" --run "$RUN"
```

另用独立 Python 程序逐条回读任务包、回执、报告头、必检状态和证据引用，重算候选及页面 ID，使用 `git cat-file blob` 核查历版输入，逐版比对两次输出。复核了 6 份构建清单中 67 条命令的退出码及日志摘要，5 个成功页面的双构建字节相同。检查 8 份已收件浏览器清单中的单文件 URL、HTML 摘要、截图与日志引用，均有窄屏、宽屏及原生 200% 记录。此次未重跑浏览器，未独立逐图评分。

## 真实交接与整改

- MAR 取样至主控日志 `160631428561-bind.json`，34 次调用中 30 次退出 4，2 次查询退出 0，2 次拒收退出 3。19 个任务已绑定，17 份报告封存，1 项拒收，1 项在途。首建 `build-67aa646c08a8` 第六条命令退出 1，I3 归因正文解释和源码绑定间隔。内容整改后由 88a70b4 换至 9112ee2，换两席复核，随后重建。I4–I9 经页面整改及新双审关闭，I11 滚动提示仍待复验。内容、页面分别消耗 1/3、2/3。
- MBI 取样至 `160708736240-bind.json`，28 次调用中 25 次退出 4，3 次查询退出 0。17 个任务已绑定，15 份报告封存。候选仍为 822aae3，Reviewed、Content Ready 分两次提交。三版页面分别来自 6477ada、d82f479、0e7be56。I2–I10 已由新双审关闭。I11 跨折叠历史定位修后已重建，两席在途。内容、页面分别消耗 0/3、2/3。
- 两仓共 36 个不同 Agent 标识，均区别于主控。回执中身份、任务、登记时间、派工摘要、空上下文标记彼此相符。审查输入未纳入旧 review.md，也未发现其他席位身份。抽查当时平台活动名单可对上 MAR 第二轮整改及 MBI 第三组页面席。历史回执为主控据工具结果登记的记录。CLI 可校验一致性，无法认证平台历史上下文、共享机器上的实际读取边界或逐图阅读行为。
- MAR 首席 `functional-119bc8cefc44` 的 `history/66bbb6b4…rejected` 原报告摘要可核。其引用的 smoke.stderr 原为零字节，原路径现为 274 字节的空输出说明，任务目录 review.json 也已更新。按拒收原报告逐项重算，只有该日志路径摘要不符。复收被拒，换为 `functional-a4e21fb512dd` 后实测结论仍为 fail，进入整改。该拒收件没有计为通过。以后应将补充说明另存新文件，保留原路径字节。

## 恢复限制与验收建议

**P2 · 仅环境导致的未验证报告一旦封存，普通重试无法补证。** 两仓 `scripts/course.py` 第 675、833–839 行和 `docs/production/controller.md` 第 63 行。用各自 `tests/test_course_cli.py` 中的 Run 在一次性隔离仓执行，复现步骤如下。

1. 启动 preview 夹具，分别登记 teaching 和 technical。前者提交符合模式的 fail，无发现，最后一项必检为 unverified，说明缺少工具。后者正常通过。
2. 两次 `resume --task … --collect` 分别退出 4、3。第二次提示 `failed or incomplete review: new evidence required`，待办为空。
3. 工具可用后，原样 resume 仍退出 3。对教学席执行 `resume --task … --retry 'dependency available'` 退出 3，提示 `cannot replace a sealed review`。

该分支保守阻断，未造成假通过。两份实课断点均未命中。手册应明确普通补派适用未封存的无效提交。若扩展补证，须保留原件、区分环境缺证与实质否决、复核同一对象、换新身份、保持预算并验证不能抹去负面发现。根因未明、硬门禁争议和既有封存否决均不能靠换人绕过。

本地 resume 负责复核断点、返回任务和处理显式交接。独立派工、证据阅读、根因判断、授权核对及 MBI 状态投影仍需具备对应工具的 Codex 主控与专业席位。未验证第二个全新主控从头复现、外部常驻执行器、正式发布或定时生产。上述判断仅对应表中提交和断点，后续交付以最新独立 S8 报告为准。
