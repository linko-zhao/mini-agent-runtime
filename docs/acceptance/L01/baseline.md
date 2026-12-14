# MAR 只读盘点 · 2026-12-14 UTC

工作树 `/workspace/mini-agent-runtime` 的 `codex/course-production-s4-s8`、本地 main、origin/main 均指向 `159ba6fcda64f2e17c89404b90fff258d98acc86`，调查前后 git status 干净。仅核验现有本地引用，未联网刷新。MBI 对应三者为 `db9ad7446cca6ba318b12106ace68177161a53cd09b09c55bdbaf82aa7043403`。本文是调查，不属于任何生产审查席或验收凭证。未构建、未安装、未启动页面。

## 已执行的只读核查

- `python3 -B docs/course-v2/course_map.py check` 和 `next` 均退出 0，显示 ok、publishedUnits=[]、ready/L01、无前置课，K0 → K1 → K3，R0-X01A/B、X02–X05。目标是模型与固定只读工具闭环。入口和现行 manifest 亦为零发布。归档 L01 v1.0 不计入。
- `python3 -B docs/architecture/engineering/check_handoff.py check docs/architecture/engineering/examples/r0-accepted.json` 退出 0，ready，blockers=[]。Gate A、STATUS、选择器一致指向 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。与 main 比较 go.mod、cmd、internal、integration 无差异。旧 Gate A 链接所在提交 49936e… 的验收记录与 main 无差异。
- `python3 -B scripts/check-course-structure.py`、加 `--markdown docs/course-v2/l01-candidate/{DESIGN,REVIEW}.md` 分别通过。前者只覆盖正式区，后者只查非渲染文档链接。
- 两仓的 docs/production 下除 domain.md 外 9 文件逐字节相同。两仓分别执行 `python3 -B docs/production/check.py`，退出均 0，171 行 stdout 均为 SHA-256 `ca7ef62604180a5f8baa63390d97ee89524672b0fb029cfb4a42add02c7f8cb3`，合成决策 102 个，review 70、resume 12、deliver 20。另有 schema 正反例、角色和边界断言。本项不证明生产编排实现通过、真实隔离或跨仓页面兼容。
- `node scripts/course_render/vendor/verify-vendor.mjs scripts/course_render/vendor/vendor-lock.json scripts/course_render/vendor/learning-design-system-0.1.0.zip` 退出 0。实测 ZIP、vendor-lock.json、verify-vendor.mjs、requirements.txt 的 SHA-256 依次为
  - `3e724e782c93faa0575ed8d1bdb22e01ad6c8f836cc9193019b22f1c4977923a`
  - `cf39e6d08bfb314e5a81b6af633939b943a8ff6185f548c4015424e124c89e40`
  - `62a162bb3c4f3a4e35f155a133ddbf47924db09894656d76c049677ff13c0faf`
  - `aaa7d56e78435b5caad04e9ed3d5e645fb35c0e6695a956417dad521bd90ede9`

## 候选及适用性

- STATUS.md 第 33、59、60 行与 docs/production/domain.md 指明旧 #38 只有旧流程 Reviewed。无现行 Content Ready、Built、Verified 或 Published。旧文档、原审记录应保留，旧判词不得进入新盲审。无同版有效运行须从 S1 开始，S2 新研究设计，S3 新作者在授权隔离副本重核并冻结 Draft，再双审。若仅获准 S4 以后，需有已满足的真实前置凭据，或明确限定为单独功能验收，不能反签 S1–S3。
- 正文最后变更 `f6585d2160db623d1dcf1b9e03f11c44e253f61c`。目录 `docs/course-v2/l01-candidate/` 共 15 文件。正文第 9 行 baseSha 仍为 `49936e21c767e1a827abc4500a914b7e37751a7a`，新运行的开工 main 与之不同。授权内按语义更正正文元数据，工程 sourceSha 固定 R0，原 Gate A 引用保持其证据身份。设计和审查记录独立保存，不计入候选。候选未发布的说明适用于预览。
- 正文核得 SHA-256 `a539baead51861f35d541c91ec3b1c5d19e796e42fc687ee25a633eab6b4f31d`。旧 REVIEW 算法 13 文件行摘要 `4483c786d2faf87312d0e6fddb3afdfaeaae6448f4d593d7da1ff6aca9c65364` 也一致。两者均不能作生产 1.0.0 candidateId。13 个本课输入为 content.md、render.json、history.svg、run.svg、golden.json，另有 actual、changed、direct、other、duplicate、model-limit、tool-limit、cancel 八个 JSON。25 项绑定，含 13 源码、8 工作台共 33 步、2 宽图及讲义与答案各一。
- 完整冻结应清点课外依赖。正文直接引用十份 Go 原件和 docs/architecture/stages/R0-Acceptance.md。按正文实验导出范围纳入 go.mod 与 cmd、internal、integration 整组 12 文件（含 protocol_test.go），另纳入 Gate A 记录，合计 26 个输入，若增加教学附件须同步更新。golden.json 是旧隔离探针的边界观测，临时 TestL01Observe 未入仓。取消在读函数内部同步触发，原 X05 由另一协程触发。内部历史接纳为推演，浏览器为模拟。
- 页面输入至少为 scripts/build-course-preview.py、scripts/check-course-structure.py 和 scripts/course_render 下全部 9 个跟踪文件，加实际读取的其他构建输入。需固定可解析的 buildCommit，记录环境及参数、真实 HTML 相对运行路径和字节摘要。同一候选和页面清单分别移除自身 ID，路径按 UTF-8 字节序排列，递归键排序、无额外空格、UTF-8、无尾换行后 SHA-256。

## 记录、实现与兼容性风险

- 当前 AGENTS.md、STATUS.md 和 docs/production/README.md 均声明 production 1.0.0 是设计基线。既有 check.py 是合成验证，不能冒充生产 CLI。docs/production/tests.md 要求实现后同组输入再驱动实际实现；两仓各自回归，比较每条 ID、输入、期望和实际。新会话生产、重跑、真实整改、更换审查人、受控恢复须分别举证。历史 docs/architecture/reviews/2026-12-14-markdown-compatibility.md 仅覆盖另一本地分支。当前 MAR 没有其 762045b… 对象，common 夹具只有 content.md 和 flow.svg，没有 invalid.json。MBI 本地也没有记录所引 samples/markdown-contract/common 目录。不要据历史记录声称本轮跨仓 C01–C06 已实测。
- JSON Schema 2020-12，run.schema.json 的 #/$defs/authorization、#/$defs/result 需保留根 $defs。review.schema.json 限 teaching、technical、functional、visual、delivery。审查报告不接受额外 summary、artifacts 字段。任务只表示输入身份，新产物由主控复核后追加。扩展信息如时间、任务包与隔离边界、状态前后值可附在真实 receipt、decisions.evidence 中。证据路径默认相对运行目录，候选 files、页面 inputs 与 writeRoots 相对仓根。
- 结构验证不能替代拒绝重复 JSON 键、Git 对象格式（MAR 40 位，MBI 64 位）、文件范围与路径别名/符号链接、摘要、清单完整性、证据类型、真实新派工身份、双盲、任务和报告的一一对应、检查矩阵与问题处置、预算及历史失效核验。round 不代表新任务身份。S7 出现候选问题应退内容，页面预算不扣。无效派工、重建或仅复验不扣整改轮。两类限额各 3，P2 须试修并记录残留，P3 单独记录。预览不写正式入口、manifest、学习状态或调度。正式发布链路当前缺失。

## 环境与后续可执行命令

Python 3.12.14、Node v24.22.3、jsonschema 4.26.0。默认 Python 缺 markdown-it-py 与 mdurl 且 Pillow 为 13.0.0，scripts/test_course_render.py:79 会跳过渲染测试。调查后期已确认同工作区 `/workspace/work/py/bin/python` 具备 markdown-it-py 4.0.0、mdurl 0.1.2、Pillow 12.3.0、jsonschema 4.26.0、Playwright 1.62.0。新建环境可用 `python3 -m venv "$envdir"` 及 `"$envdir/bin/python" -m pip install --require-hashes -r scripts/course_render/requirements.txt`。下列命令未执行，仅供获准角色依据领域规则执行。

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1
py=/workspace/work/py/bin/python
src=docs/course-v2/l01-candidate/content.md
"$py" scripts/check-course-structure.py --render-markdown "$src"
"$py" -m unittest discover -s scripts -p 'test_*.py' -v
"$py" scripts/check-course-structure.py
"$py" docs/course-v2/course_map.py check
# S6 在 Content Ready 后，out 取授权、已新建且在所有 Git 工作树外的空目录
"$py" scripts/build-course-preview.py --source "$src" --output "$out/preview.html"
"$py" scripts/build-course-preview.py --source "$src" --output "$out/repeat.html"
cmp "$out/preview.html" "$out/repeat.html"
sha256sum "$out/preview.html"
```

测试静态计数 25 个，含 course_map 5、render 10、structure 10，运行后核查跳过项和正式区前后差异。必须保留 Git 完整固定源码历史。页面不得手改。

- 本机初始仅发现 /usr/bin/go，`GOTOOLCHAIN=local go version` 返回 `Go: Unknown option: version`，退出 1。需独立获取并核实真正 Go 1.27.4 linux/amd64，避免以历史记录代替实跑。技术席在授权的固定 R0 导出副本复跑 `GOTOOLCHAIN=local go test -count=1 -v ./integration` 及 `GOTOOLCHAIN=local go run ./cmd/runtime 'Agent 安全规范要求什么？'`，按实验比对正常与反例。
- 已确认 /usr/bin/chromium 156.0.8078.79、中文字体可用，DISPLAY 空，未找到 Xvfb、xdotool。未实测启动、断网 file://、原生缩放。S7 两席均需操作实际交付字节，覆盖 320/390/宽屏、原生 200%（单改 DPR 不足）、目录 H2 和中心轴、深链与折叠、键盘焦点、无 JS、宽图局部滚动、讲义与答案、附件下载、八组预测/步进/播放/复位/减少动效。视觉席须逐图实看，功能席要保留步骤、预期、观察、日志与截图。
