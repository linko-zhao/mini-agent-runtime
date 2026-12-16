# 双仓共用脚本专项复验

**仍有两项 P1 阻断。** 复验限定于 MAR `0699b60ef4b8380121becde06a437f55cb587dff`、MBI `050065310f1b69c2448eee808bbb73357f538acab9aa1be9effc18ac8cb031a2`。上轮列出的两个 P0 绕过均已封堵。下文只给出本次专项结果，不作最终工程审查或真实课件验收。

## P1 · 默认路径下撤去 Chromium，S8 继续声称 Verified

两仓的 CLI 手册默认导出 `*_PLAYWRIGHT_MODULE` 和 `PLAYWRIGHT_BROWSERS_PATH`。两仓 smoke 均使用完整 Chromium 做原生缩放。`scripts/course.py:33–58,477–490` 只在显式提供 `*_BROWSER_EXECUTABLE` 时读可执行文件，未覆盖默认解析路径。与 README 失效表要求的浏览器验证条件变化时重审不符。

- 见 `mar-browser.log`、`mbi-browser.log`。合成仓库提交同版 smoke 脚本，从 Playwright Core 1.62.0 的 `chromium.executablePath()` 取得隔离路径，链接到可用的 Chrome for Testing 151.0.7922.34 并实际运行 `--version`。完成合成流程，仅在临时目录改名该链接，原路径不存在。两仓 `status`、`resume` 均退出 0，S8 Completed、Built、Verified。
- 对照实验中显式指定不存在的浏览器或包，两仓均退出 3，S7 Blocked、保留 Built、清 Verified。改为有效的显式浏览器，查询退出 3，首次恢复退出 4，派两名新页面审查者。上次显式失效的复现已关闭。
- 应绑定实际用于 smoke 的模块与浏览器，按默认或显式路径统一复核，工具缺少则停在 S7。也可要求在验证及恢复时都显式指定模块和可执行文件，同步两仓手册与 smoke 启动参数。此实验用合成浏览器观测考察断点，未运行真实页面验收。

## P1 · 已关闭问题的原始失败证据损坏，复核后仍可携带失效引用交付

见 `mar-original.log`、`mbi-original.log`。S4 technical 提交 P0，止险、一次内容整改、S5 双审及交付通过。只替换 `I1.evidence[0]` 对应的原始 technical-input.txt。两仓首次查询均退出 3，S4 摘要错误。首次恢复退出 4，I1 重开，S5 新双席均收到 I1 并复核。再次交付后查询退出 0，S8 Completed，I1 为 fixed，但原证据登记摘要仍为 `02bb93bc…`，实际为 `451d7343…`。新双席确实复核了 I1，缺失的是原始证据保全，故列 P1。

`scripts/course.py:448–453` 只对来源含 build 的问题永久回读证据。`recover` 移除旧任务后其他来源的证据脱离检查。README 判定规则 1、records「派工、报告与检查」要求保留原始证据和复核链。建议在有效任务之外按来源阶段核查所有已登记问题的原件，原件损坏时阻断至恢复。普通复验证据失效仍可重派，不重复扣轮次。

## 其余逐项复验

| 项目 | 实测结果 |
| --- | --- |
| P0 重派后再改构建器 | 两仓先失败再重派，改工具后登记回执退出 3，恢复原工具、登记回执后再改工具，执行退出 3。还原后原失败再次出现，提交诊断后仅派 page-fix，页面计 1。见两份 retry.log |
| P1 失败日志被替换 | 连续两次构建失败，在派出 page-fix 后依次替换首轮与重派任务的 command-1.log，查询及恢复均退出 3，指明 S6 对应日志。还原各原件可继续同一整改。完成交付后再换日志仍退出 3。见两份 retry.log |
| P0 关闭复核失效 | 分别破坏已交付后 S5 复审的 teaching 证据和 S7 复审的 functional 截图，恢复时 I1 重新 open，新双席包都带 I1。复核并再次交付后两席和原整改均在 valid，预算仍为 1。见两仓 content.log、page.log |
| P1 跨轮先后 | S7 触发内容整改并重建交付后，损坏旧 S6 的 C01.txt 和现行 S5 technical 证据。查询首次即 S5 Draft，恢复只派内容双席，再次恢复无多派。见两份 order.log |
| P1 MBI 三行文本回退 | `course_engine.py:240–259` 已拒收旧的三行 PASS。结构化 JSON 绑定 HTML 摘要、视口、原生缩放和成功退出码，四项分别错配均拒收。该分支仍接受只含这四个字段的 JSON，不能据此推断真实执行。MBI smoke 本身输出文本，原始输出和结构化记录的对应关系须另核。见 mbi-extra.log |
| S1–S3 整批导入 | 初始 author fail 仍退出 3，无 run.json 或课锁。controller.md 界定既有候选整批导入，未见初始失败自动续接能力。见 mbi-extra.log |

## 范围与复跑

临时目录 `/workspace/work/retry-recheck-tmp`。按提交归档两个脚本、各仓 smoke、docs/production、CLI 测试及合成适配器。每个探针另建临时 Git 仓及仓外记录，MAR 用 SHA-1、MBI 用 SHA-256。所有候选、页面、回执与审查记录均合成，未访问生产运行或教学正文。两仓脚本逐字节相同，course.py 的 SHA-256 为 `1a4e64c2c3d1f69b68d5768f5f9bb7490f52b1f3a75085f97c6aee68cd184d9f`，course_engine.py 为 `7c2c74e082effc7ebef9983517fbaf203088bf6da227796a1ed0cf216b3f40ed`。

```sh
cd /workspace/work/retry-recheck-tmp
export PATH=/workspace/work/py/bin:$PATH TMPDIR="$PWD/tmp"
for repo in mar mbi; do
    for scenario in retry content page order browser; do
        bash run.sh "$repo" "$scenario"
    done
    PYTHONPATH="$PWD/$repo/tests" python3 -Bu extra.py Extra.test_original
done
PYTHONPATH="$PWD/mbi/tests" python3 -Bu extra.py Extra.test_early Extra.test_text
```

日志名以 mar- 或 mbi- 开头。探针退出成功意为场景运行完成，阻断判定依据为日志内实际 CLI 退出码、状态、证据摘要及复核清单。
