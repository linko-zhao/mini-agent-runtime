# 残留复核与封存补证的独立复验

本次只判定双仓公共控制器的两个整改项。原始跨阶段误拒和环境缺证无法补派两条复现均已修通。另有一项与残留依据直接相关的可复现问题，见下文。未代行真实首课的任何席位，文中状态均取自一次性测试仓。

| 仓库 | 复验提交 | 复核远端 main，与本地 origin/main 一致 |
| --- | --- | --- |
| MAR | `b5a0d266767ebf4987d59417e457bd2ea85d6047` | `159ba6fcda64f2e17c89404b90fff258d98acc86` |
| MBI | `13f1511e3bfd5377e9473bd7d831fc1bfa7a19e1c54373f942cba78b1ae45fe9` | `db9ad7446cca6ba318b12106ace68177161a53cd09b09c55bdbaf82aa7043403` |

执行 `git ls-remote origin refs/heads/main`、`git rev-parse origin/main`、`git diff --check` 以及相对 MAR `67a9980` 和 MBI `0e7be56` 的三文件差异检查。两个 `scripts/course.py` 的 SHA-256 均为 `138e83d0682a6c88a1714916fb1863423240dec55754cc1d98ffb207b7e14929`，两个 `tests/test_course_followup.py` 均为 `f20fd107604e04e0d8223411d89a0a1f8d81058f639d52cca16159ffae1a573f`。两份 `docs/production/controller.md` 仅领域补充链接不同。

## P1 · 可用纯空白的试修记录完成内容目标

用 `tests/test_course_followup.py` 的 `Followup.attempt('content')` 做对照。保持所有角色回执和检查证据有效，教学席报 P2，技术席通过，不改变候选。在临时测试中仅在写入 `fixes.json` 前增加以下替换，然后用原方法完成两位新审查者的同 ID 残留复核。

```python
for key in ('before', 'after', 'regression', 'attempt', 'risk', 'impact', 'reason', 'recommendation'):
    attempt[key] = '   '
```

再执行 `self.recheck('delivery', code=0)`。两仓均在第 11 次 CLI 调用进入 S8、Content Ready，第 13 次返回 0、Completed。I1 的 status 是 residual，attempt 除 findingId 外仍全部是三个空格。只用正常文本时也得到 Completed，两轮审查链长度依次为 2、1。

`scripts/course.py:758–767` 只判断字段的 Python 真值，空白串可组成试修对象。第 662 行复核只检查对象存在。记录契约第 48 行和手册第 108 行规定须有实际尝试、影响、风险、原因和建议。这个样本有审查回执和检查日志，但试修依据为空，仍通过了本地门禁。建议在整改收件和采信残留时要求对应字段为非空白文本，并对缺项和纯空白输入断言无法进入下一关。CLI 核验格式后，仍由主控和交付席复核内容真实性。

## 复验方法

用 `git archive <提交> scripts tests docs/production` 分别导出，按原仓对象格式用 `git init --object-format=sha1` 或 `sha256` 初始化独立目录。测试自行建立一次性 Git 仓库，每次调用均用全新进程执行 CLI。环境为 Python 3.12.14、jsonschema 4.26.0、Git 2.56.1。合成领域、身份、回执和浏览器观测仅用于复核本地控制流。

两仓均执行 `COURSE_TEST_TRACE=1 python3 -B tests/test_course_followup.py`，各 7 项全过。用 `cmp` 核对各 118 行标准输出逐字节相同。另在各自副本用 `python3 -B ../probes.py` 增测四条路径，62 条 CLI 轨迹一致。纯空白复现单列，另有 13 次调用。轨迹覆盖退出码、阶段、状态轴、预算和待办角色，未比较随机 ID。

## 复核结果与边界

- 原 P1 误拒修复。带完整试修记录的 P2 经 S5、S7、S8 后，预览夹具返回 Completed，保留两次双审和一次独审的 ID 链。篡改试修原件、漏掉交付复核、完全缺少试修记录均阻断。相同 P2 的 fixed 与 residual 分歧回退整改。独立增测功能席升至 P1 open、视觉席沿用 P2 residual，返回 3 和 `cannot downgrade I1`，未记 Verified，须按争议核证。
- 原 P2 补证限制在规定范围内修复。初审的纯必检缺口可换全新身份，旧身份、空白解决说明、替换已通过的另一席均被拒。页面补证保留原页面和预算，补交 100% 缩放的模拟报告仍被拒。负面结论且无缺口、实测失败、伴 P3 发现均无法替换。旧报告或所引证据被改动后查询阻断。

- 跨阶段复核按任务包逐 ID 跟踪。独立增加仅内容的合法闭环，双审与交付席的记录均保留。另在仅内容目标的交付报告中保留 I1 的 residual 复核，同时用新 ID 对相同位置和问题再报 P1 open。两仓均只保留一个合并项，状态为 P1 open，回退 Draft 并派 content-fix，不能重试原交付席。
- 独立补测两席分别报必检项 unverified 和 not_run。收齐后阻断，补派第一席期间拒绝并发替换第二席。第一席重验完成仍阻断，第二席重验完成后才进入 S8，预算未增加。分别改动两份被替代的旧回执，status 均退出 3。恢复原字节后，单独让交付席报缺证，重试返回 3，仍为 Blocked。
- 主控手册第 63 行是一般重派说明，须结合第 106–120 行的封存特例阅读。代码第 835–875 行要求当前批次收齐，双席均无发现，任务包没有待复核项，且每份未通过报告均存在必检缺口，任何已失败的检查都会阻止该补派。第 461–463、501–527 行保留并重验旧回执和报告。主控须实际核实环境故障、修复凭证和授权。命令只要求非空白的解决说明，无法验证说明的真伪。
- 未检验真实平台身份、独立上下文及实际环境修复，未重跑真实课、全量回归或浏览器验收。未检查其他整改项、外部裁决、正式发布或调度。任何模拟通过均不能证明首课 S7 或 S8 通过。
