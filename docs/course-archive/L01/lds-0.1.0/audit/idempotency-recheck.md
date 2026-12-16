# P0 止险凭证重复提交复验

**专项通过。** 两个基线均复现了 `edge-recheck.md` 提及的重复归档。两个候选在同一阻断条件下连续提交相同的有效止险凭证，第二次仍返回 3，保持 Blocked、无待派。运行目录中 202 个文件的相对路径、SHA-256、inode 和纳秒修改时间全部不变，含 `run.json`、断点和证据。问题、预算、任务、候选和页面 ID 不变。

## 受测版本

对比对象为 `work/idemcandidate/<仓名>` 与从正式仓指定提交用 `git archive` 取得的两个文件。隔离候选没有 HEAD，以下 SHA-256 标识实际测试的内容。依据两仓 `docs/production/README.md` 的有限整改与恢复要求、`controller.md` 的止险及末轮试修规则、`records.md` 的决策与断点要求复核。

| 仓 | 正式仓基线 |
| --- | --- |
| mini-agent-runtime（MAR） | `91e070d2b7973dfbdf86d9ff38080bd6a4b54cb7` |
| modern-backend-infrastructure（MBI） | `91f14450ef98b49dcd56c2c169063105d8a22c17e4175269057727372f63018e` |

| 文件 | 两仓基线 SHA-256 | 两仓候选 SHA-256 |
| --- | --- | --- |
| scripts/course.py | `c8505caf426f6b138ce97b1569e2d412b11e6fed8cbe3fb7e13f8cca3711e377` | `ddef7e06efe0cd750f3453f9f09181e90e468a0e503eb032d774d1e73ccc52c1` |
| tests/test_trial_stop.py | `dfbf2a72a16f010f2b6753c9feacb6261943d761988e3cf33591b9794757bb44` | `12187e545aeeaacab643084d3ca7395de39a854b1e3f3a494e1b7ebd3dfb3202` |

## 实验结果

仓内测试以页面 ID 为目标。仓外独立脚本以候选 ID 为目标，在内容轮次 1/1、I1 已隔离试修后重新开放、页面新增 P0 I2 的 S7 断点上，连续用相同文件调用两次 `resume --containment`。两次都校验原件，保留 I1、I2 暂停标记和试修已耗尽原因。两仓基线均从 1 条引用增至 2 条相同引用，决策从 44 增至 45，文件从 202 增至 205。两仓候选保持 1 条引用和 44 条决策，完整 CLI 返回对象相同。下表为候选各自两次相同的摘要，独立运行的时间和任务 ID 会变化。

| 记录 | MAR SHA-256 | MBI SHA-256 |
| --- | --- | --- |
| run.json | `de67e476b12a261b00fbd7e4c146111d2c801e5a00e09a38f26e52ddda02b9d9` | `f9e3613d5b2b69c8c92954e34d9aa15be62115d7f7195a2981f4d916b114159d` |
| 断点状态 | `fcaacfeeae0f17ded836b2b2f9db4051b4822a2220c964405d27c716859a6a25` | `07b1c82a7f0481c0342ce2652268b945104db6b3f1e46b6646d0f1bf2836281b` |
| 唯一止险记录 | `0a00e895a13e6b4d6c61f3ff97667cd7c814e32a9c5f32e31c727e12dd0da9cf` | `1aad6541937962b6d1d155de4fe547e31db3bed0d2f6eec62343c08ce9ebdf34` |

- 代码核对显示 `contained()` 仍先检查问题、时刻、动作、目标与原证据，归档后按引用去重，再调用 `remediate()`。异常返回只在止险入口、已阻断、无新决策、原因为同一文本且状态摘要一致时省去再次存盘。
- 换路径、调整 JSON 键顺序与缩进，再执行 status、report 和普通 resume，运行目录仍完全一致。另交动作和时刻不同的有效凭证，两条引用均保留。再交较早凭证，目录仍稳定。
- 错误控制者、漏列 I2、错误目标、早于暂停的时刻、空证据、错误摘要均被拒绝，未增加凭证引用。篡改已归档凭证指向的原件后，重交原凭证也报摘要不符，无派工或扣预算。不同错误可能新增阻断决策，不能据此要求输入发生变化时记录仍不变。

## 复核材料与边界

Python 3.12.14，使用 `PATH=/workspace/work/py/bin:/workspace/work/go/bin:$PATH` 及 `PYTHONDONTWRITEBYTECODE=1`。两候选分别执行 `COURSE_TEST_TRACE=1 python3 -B tests/test_trial_stop.py`，各 4/4 通过，99 行轨迹逐字一致，SHA-256 为 `3ca945ecbd28daf6a6045e6fec168b3f27cdacfecbc319fe8d28ec71d86128cf`。仓外脚本按基线预期复现、候选预期修复分别断言，四次各 1/1 通过。脚本及结果留于 `work/idem-recheck/`，可从 /workspace 执行 `bash work/idem-recheck/run-check.sh` 复查。临时 Git 仓与运行记录均在该目录内。未改正式仓、候选或任何真实运行记录。

结论仅覆盖本次隔离夹具和顺序重交。此次改动不会清理旧断点中既有的重复引用。未验证并发、崩溃迁移、真实课程门禁、发布或调度。
