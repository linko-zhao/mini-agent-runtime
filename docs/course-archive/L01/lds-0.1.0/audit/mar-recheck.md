# MAR 工程复审 · production 1.0.0

**结论为阻断。** 复核对象为 `e5de1a80f04323a2bfeeadd661e0df5859280569`。原两项 P0 的重试绕过均已封堵。新增一项 P0，已关闭问题的复验证据失效后仍能交付。两项 P1 尚未完整解决。

## 当前阻断及可复现证据

### P0 · 关闭 P0 的证据已失效，新席没有收到该问题仍能再次交付

依据 README「判定与有限整改」「断点、失效与恢复」、records「派工、报告与检查」及 controller「各席交接」，关闭硬问题须经有效新审查确认，复审两席须逐项核验待验 ID。见 D/closed.py、D/closed.log。

1. 以合成 content 目标启动，technical 交 P0，完成止险、一次内容整改和 S5 两席复验。I1 经 teaching-fbf4a7dd1d5a 和 technical-b64cfb4af3bb 确认 fixed，交付通过。
2. 仅替换上述 teaching 的 evidence/teaching-input.txt。status 退出 3，明确报告 S5 摘要错。resume 退出 4，退 Draft 并派两名新审查者，但 I1 仍为 fixed。
3. 两名新审查者及交付席的 packet.issues 均为空，三份报告均无 I1 的复核结论。收件后再次退出 0、S8 Completed。I1.reviews 只指向失效双席，两席及原整改者 content-fix-b79ddf692204 均已从 checkpoint.valid 移除。

scripts/course.py 483–503 重派前按阶段移除任务，未同步重算依赖失效汇合的结论。251–254 排除 fixed，509–511 只要求复核 open。建议保留仍有效的整改依据，对已无有效关闭证据的发现重新要求两席逐项核验，复核通过前禁止交付，确有材料损坏而无法复原则阻断。单纯重审不重复扣预算。同步覆盖页面问题及 P2 残留。

### P1 · 跨轮恢复没有始终取最早失效阶段

D/order.py、D/order.log。初建完成后 S7 发现内容 P1，改源、S5 复审、重建和交付。再同时替换旧构建 build-66449a88a42d 的 C01.txt 与现行 S5 technical-93a77f3a6812 的 technical-input.txt。status 退出 3 指向 S6，仍报 Content Ready。第一次 resume 退出 4 并派 build，第二次才恢复 S5 Draft 并派双审。原审查的源文件加截图组合已修复，但 scripts/course.py 405–432 将内容审查、内容整改和构建置于同一组，以登记先后核验，先登记的旧 S6 可掩盖现行 S5。应按最早有效依赖分层检查，页面和交付同样适用。

### P1 · S7 浏览器和自动化条件未随环境复验

D/check.py、D/extra.log 的 test_1_env。使用合成 CLI 夹具，在初始提交加入该版 smoke-mar.mjs，配置真实 Playwright Core 1.62.0 与 Chrome for Testing 151.0.7922.34 的路径。只对夹具的 CLI 子进程分别将 MAR_BROWSER_EXECUTABLE、MAR_PLAYWRIGHT_MODULE 改为不存在的路径，现有报告、脚本及页面均不变。两种情况 status 及 resume 均退出 0、S8 Completed、Verified，run.json 未改变。此测试使用合成浏览器观测，实测了工具版本及恢复行为，不代表真实课件验收。

scripts/course.py 270–274、420–423 绑定并复算已有 smoke 脚本摘要，scripts/course_engine.py 266–284 核对封存浏览器报告与截图。恢复时缺少实际浏览器与自动化版本重验。README 失效表要求仅浏览器验证条件变化重做所属审查至交付。建议在 S7 记录并核对所用验证工具与实际浏览器条件，发生变化时保留可信 Built，撤销 Verified 及交付，回 S7。缺工具时阻断并明确原因。

## 原审查逐项结果

| 原发现 | 本次核验 |
| --- | --- |
| P0 单席失败被对席重派掩盖 | 原绕过已关闭。单席 P0 在合并前以 negative 任务 ID 及原报告保全，尚无合并清单或 paused 标志，此时仅剩对席任务。重派已封存席退出 3。源变更阻断，恢复源及重派错版对席后，S5 Blocked、P0 open，无新增预算。见 recovery.log、extra.log |
| P0 交付席 P0 可重试抹除 | 原绕过已关闭。内容目标与预览目标均拒绝重派已封存交付席。预览页面 P0 止险后只派 page-fix，页面预算用 1，重建和全新双审通过且重新交付后才为 fixed。见 recovery.log、extra.log |
| P1 多项变化重派失效页面 | 原 Markdown 加截图用例通过，首查即 S3、清页面，首次恢复即 S4。跨轮组合仍有缺口，详见 order.log |
| P1 历史 S4 证据损坏反复派 S5 | 原空转已关闭。恢复后再次执行，run.json 不变，内容预算仍为 1。复验本身失效时发现上列新 P0。见 recovery.log、closed.log |
| P1 构建与浏览器条件 | S6 已修复。真实适配器记录 LDS 0.1.0、Pillow 12.3.0、markdown-it-py 4.0.0、mdurl 0.1.2。模拟 Pillow 元数据为 0.0，环境摘要从 42bdc2a7… 变为 a803458e…。合成适配器启用同一 MAR 环境分支后，status 退出 3、清页面，resume 退出 4、仅重派 S6 且内容保留，预算未动。见 versions.log、deps.log。S7 仍缺条件重验 |

## 范围和复跑方式

D 为 `/workspace/work/mar-eng-recheck`。从指定提交按路径 git archive 出 CLI、领域代码、依赖锁、smoke 脚本、docs/production、测试，不导出真实教学输入。D/repo 是临时 SHA-1 Git 仓库，测试每例另建独立 Git 仓库与仓外运行目录。真实仓库未执行生产命令，未读写实际运行目录，未改教学输入、依赖、发布、调度及主线。以上仅评工程修订，不评价真实 L01 或后续提交。代码与测试的 SHA-256 见 D/hashes.txt。

```sh
cd /workspace/work/mar-eng-recheck/repo
export PATH=/workspace/work/py/bin:/workspace/work/go/bin:$PATH
export TMPDIR="$PWD/../tmp"
python3 -B docs/production/check.py
python3 -B tests/test_course_recovery.py
python3 -B tests/test_course_cli.py
export PYTHONPATH="$PWD/tests"
python3 -B ../check.py Extra
python3 -B ../deps.py
python3 -B ../order.py
python3 -B ../closed.py
```

- Python 3.12.14、jsonschema 4.26.0、Git 2.56.1、Node v24.22.3。spec.log 为 102 项契约判定通过，recovery.log 为 7/7 通过（46.468 秒），cli.log 为 14/14 通过（231.891 秒）。三者均退出 0。
- extra.log、deps.log、order.log、closed.log 为独立探测。探测脚本退出成功表示复现执行结束，须看日志中的实际 CLI 退出码和状态。脚本通过 test_course_cli.Run 新建合成夹具，未向实际生产导入合成记录。
- browser.log 记录新版 course_engine.browser 对前次纯合成 Markdown 页面真实脚本证据的只读复核，browser.json SHA-256 为 09c4453e9d7d7dce2ad8fad00f721f8df8a9231ac95e1225c64e6937b89342c5。此轮没有重新执行真实页面双审。
