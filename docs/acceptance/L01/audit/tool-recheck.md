# Playwright 入口与历史 P0 证据复验

两项已知 P1 的原复现均通过，包含失败审查间接引用的截图和日志。MAR 使用 `da60e5f8f03b6cc980e3387df464f66e62daa55b`。MBI 使用 `f3dbb5b674f3c97ca8b9d81102d36cd876afa8015956477fe530f8d76508e43d` 临时副本，应用 MAR `27f4a27..da60e5f` 的三文件补丁。本次结论仅适用于这些输入，未验证 MBI 后续提交。

## 复现与恢复

每次只改动一项。按顺序调用 `status → resume → report → resume`，四次都退出 3，状态为 Blocked，待派任务为空。还原原件后，`resume` 退出 0，恢复 S8 Completed。每仓 9 次故障注入、36 次阻断和 9 次原样恢复。另有两次用于重派双审的对照操作，未计入上述数字。

| 故障 | 阶段与实测结果 |
|---|---|
| 已完成后保留 package.json，移走 Node 解析到的真实入口 | 同 smoke 的 require 调用退出 1，提示 Cannot find module。CLI 在 S7 指明缺失入口对应的环境变量，保留 Built 和 pageId，清空 Verified。还原入口后 Node 可再次加载，页面恢复 Verified，整改预算未消耗。 |
| S4 technical 的原始 P0 review.json 追加一个空格 | JSON 仍合法，CLI 在 S4 指明原报告摘要不符。原任务退出 valid 后再次注入，结果一致。 |
| S7 visual 的原始 P0 review.json、browser.json 登记的 screen.png 或 log.json 分别变动 | 每次分别在 S7 指明变动文件的摘要不符，保留 Built，清空 Verified。截图换为另一份合法 PNG，报告与日志各追加空格。原任务退出 valid 后逐项再测，结果一致。 |

两组 P0 都执行了止险、一次整改、双审和交付。还原原件后另行改动同批通过席的证据，确认可正常重派双审，两个任务包都带 I1。重新交付后，通过 checkpoint 核查原 P0 任务已退出 valid，再重复测试。每次还原后 I1 均为 fixed，相应预算仍为 1。

## 范围与证据

全部运行位于 `/workspace/work/tool-recheck-tmp`，使用临时 Git 仓库、合成内容、回执和浏览器观测，通过新进程驱动真实 CLI。工具探针使用 Node v24.22.3、Playwright Core 1.62.0 独立副本与 Chrome for Testing 151.0.7922.34 的版本检查。入口探针仅覆盖文件移走及还原，未执行完整页面 smoke，也未验证模块内部依赖。未读取真实课程运行或正文，未改原仓。

在上述目录执行 `bash check.sh probe` 可重跑各仓 3 个探针，日志为各仓名加 `.probe`，搜索 `retired` 可见任务失效与复验的分界。执行 `bash check.sh retry` 可重跑此次相关的 4 项修订测试，结果见 `.retry`。每仓 4 项通过，`.trace` 各 127 行，逐字节一致，SHA-256 为 `5594eb519cdc3e6860a1d1efea67ad0c56fea804ca2e6ca739cb1f4b7e77de94`。

已比对补丁前三文件与 MAR 基线一致。补丁后双仓 SHA-256 如下。

| 文件 | SHA-256 |
|---|---|
| scripts/course.py | `899d3a6a507b98a67d5c97edbf9dbc866a106a68a530cbed8d153ae6c3ffa928` |
| scripts/course_engine.py | `26685e732b378f2189ead5cb0c043c11d0a7e6f17a2fdc09fdc215ce3d56bc6a` |
| tests/test_course_retry.py | `f120e36e8854d5c59d0b8623912377811fc09eed5b20554ed87b19031c85e22b` |
