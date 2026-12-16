# 双仓门禁独立复验

本次仅核验 MAR `27f4a27c5fd16a7fdfcadcd375e961ef811f89dc` 和 MBI `f3dbb5b674f3c97ca8b9d81102d36cd876afa8015956477fe530f8d76508e43d`。前次两项 P1 的原复现已通过。在相邻的失败条件下仍能得到错误完成状态，详见下文。全部资料、回执、页面和浏览器观测均为隔离合成夹具，仅工具路径探针使用真实 Chromium 及 Playwright。未访问实际运行、候选或成品，也不作课程验收。

## 已通过的原复现

- 默认浏览器路径可用但缺显式环境变量时，收取构建报告退出 3，停 S7，保留 Built，无待派页面任务。补入相对路径仍阻断。按两仓手册填写绝对路径后恢复退出 4，同一页派双席。已完成后分别取消变量、移走实际可执行文件、指定缺失包、改用无执行权限的文件，`status` 和 `resume` 两仓均退出 3，S7 Blocked，保留 Built 与 pageId，清空 Verified。原样还原后退出 0。改用同一 Chromium 的另一绝对路径，查询退出 3，恢复退出 4，重派双席，未扣轮次。
- S4 technical 报 P0，止险、一次整改、新双审及交付通过。损坏 `I1.evidence[0]` 的 technical-input.txt 后，查询及连续两次恢复均退出 3，S4 Blocked，无待派任务。还原原件才回到 S8。随后损坏早期通过的同批另一席证据，触发新双审，双席任务包均包含 I1。重新交付，确认原 technical 已退出 valid，再次损坏同一原件，仍持续阻断，原件还原后恢复，预算仍为 1。详见 `final-common/*.probe.log`。

## 两仓仍需处理的复现

**P1 · Playwright 模块入口已不可用，仍维持 Verified。** 各仓均用本提交对应的 smoke 脚本、Playwright Core 1.62.0 隔离副本与 Chrome for Testing 151.0.7922.34。以 `chromium.executablePath()` 解析临时目录路径，建立临时链接并运行 `--version`。显式配置已完成后只改名 `require.resolve` 找到的包入口，保留 package.json。与 smoke 相同的 `require` 调用退出 1，Cannot find module。查询及恢复均退出 0，S8 Completed、Built、Verified。见 `final-common/*.probe.log` 的 Isolated module 段。`scripts/course.py:33–56` 只对模块清单取摘要，宜同步校验入口和模块可用性。

**P1 · 原始 P0 报告损坏，重审后仍可交付。** 与上文相同的 S4 失败和关闭流程，保留直接引用的证据，单独损坏原 technical 的 review.json。首次查询 S4 退出 3，恢复退出 4，I1 重开并交给新双席。完成两席与交付后，原任务不在 valid，原报告未恢复，`report` 仍退出 0，I1 为 fixed，原任务 checks 已明确标注 unverified。`status` 和 `resume` 都返回 0，S8 Completed。见 `final-common/*.report-probe.log`。`scripts/course.py:433–440,472–503` 对归档问题直接引用取摘要，但在任务退出 valid 后跳过原报告。建议依据 issue.origins 持续核查对应原始报告摘要，保留来源。普通通过任务的过期证据可以继续走重派路径。

**同一证据保全缺口也涉及二级引用。** S7 visual 的 P0 经整改并重审交付。直接破坏原 C07.txt 在原任务退出 valid 前后都可靠地阻断于 S7，与 S4 结果一致。恢复原件后，只替换该问题直接引用的 browser.json 所登记的 screen.png，两仓 `status` 和 `resume` 仍返回 0、S8 Completed、Built、Verified。见 `*.probe.log` 的 nested screenshot 段。建议对失败证据内已登记的截图和日志分别核验字节摘要。`scripts/course_engine.py:308–309` 当前仅在页面审查通过时进入浏览器实测检查。失败记录可以不具备全套通过条件，仍需保证已有引用的完整性。

## 回归和证据位置

在 `/workspace` 运行，使用 `work/py/bin/python3` 和独立 `TMPDIR`。未改两仓和 `work/test-results`。输出位于 `work/final-common/`。两仓核心 `course.py` 的 SHA-256 为 `f33a101458136d61e3f8989f10c46e68707272da88e00ebe0e2264639a89a2df`，`course_engine.py` 为 `7c2c74e082effc7ebef9983517fbaf203088bf6da227796a1ed0cf216b3f40ed`。

- 应用回归命令为 `python3 -B work/run-final-common.py`，两仓各 14 项全部通过，均由新进程驱动真实 CLI，输入摘要与指定提交一致。两份 327 行轨迹逐字节相同，SHA-256 为 `205343ff0dad647e0fba86eb8d4e8246017d0bb0d2ce9611ce7f335dd2476b2f`，差异文件为空。结果见 `comparison.json`、`trace.diff`、两份仓名开头的 `.log` 和 `.jsonl`。对照内容包括动作、退出码、阶段、状态、四条状态轴、整改预算与待办角色，去除绝对路径、时间、任务 ID 等实例差异。
- 两仓根目录分别运行 `COURSE_TEST_TRACE=1 python3 -B tests/test_course_retry.py` 和 `COURSE_TEST_TRACE=1 python3 -B tests/test_course_recovery.py`，各 7 项均通过，分别记录 133 与 80 行，两组均跨仓逐字节相同。详见 `*.retry.*`、`*.recovery.*`。
- 探针代码位于 `work/gates-final-tmp/inspect_gates.py` 和 `report_probe.py`，在该目录以 `PYTHONPATH="$PWD/$repo/tests" TMPDIR="$PWD/tmp" ../py/bin/python3 -Bu inspect_gates.py` 运行，另将文件名改为 `report_probe.py`。repo 取两仓全名。目录下是指定提交的脚本、测试、生产协议的只读输入副本。探针成功退出仅表示复现符合日志，判定取决于其中 CLI 的退出码与状态。
