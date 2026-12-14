# MAR 独立工程审查

**结论为阻断。** 现有通路、固定 R0 核对和真实浏览器脚本可运行。审查交接和失效重试仍有两项 P0、三项 P1。下列结果只适用于所列字节。复核中工作树出现后续测试修改，须以修订版重新跑负例。

## 对象与范围

依据本仓 docs/production 的 README、records、domain、controller、mar-cli、tests、两份 schema 及 /workspace/work/contract.md。复制工作树时 HEAD 为 94fef0acafc18399f8cd77e2de9cbdc10c298a26，已有未提交改动。复核时用 git cat-file 对比，下列全部审查文件与后续提交 88a70b4fea174e59a1cc636e5ab10dca2ecc3073 一致。主线本地引用为 159ba6fcda64f2e17c89404b90fff258d98acc86，R0 sourceSha 为 78be98ad43752c007767bf1e66d4d8bd3e09ab59。未核验最新远端，未接触实际生产运行，不对真实课件双审或交付作结论。

下列为 SHA-256。临时探测根 D 为 /workspace/work/mar-eng，测试只写隔离副本及临时目录。Python 3.12.14，Git 2.56.1，Node 24.22.3。

```text
005684a885fbef8efae82a045bc2bcbe1596f15cec60afa0c52e254644ed9de6  scripts/course.py
8cb209fc9193b06c949033f8f952accb7d98015379ea4298bfffad2ad694f96d  scripts/course_engine.py
3828a63ae2b10c011eefbd6acea2c70e4edf473a61e7ba869a8ff3f70d2e7827  scripts/course_domain.py
38cb2c869d99217410d0e717a3201ea179aac109e8601bf6d83a8aa824bc396e  scripts/smoke-mar.mjs
c8faebb7488b7e07a9a9995e3a6ae4ed1a77133966b7e23c33daa8ca9e055820  scripts/test_course_domain.py
5b7e84634ec160f8163ac8d8be7f6fdf4f408d16f23c9d29c6d65df53728f003  tests/course_fixture.py
013354ef0b62a9334971ecca29e0c1445a3f0d1aeae7663d547fa264ff87494a  tests/test_course_cli.py
fc70036babee10a67b8f9b4bb68d71d29376180710e8ee2f8e6a18759948579e  docs/production/controller.md
8cdd4c3acce37466aff0f5fd8ea7d86fb76630726bda6c8e10c27c56893583ff  docs/production/mar-cli.md
6294d6c9c41112bbf2e8122a58d7e86fb165408210bed5d86bc5131d1b6d9292  docs/production/tests.md
```

## 必须处理的发现

1. **P0 · 一席已封存的硬问题可被另一席的失败掩盖。** scripts/course.py 418–472、563–570、625–641。先收有效的 technical fail，含 open P0，再交错版 teaching 使运行 Blocked。此时可以对 technical 执行 --retry，随后对 teaching 重试。两个新席通过后直接 S6、Content Ready，issues 为空，未止险、无整改。原因在于只有双席完成才填合并表，重派检查只拒绝已通过席或合并表已登记的发现。单席时变更源再恢复也会丢掉同一风险。应当在封存后立即保全 P0 并暂停受影响操作，已收有效发现不能作为无效任务删除。仅替换真正无效的一席，未决风险跨重派保留，双席汇合后再正常处置。见 retry.log、revoked.log。
2. **P0 · 交付席的有效 P0 可经重试直接变成 Completed。** scripts/course.py 588、602–615、625–641。内容目标双审通过，delivery 交 fail + open P0 后状态 S8 Blocked，issues 仍为空。--retry 向新交付席派空问题清单，新席通过即退出 0、Completed。交付报告的有效发现应先进入问题记录，按根因退回责任阶段，直至止险、整改及复验完成。仅允许重派实际无效的交付任务。见 delivery.log。
3. **P1 · 多项变化时先派了失效页面。** scripts/course.py 326–380、697–712。完成预览后提交 Markdown 改动并替换 visual 截图，status 报 S7 Blocked 但仍列 Content Ready 和 Built，首次 resume 给过期页面重派 S7，第二次才回 S4 Draft。审查 S7 证据的异常先于当前候选比较抛出。应按所有适用失效点中最早者决定当前轴及重派，禁止把已变源的旧页面交给新席位。见 drift.log。
4. **P1 · 整改后历史初审证据异常会导致无限重派。** scripts/course.py 343–359、397–416。内容初审发现 P1，修后 S5 双审通过，替换第零轮 teaching 的一份证据。三次 resume 每次退出 4，均指向同一摘要不符的证据，任务总数 12 → 14 → 16。恢复函数按轮次先把 S4 提升到 S5，再删除阶段不早于 S5 的任务，故无效 S4 一直残留。应先按原始失效阶段处理有效任务集合，再决定重派轮次。封存遭破坏时应保留记录并阻断或重核，不能空转。见 round.log。
5. **P1 · 构建环境变动未完整参与页面重验。** scripts/course_engine.py 264–272、305–320，scripts/course_domain.py 211–225。Python 包版本仅作为命令日志输出，environment 缺实际依赖与 LDS 版本。隔离目录模拟旧 Pillow 元数据，importlib.metadata.version('pillow') 从 12.3.0 变为 0.0，两次 fingerprint(environment()) 均为 de8d660e43db0735885c8028b26cd23ee3391e15236a1dc0ef686e725b5040ae。实际构建器会拒绝此版本。建议通过领域适配器提供工具、LDS 及实际依赖版本，恢复时核对。另需独立校验 S7 条件，如 smoke-mar.mjs、浏览器及自动化版本，它们当前不在 rules 或有效性判断中。环境项只验证到函数级，未改真实依赖。

## 复现与验证

以下命令在临时快照根运行。探测脚本通过 tests/test_course_cli.py 的 Run 新建一次性 Git 仓库，调用真实 course.py，使用合成派工、浏览器和领域夹具。为核对异常路径，探测输出中的数字是被测 CLI 的实际退出码。

```sh
export PATH=/workspace/work/py/bin:/workspace/work/go/bin:$PATH
cd /workspace/work/mar-eng/repo
for probe in retry revoked delivery drift mixed
do
  PYTHONPATH=tests python3 -B ../more.py "$probe"
done
PYTHONPATH=tests python3 -B ../round.py
for p in scripts scripts:../override
do
  PYTHONPATH="$p" python3 -B -c "import course_engine as e, importlib.metadata as m; print(m.version('pillow'), e.fingerprint(e.environment()))"
done
```

| 验证 | 结果及原件 |
| --- | --- |
| python3 -B docs/production/check.py | 退出 0，102 条 prod 判定，D/spec.log |
| python3 -B -m unittest discover -s scripts -p 'test_*.py' -v | 30/30 通过，无跳过，含 5 项 MAR 适配器断言，D/unit.log |
| python3 -B tests/test_course_cli.py | 14/14 通过，190.212 秒，D/cli.log。公共夹具替身不能证明真实 R0 及浏览器 |
| 领域只读检查 | _selection 得 L01，candidate_files 对复制工作树核对 26 个文件，包含 go.mod、cmd、internal、integration、Gate A，build_inputs 45 项。未在真实运行中冻结、生成或修改课件 |
| 混合根因 | S7 同时给出两种 P1，先用内容预算 1，重新构建并经复验确认页面问题消失，无预扣页面预算。见 D/mixed.log |
| S7 真实脚本与收件 | node --check 及纯合成 Markdown 夹具实测退出 0。Playwright Core 1.62.0、Chromium 151.0.7922.34。10 种 CSS 宽度，34 张截图，原生缩放后视口 640 → 320、DPR 1 → 2。course_engine.browser 对同一报告的核验成功。此前错误组合 Playwright 1.56.1 和未安装的对应 Chromium 正确失败，D/smoke.log |

离线脚本测试仅将 scripts/fixtures/markdown-render/common 和 workspace 按 test_course_render.py 的方法组合到 D/synth，构建其合成页面。D/tasks/mock2/page/preview.html 摘要 bb9a011580747d19505fc3ac067b2765122205f13eb8387ea629b8695e3bbac2。D/tasks/mock2/evidence/browser.json 摘要 09c4453e9d7d7dce2ad8fad00f721f8df8a9231ac95e1225c64e6937b89342c5。复测须换空输出目录。该证据只代表脚本在夹具可执行，未对生产 L01 做页面验收。

```sh
export MAR_PLAYWRIGHT_MODULE=$(cat /workspace/work/mar-domain/browsers/.links/*)
export PLAYWRIGHT_BROWSERS_PATH=/workspace/work/mar-domain/browsers
node scripts/smoke-mar.mjs --html ../tasks/mock2/page/preview.html --source ../synth/content.md --out ../tasks/mock2/fresh-evidence
```
