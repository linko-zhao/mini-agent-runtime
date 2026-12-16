# 常驻标题栏工程复审

通过，未发现阻断项。仅限工程差异，未签 S7。核对 ../authorization.txt、AGENTS、生产及渲染契约、LDS 0.2.0 styles/layout.css 和 runtime/page-shell.js。分支 codex/course-production-s4-s8，范围 56570d45fceda180505244b9879dc6a68248202e..88b6b0a12ac001232892900ee68b34c090b0158c 共 11 文件，git diff --check 通过。仅涉及通用生成器、MAR S7 采样与收件、测试、文档及验收入口。LDS、候选、Runtime、历史产物、正式发布及调度未改。新记录和预览尚待后续独立验收。

- 根目录加载 /workspace/work/environment，python -m unittest discover -s scripts -p 'test_course_*.py' -v 全部 37 项通过，见 unit.log。含其他课名转义与 H1 保留、收件拒绝结构错误、缺样本、断点错误、遮挡、失焦和异常帧。course_engine.py 调用 course_domain.validate_smoke 复核封页和 JSONL。
- 用 scripts/build-course-preview.py 从 L01 候选独立生成 page.html，SHA-256 faa1450a250a9457da5c97c6c9af930ff66dbd685900796fcad8206efa900e67。node tests/test_mar_presentation.mjs --html 指向该文件，见 browser.log。10 个负例均按预期拒绝，缺 MAR、透明课名、滚动动态重复内层分别命中 page header MAR、page header title、missing or duplicate page header。强制取消滚动边距后目标顶部 0.109px 低于所需 65px，命中 heading obscured。四组交互通过。
- node run.mjs 在 1200×639/640/641、320×900（禁 JS）、390×844、1536×864 离线核验 Enter 目录与编码深链 12 次，见 nav3.log。均无遮挡，短屏 static，641 起 sticky。另用 input 中性夹具构建 fixture.html，含正文和折叠内两张独立图，56 帧只计正文一张，Python _Preview 和 _scroll 收件通过，见 scroll.json、fold.log。早期自写探针在禁脚本时等待动画帧、夹具缺空行形成行内图，已纠正探针和夹具后重跑，未变更仓内代码。
