# 双仓真实首课交付复核

第四席。只审本批隔离预览，未改原仓、原始运行或检查结果，未代签任何生产席位。依据两仓 AGENT(S).md、production 1.0.0 的 README、domain、records、prompts、tests、controller、领域 CLI、两份 Schema 及 Markdown 渲染契约，并对照实际运行、源码和实物。以下判断仅适用于表中版本及封存字节。

| 对象 | MAR L01 | MBI 01A |
|---|---|---|
| 运行 | mar-20261214 | mbi-20261214 |
| 审查分支 codex/course-production-s4-s8 | 91e070d2b7973dfbdf86d9ff38080bd6a4b54cb7 | 68bebd30150d53b7342593ade7d7bfb3932b53aaa386d31d256a8b8c36a65e98 |
| main | 159ba6fcda64f2e17c89404b90fff258d98acc86 | db9ad7446cca6ba318b12106ace68177161a53cd09b09c55bdbaf82aa7043403 |
| 当前候选 ID | 7c3f49c6458572b47ba173604f403ee63bfa8e39f48d111097b932db4742a7f9 | da6fe34b73f29708b68ec00d4c079bee902eeac67ae683413d7db2210557da47 |
| 页面 ID | 16ed92b8a05573a824f3307fecf01b63f4a3b327e53735489f3f4c1f8e0cd5f2 | 6647f3eaeeac40bf862582b93775e924677b7f0fc3e9ca1f7d9459b907029dc3 |
| 交付 HTML SHA-256 | c81e9064420790195cdb7a8b87846e6f2105d69ade6ca676dfe83f95ccf24aba | 3925af2add521feb488b613a601317a4db9f6ffab697203727504609b865ebec |
| 判断 | S8 Completed，Content Ready、Built、Verified，限预览 | S7 Blocked，保留 Content Ready、Built，HTML 仅用于诊断，未达 Verified，无 S8 |
| 整改使用量 | 内容 1/3，页面 2/3 | 内容 0/3，页面 3/3 |

## 原件复算与保护检查

- 以各仓 docs/acceptance 下本课目录及运行包内同名运行目录为根。执行 `sha256sum -c SHA256SUMS`，分别 63、70 项全过。逐项读取 evidence.zip 与 4、6 个截图分包，检查 CRC、同名冲突、路径及 SHA-256。MAR 964 张分包图片，1868 个运行文件与本地相同。MBI 2022 张分包图片，3154 个运行文件相同，本地另有三个未被引用的 Python 编译缓存。两份外置 run.json、各席正式收件副本和 HTML 与原件相同。未见须引用的证据缺件。
- 按 records.md 的紧凑 JSON 算法逐版复算候选与页面身份，用 `git show <提交>:<路径>` 验证清单。MAR 两版候选各 26 项，三版页面各 45 项。MBI 一版候选 15 项，四版页面各 42 项。全部通过，各次成功构建的 preview.html 与 repeat.html 均同字节。MBI 的 lesson-source.json 从候选到构建仅顶层 status 由 draft 改为 content-ready。末版两份交付文件分别 238729、145373 字节。
- 以 Draft 2020-12 复验运行和已收件报告，逐任务比较身份、角色、轮次、输入、判定与派工摘要，核过两仓共 47 个不同回执标识。逐一比较各双审席 input 实际文件与本轮冻结清单、页面席独立副本与对应构建。未见传入历史 review.md、进度表或 packet 含其他席位标识。MAR 23 次派工，22 份有效收件含失败轮，共 163 项检查。首次功能席 functional-119bc8cefc44 空 stderr 被拒，已排除该件，由新席重测。MBI 24 份收件，共 328 项。运行、正式收件及其浏览器索引中分别 1108、1479 个不同的运行文件引用未见摘要不符。
- 按各仓工具环境运行 `python3 -B scripts/course.py status --root /workspace/work/runs --run <运行名>`，两次查询退出 0，实际状态如表。以 `git ls-remote origin refs/heads/main refs/heads/codex/course-production-s4-s8` 回读表中版本，核对 origin/main、分支和本地一致。两仓 `git diff --check origin/main` 与保护路径差异检查均为 0，未见越界的未跟踪文件。MAR 核对 Runtime、manifest、课程入口和工作流，`check_handoff.py check` 及 `course_map.py check` 确认 R0 ready，下一课仍是 L01，正式清单为空。MBI 核对 index.html、lessons、archive 和工作流，`python3 -B scripts/test-release-index.py` 核得 0/96、5 个旧跳转及 234 个归档文件。授权均为 preview，allowPublish 与 allowSchedule 均为 false，publicationStatus 均为空。

## MAR 可交付范围与残留

- 教学复审 teaching-4f7fd28ced1b 与技术复审 technical-1cdc55c70e2d 对应同一候选。首轮构建 C03 失败后回到内容整改，正文 104–110 行已在引文和两条证据之前交代固定只读工具返回文字的意义。核读 driver.go 104–140、技术席 go.log、comparison.log 和教学试答，确认读取尝试与历史接纳边界不同。A1/A2 仅第二次请求的文档内容变化，直接生成相同字句仍可能 1/0，E 为 1/1 且只保留 U。技术席有实际 Go 测试、race、vet 与 CLI 反例记录，八组教学推演未冒充真实远程模型调用。
- build-bbff12860336 的 C01–C06、mar-static 通过。功能席另列 C05、C06 不适用的原因符合 S6/S7 分工。末版 functional-bbff5cc8d2bb 与 visual-907ed436d170 均通过必检项，delivery-72ce643816ad 独立核查 scope、chain、gates、protected。I3、I4–I9、I11 有后续新席复核。I1、I2、I10、I12、I13 为已登记 P3，涉及首次术语、错误次序、播放与快照提示及横滚发现性。未发现未关闭的硬阻断。
- 以交付字节的独立单文件副本运行 `node scripts/smoke-mar.mjs --html "$HTML" --source docs/course-v2/l01-candidate/content.md --out "$OUT"` 与 `node tests/test_mar_presentation.mjs --html "$HTML"`。Chrome for Testing 151.0.7922.34 断网 file://。320、390 减动、1440、320 禁脚本各 8 组，日志含 13 次源码复制、9 次下载，原生 200% 由 640×813 DPR 1 变为 320×406 DPR 2。亲读 320 首页、390 末步取消反馈及放大截图，能辨标题、正文、终态与上一操作焦点。
- **证据质量问题**。本次重跑的 320-figure-0.png 同样是纯色帧，不能用作图可读证明。scripts/smoke-mar.mjs 151–158 行横移后立即截图。已排除这帧，核读视觉席 320-f0c.png、交付席 320-figure-0-middle.png 和 figures.log，实见第二次请求的提案与结果共用 c1，1200px 图可横移至末端。建议截图前等待解码和绘制，拒收纯色帧并在同一版本重截。当前独立替代证据齐备，未认定实页持续空白。

## MBI 阻断依据与处置

- teaching-4f1aa78447dc 和 technical-2355743d1bd0 的内容项通过。核读正文、技术席 originals.log、tags.log、model.log 及教学核对，01A 的两次超时不能确定事务终态。五组 24 步是 L1，甲回滚 0/0、乙提交 1/1、丙未知、丁 1/0 为待核疑点。未取得 L2、未执行 L3。build-52e432e54f26 的 C01–C06 通过。
- 末轮隔离试修 page-fix-80467ae60ef4 未写入交付。再次双审 functional-9d503e1b54d9 的 C07、C08、T12、D04、D08、keyboard 失败，visual-1dfcc92dc1ba 通过。按 design.md 462、481、485 行及生产契约，焦点须可见且能按阅读顺序操作。原 P2 处置分歧保留。核对原始 JSON、截图和实页代码后，同意按 **P1 风险** 处理以下两项。
- **I15**。1440 宽在两条时间线普通往返后向下滚 410px，去源码并 Tab 至来源索引，后退。证据包 adjudication/I15link-1440.json 记录返回位置为 3202，来源索引焦点仍在视口坐标 y=5237.06，Enter 触发 sources.json 下载。对照功能席 roundtrip.log，直接 Tab 也会从 3202 跳到 8000。01A.html 1147–1159 行位置不匹配即提前返回，跳过焦点处理。
- **I16**。320 宽直达源码与证据，Tab 后 Shift+Tab，焦点落到讲义摘要，范围约 −0.20 至 43.80px，完全藏在 65px 顶栏后，Space 仍能展开。见 adjudication/simple-320.json。另核读 I16space-390.json 以及 tab、forward、space 三帧，前进后讲义焦点从 427.70 移到 −12.30px，按空格后源码被讲义替代。01A.html 1154–1159 行只判断视口上下界，未包含顶栏。
- 独立运行 `MBI_SCREENSHOT_DIR="$OUT" node scripts/smoke-markdown.mjs "$HTML"` 和 `node tests/test_mbi_history.mjs --html "$HTML"`，未传 fixture。实页 Chromium 151.0.7922.34 冒烟、原生 200% 及 3 宽 9 项历史回归均退出 0。亲读 320 和放大截图，预览标识、目录与标题可见。tests/test_mbi_history.mjs 113 行只验前进到来源时的标题与目录，136 行只验滚动位置，均未断言上述按键最终激活的对象。常规回归通过不能消除原件的硬检查失败。
- 仅在取得后续整改授权与可用预算后修正呈现输入。保留手动滚动位置的同时处理旧焦点，按实际顶栏边缘和轮廓检查可见性，覆盖前进、后退、直接反向 Tab、Space 与 Enter 的真实目标。重新独立构建、页面双审及交付审查，禁止直接替换产物或将隔离试修计入通过。

## 未验证边界

本席通过仓内既有浏览器测试实跑两份独立 HTML，四条浏览器命令均退出 0。交互式浏览器连接初始化失败，I15、I16 扩展路径由本席从同摘要的原始实测记录和截图复核，未声称另做手工操作。未逐张阅读全部截图，未重做每项外部研究或再次构建。核对派工记录、回执、输入和报告一致性，无法仅凭转录文本证明所有平台隔离细节，未取得平台签名。未在第二个空白主控会话从头复现，也未核对外部调度服务。上述单课交付结论不覆盖另行实施的自动化回归、正式发布或学习者效果。
