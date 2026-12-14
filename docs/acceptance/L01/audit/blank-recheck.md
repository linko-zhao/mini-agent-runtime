# 空白试修 P1 独立复验

**结论：原 P1 在两仓均已修复。** 同一份空白试修记录在旧版完成了内容目标，在新版第 7 次 CLI 调用即被拒绝。合法 P2 残留仍可完成内容目标。

| 仓库 | 复验提交 | 旧版对照 | 远端 main 与本地 origin/main 一致 |
| --- | --- | --- | --- |
| MAR | `3c7e649c42e320442d1669cde9abdd19f7b92160` | `b5a0d26` | `159ba6fcda64f2e17c89404b90fff258d98acc86` |
| MBI | `9e13453362199f240806e077a8079f8b7f55c53e03035f0e3197f194a5eea5e6` | `13f1511` | `db9ad7446cca6ba318b12106ace68177161a53cd09b09c55bdbaf82aa7043403` |

## 复现与对照

执行 `git ls-remote origin refs/heads/main`、`git rev-parse origin/main` 和 `git diff --check origin/main...<提交>`。分别用 `git archive` 提取四个版本的脚本、测试及生产规范，用各自的 Git 对象格式初始化隔离副本。Python 3.12.14、jsonschema 4.26.0、Git 2.56.1。启用 `COURSE_TEST_TRACE=1`。以下命令均在相应副本内运行。

1. 复用原探针 `python3 -B ../blank.py Blank.test_blank`，教学席报 P2，技术席通过，候选无变化。在写入 `artifacts/fixes.json` 前，仅保留原 `findingId`，将其余八项文本各替换为三个空格。旧版第 13 次调用返回 0，S8 Completed，I1 为 residual，八项仍是空白。
2. 新版在 `resume --task <content-fix 任务 ID> --collect` 收件时返回 3，报 `missing fix details: I1`。原探针预期继续执行，故 unittest 展示 `3 != 4`。用同一探针将收件的期望退出码改为 3，独立断言 S5 Blocked、Draft、I1 open、无 attempt，均通过。另测只移除 impact 且未提交候选改动，同样停在 S5，报 `mandatory fix needs committed changes`。
3. 正向对照 `python3 -B ../probes.py Probe.test_content` 保留正常试修文本。两仓均在第 13 次调用返回 0，S8 Completed、Content Ready，I1 为 residual。复核链依次有 2 人和 1 人，内容预算用 1 轮，构建、验证、发布状态为空。两版各自的双仓对照轨迹经 `cmp` 一致，比较字段不含路径和随机 ID。

## 实现与回归

`scripts/course.py:28–37,765–781` 检查 before、after、regression 和提交的试修字段均为去空白后非空的字符串。仅当 attempt、risk、impact、reason、recommendation 五项完整时保存试修对象，缺项时清除旧对象。第 667–671 行采信 residual 时重验 P2、八项文本及同一问题 ID。与 `docs/production/records.md:48` 和 `controller.md:108` 的试修记录要求相符。

独立调用两个副本的 `Session.merge`，模拟交付席复核已存在的 residual。逐字段替换成三个空格、全角空格、布尔值、数组或移除该字段，另测错配 findingId。每仓 41 个无效样本均报 `missing P2 attempt`，保留合法记录的对照通过。这是函数级检查，未修改持久化运行记录。

以下聚焦回归每仓 3 项均通过，双仓 CLI 轨迹相同，覆盖收件拒绝空白或错误类型、缺少试修时不得记 residual，以及合法残留跨内容双审、页面双审和交付复核后仍能完成预览夹具。

```sh
python3 -B tests/test_course_followup.py \
    Followup.test_fix_and_trial_require_nonblank_text \
    Followup.test_residual_needs_evidence_of_attempt \
    Followup.test_residual_rechecked_through_delivery
```

两仓修复涉及的三个文件经 `cmp` 逐字节相同。

| 文件 | SHA-256 |
| --- | --- |
| `scripts/course.py` | `0dd78225c95f0b13d1cec17926ffed75001e488c2f946f8b0bf5e038e3419f21` |
| `tests/test_course_followup.py` | `f25aeac1aecf53365839254c2a147c5f5ad91ba099ff1e5be72ef306d316738d` |
| `tests/test_production_contract.py` | `180cf4a982da2032b6b51ed32cb19063b229e43ef78cb986c0882af0e300c235` |

本项只验证本地控制器对记录格式和复核流程的处理。非空白文本的真实性仍须由主控与复核者核实。领域、身份、回执和浏览器观测为合成数据。未执行真实首课、完整公共回归、正式发布或调度，不据此判定首课 S7 或 S8 通过。
