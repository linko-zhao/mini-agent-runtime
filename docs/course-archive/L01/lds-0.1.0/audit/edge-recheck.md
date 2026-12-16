# 末轮试修的止险入口与任务范围复验

**专项通过。** 原 P1 和 P2 两条路径均已修复。核对范围为下列两个工作树相对复验开始时各自 HEAD 的 `scripts/course.py`、`tests/test_trial_stop.py`。依据两仓 `docs/production/README.md`「判定与有限整改」、`records.md`「决策与断点」、`controller.md`「末轮试修边界」及先前 `trial-recheck.md` 的两条复现路径。

| 工作树 | 对比基线 HEAD |
| --- | --- |
| mini-agent-runtime | `11932aa24e12250d39249a288652bd8eb980084b` |
| modern-backend-infrastructure | `c9c6b4cf4e7be0386c98d51826dd50af39bff35a5cf5afed1514ca6436d8264c` |

复验期间两仓已有新提交。用 `git show <提交>:<文件> | sha256sum` 核对，MAR 修复提交 `91e070d2b7973dfbdf86d9ff38080bd6a4b54cb7`、MBI 修复提交 `91f14450ef98b49dcd56c2c169063105d8a22c17e4175269057727372f63018e` 中两个文件与实际受测版本均逐字相同。

| 工作树文件 | 两仓共同的 SHA-256 |
| --- | --- |
| scripts/course.py | `c8505caf426f6b138ce97b1569e2d412b11e6fed8cbe3fb7e13f8cca3711e377` |
| tests/test_trial_stop.py | `dfbf2a72a16f010f2b6753c9feacb6261943d761988e3cf33591b9794757bb44` |

## 核对方法

两个仓库分别从仓根执行。Python 3.12.14，临时 Git 仓和模拟运行记录均在仓外。独立脚本沿用 `Run` 与 `TrialStop` 夹具，调整原复现的断言，增加反序双审、页面路径、重复止险与交付重开。每次 CLI 都是新进程。

```bash
export PATH=/workspace/work/py/bin:/workspace/work/go/bin:$PATH
export PYTHONDONTWRITEBYTECODE=1 COURSE_TEST_TRACE=1
export TMPDIR=/workspace/work/edge-recheck/${PWD##*/}
mkdir -p "$TMPDIR"
git diff HEAD --check -- scripts/course.py tests/test_trial_stop.py
sha256sum scripts/course.py tests/test_trial_stop.py
python3 -B tests/test_trial_stop.py > "$TMPDIR/trace" 2> "$TMPDIR/result"
python3 -B "$TMPDIR/../verify.py" > "$TMPDIR/probes" 2> "$TMPDIR/probe-result"
```

两仓 `git diff HEAD --check` 通过。两处入口在 `scripts/course.py:693,730` 调用同一个 `remediate`。它按已登记的整改任务逐一回读封存包中的 `trial`，区分可写整改内的尝试与独立试修。整改发包、证据选择和登记使用同一个筛选条件（第 287、319、354、784 行），只处理本根因的 open 项。复审及交付另取适用的 open 和 residual 项。

## 结果

- 两仓各 4/4 项仓内测试通过，标准输出 97 行逐字一致，SHA-256 为 `9d1d896deaa08bc57fec0a8dfccddc8f6be954afbdf32badf0c000f024f15aa0`。普通汇合中，页面 C07、C08 失败后同一 P2 仍开放，内容两席则在检查通过时对同一项给出 fixed 与 residual。两种情况均返回 3、无待派，保留相应诊断与 1/1 预算。末轮可写整改虽已附尝试，仍可获首次空写权试修。
- 原 P1 复现路径中，内容 I1 试修后在 S7 重开，同时出现页面 P0 I2。仓内测试以页面为止险目标，仓外脚本以候选为目标。有效止险后均以内容试修已耗尽为由退出 3，无待派，任务、问题、候选、页面、预算保持不变。仓外重复提交同一止险凭证再核，状态仍为 Blocked。逐项回读两条问题证据、止险记录及其原件，摘要一致。每次 `report`、`status` 退出 0，普通 `resume` 退出 3，原因及状态无变化。
- 原 P2 复现路径在内容和页面两类均通过。由技术席或视觉席先提交 I1 residual 并在新位置报 I2，另一席再确认 I1 residual。检查第二张试修包，`issues` 和 `evidence` 仅含 I2，证据摘要正确，`trial=true` 且 `writeRoots=[]`。后续两席及交付包都含 I1 和 I2。两项均确认为 residual，交付退出 0 并进入 Completed。I1 的整改记录没有增加，I2 只登记自己的试修。候选、页面 ID 与预算均未改变。
- 反向验证 S8 交付席重开已试修的页面 I1，退出 3、保留 Built、撤销 Verified。原因列出 I1 和交付检查失败细节，未再派工。查询与恢复保持阻断。
- 仓外脚本两仓各 4/4 项独立补测通过。脚本还会自动发现所导入的 4 项仓内测试，重复项不计入补测。仅运行补测可用 `python3 -B "$TMPDIR/../verify.py" Probe`。两仓 `probes-only` 各 143 行，含状态轨迹和断言摘要，逐字一致，SHA-256 为 `6c7d30c28239a73471060caf9e84b39cd2e48f55ec2229d9d55844dc3e607600`。脚本、状态轨迹和测试日志留在 `work/edge-recheck/`。

## 风险与范围

同一凭证重复提交后，断点仍有 `paused=['I1','I2']`，`containments` 从一条变两条，系重复归档引用。未发生二次派工、另扣预算或放行。不能把归档引用数当成独立止险动作次数。未尝试穷举全部故障恢复、无效回执重派或跨版本迁移。领域、席位、浏览器和止险均使用夹具，结论仅覆盖上述控制器行为。本次未写仓、未读取或修改真实运行、未验证真实课程门禁、远程主线、发布或调度。
