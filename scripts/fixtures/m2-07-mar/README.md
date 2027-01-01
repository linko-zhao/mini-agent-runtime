# MAR #83 隔离候选判例

本组输入仅用于第六批 B 合成诊断。它将正式的 Toolkit 1.0.0 与 LDS 0.3.0 当作历史对照，也能交给后续隔离候选 CLI。输入和验收执行均在原生产准入、课程交付和正式记录之外。[MAR #83](https://github.com/linko-zhao/mini-agent-runtime/issues/83)

## 构建与运行

先独立校验并在仓外安装要测试的 Toolkit 固定实包。以下操作从本仓根运行，输出路径使用新目录。生成形态为 Plain 单页、Plain 目录、增强单页及增强目录。重复构建分别选新目录，比较两份 `candidate-build.json` 的 `outputs`。

```sh
node scripts/m2_07_mar_build.mjs "$TOOLKIT_BIN" "$DIAGNOSTIC_BUILD"
node --test scripts/m2_07_candidate_evidence.test.mjs
DISPLAY=:143 node scripts/m2_07_mar_browser.mjs "$PLAYWRIGHT_ENTRY" "$CFT_151" \
  "$DIAGNOSTIC_BUILD" "$DIAGNOSTIC_EVIDENCE" "$X11_INPUT"
```

`PLAYWRIGHT_ENTRY` 指向已安装 Playwright 的 `index.mjs`，`CFT_151` 指向固定的 Chrome for Testing 151.0.7922.34。最后一个参数提供独立 X11 操作器，接口接受 X11 按键、`drag X1 Y1 X2 Y2` 和 `clipboard`，剪贴板接口把原始 UTF-8 字节写到标准输出。使用单独的 Xvfb/X11 会话。没有真实桌面能力时，对应检查会记录 BLOCKED。

浏览器运行产生四形态、四宽与脚本双态的 32 格记录，另取三案手动终态、Play/Pause 竞争、真实切页、原生 200% 缩放、源码四通道及截图。DOM/Range 的期望解析文本 E 事前固定在 `expected-preview.json`。源码复制按原件契约核对。只有匹配 #83 已证 A2 的原生 Selection 操作可以接受恰好少最后一个 `0a`。原生 Ctrl+C 实测单列，不能代替复制按钮。历史规则之外的偏差保留原字节及 FAIL。

结果定位在新输出目录的 `records/receipt.json`。每项保留原始结果、证据摘要、依赖及适用依据，首个 FAIL 另保存 `first-failure.json`。后续检查按计划执行。根结果只含 PASS、FAIL、BLOCKED。各项还可记 NOT RUN、NOT APPLICABLE。返回码分别为 0、1、2。复验使用新目录。独立复算可以同时读取 `plan.json`、实际输入和成品清单、每项 JSON 与截图，调用 `verifyDiagnostic` 核对封存记录。

原 [Draft #90](https://github.com/linko-zhao/mini-agent-runtime/pull/90) 公开索引继续保留真实 S7 FAIL、回 S6、Content Ready 与交付拒收。A2 原件未包含在此样例中。候选改变作者输入后的正式恢复须获权重走 S1、S3 至 S8，旧运行和冻结证据保持原记录。
