# 双仓工程与回归独立审查

**审查结论**　以下两个封存版本能独立完成本轮候选的确定性双构建，公共回归结果可复算，未发现移除或放松原有硬检查的实际改动。另有两处需要整改或单列风险，详见下节。特别是跨阶段 P2 残留路径，现有通过数不足以证明这一流程可完成。核查时两项首课运行均未采用残留放行，没有由这两处问题导致的误放行证据。本报告不判定 S7、S8 通过。

| 对象 | 封存实现 | 查询远端 main 及本地 origin/main |
|---|---|---|
| MAR L01 | `67a9980c9037a559baa2bff16e5452dba7bba28f` | `159ba6fcda64f2e17c89404b90fff258d98acc86` |
| MBI 01A | `0e7be56fc545b32e8bdd071f6ba3bd5d1837b7893c6f153bd1b962e130b39cdf` | `db9ad7446cca6ba318b12106ace68177161a53cd09b09c55bdbaf82aa7043403` |

读取两仓协作说明、production 1.0.0 契约、提示词、角色矩阵、Schema、主控手册和渲染要求。运行 `git ls-remote origin refs/heads/main`、`git rev-parse origin/main`、`git diff origin/main..<封存提交>` 及 `git diff --check`。在独立副本使用 Python 3.12.14、Git 2.56.1、Node v24.22.3、npm 11.19.1、已准备的本地依赖及 Chromium 151.0.7922.34。原仓与生产记录仅供读取。

## 发现及修复验收条件

1. **P1，双仓公共控制器在跨阶段复核时误拒已确认的 P2 残留。** `scripts/course.py:309–320` 将 residual 和 open 一并交给下一席逐 ID 复验，`:619–631` 合并只将 open 视作旧问题，`:833–839` 又禁止替换已封存审查。独立复现使用 `tests/test_production_contract.py` 的 Fixture，按实际 CLI 入口从 S1–S3 夹具开始。教学席报告一条 P2，技术席通过，整改提交包含 before、after、regression、attempt、impact、risk、reason、recommendation 的试修记录，未改变交付输入。两位新内容审查者以 pass 和同一 ID 的 residual 复核。内容目标到达 S8，交付席按包再次复核该 ID 即得到 `Blocked / unsubstantiated closure: I1`。预览目标在双构建之后，功能与视觉两席同样复核，S7 汇合得到同一错误。两次均为独立临时 Git 夹具。应分别验证已获有效双审且有试修依据的旧 residual 可经下游复核、无依据的 residual 被拒、重新发现硬缺陷仍回退，且单次下游收件不能覆盖原始双审的关闭依据。现有 G 组的单次汇合断言没有覆盖此后续流程。
2. **P2，MBI 页面整改给出的可写范围过宽。** `scripts/course.py:721–727` 在适配器没有 `page_fix_inputs` 时用全部构建输入减去候选与受保护项，再交授权白名单筛选。MBI 的 `scripts/course_domain.py` 中 `_build_files`、`build_inputs` 收集了比呈现源码更多的文件。实际两个 page-fix 包中均含课程审查索引、发布索引测试、vendor 校验器等。核对 diff 发现该批未改这些记录与验证器，Markdown 测试只新增校验并扩展导入。建议给 MBI 单列页面整改输入，保护审查记录、发布和锁校验器，新增回归走明确授权的路径。用实际授权根断言包内清单并试验越界提交被拒。MAR 已有独立页面输入筛选。

## 工程核证

- 两仓各 29 个变化文件。正式入口、清单、课程归档、工作流、锁定 LDS、依赖锁及 MAR Runtime 和 MBI 实验原件在相应范围内无差异。MAR 选课检查关联 R0 交接、Gate A 及固定 Git 原件，候选按 AST、绑定、附件和工程文件清点。MBI 核对课序、Source v1、资源路径、引用窗口和 K 节点。两次顶层状态迁移按提交回读，差异仅为 draft → reviewed → content-ready，原冻结提交保留。
- 只读核查记录时，MAR 有 2 份候选各 26 项、2 份历史页面各 45 项，第二轮页面整改后待 S6 重建。MBI 有 1 份候选 15 项、3 份页面各 42 项，第三版页面在 S7。逐项从 sourceCommit 或 buildCommit 取 blob 复算 SHA-256，按规范移除自身 ID 后重算候选和页面标识，核对 HTML、已登记回执、派工摘要、已完成任务报告与所引检查和问题证据。该次读取的 MAR 19 份、MBI 17 份回执在各自运行中身份唯一并声明空白上下文。这里只验证记录一致性。两仓内容和页面已用轮数依次为 1、2 和 0、2，限额均为 3。
- 读取已完成构建的命令日志并逐个核对摘要。MAR 首轮第 6 条命令退出 1，讲义中两处实现证据缺少就近解释。后续内容修订重新双审，随后两次成功构建各 11 条命令。MBI 三次成功构建各 13 条命令。两仓成功记录的命令退出码均为 0。以下独立回归以表中封存实现重新生成 HTML，和上述读取时点区分。
- MAR 保留原有源码及附件核对，调整预测修改、复位、播放提示、折叠深链、状态换行和代码滚动提示。MBI 保留 SVG 白名单、固定源码检查与数据校验，增加宽图尺寸推导、选项全文、焦点恢复及跨折叠历史定位。未改生成后的 HTML 或锁定归档。

## 独立执行

在各自副本调用 `course_domain.candidate_files`、`build_inputs`，按 `build_commands` 列表逐条执行，产物写仓外。两仓所有命令退出 0，双份 HTML 经 `cmp` 逐字节相同。

| 副本 | 静态及专项回归 | 本次独立构建 HTML SHA-256 |
|---|---|---|
| MAR | `python3 -B -m unittest discover -s scripts -p 'test_*.py' -v` 30 项全过，包含 5 项领域测试。锁、渲染、选课与结构检查均通过 | `c81e9064420790195cdb7a8b87846e6f2105d69ade6ca676dfe83f95ccf24aba` |
| MBI | `python3 -B tests/test_course_domain.py -v` 8 项全过。通过 `python3 -B scripts/course_domain.py --regress` 在一次性副本执行 npm test，Markdown 35 项通过，模板、索引、设计令牌和生成页面静态校验通过 | `53ad5a3044a285b37c2c2b9ed52de56caea849f78a8afe008d34d6a1f24fd97e` |

另分别运行 `node tests/test_mar_presentation.mjs --html <独立预览>` 与 `node tests/test_mbi_history.mjs --html <独立预览>`，均退出 0。MAR 覆盖 320、390、1440 及 320 无脚本的 8 组场景和代码滚动，390 使用减少动效。MBI 三档宽度的折叠定位和手动滚动位置恢复共 6 项通过。此处只核这些浏览器回归，未代行专业席完整 smoke、原生缩放审查或截图签署。

## 公共结果与版本

- 对照两仓封存源码与公共证据的 comparison.json、两份 parity 摘要和原始输出。9 个公共输入的 SHA-256 逐一一致，包括 `scripts/course.py`（`d750c144d8c3…`）、`scripts/course_engine.py`（`26685e732b37…`）、夹具、五份测试和 cases.json。两仓 14 组 CLI 退出 0，按组名与行数复核 327 条轨迹。另核 7 组恢复 80 条、8 组重试 206 条、3 组预算 58 条，日志均为 OK，双仓各组逐字节相同。轨迹比较状态轴、阶段、预算、待办角色与退出码，不涵盖每一字段。
- 独立抽跑使用 `COURSE_TEST_TRACE=1 python3 -B` 加测试路径。MAR 全部 3 项预算及 Retry 中失败输入与日志保全、关闭证据失效后重审两项。MBI 全部 7 项恢复及 CourseCLI 第 07、08 项。共 14 项通过，逐测试比对 311 条轨迹与相应已有记录完全一致。抽跑没有宣称重跑全部 32 项。
- 双仓分别独立执行 `python3 -B docs/production/check.py` 及 `python3 -B tests/test_production_contract.py`。前者是规范自身检查，171 行输出相同。后者为实际控制器的合成夹具，102 个 ID 与输入顺序及期望逐条核对，各仓重跑输出均与所存原件一致。C、G、R、D 分别匹配 38、23、12、4，共 77 项。明确跳过 25 项，包括 6 项调度或独立上下文、2 项争议裁定、G18 不能区分预算耗尽与通用拒收、16 项正式发布。不能称为 102 项全部通过。
- 限制包括平台身份和互盲真实性、真实浏览器全量验收、授权原文裁定、外部对账、正式发布及调度。未执行实机实验或学习状态写入。上述脚本结果仅对应所列版本，后续改动应以新提交重验相关分支并更新指纹。
