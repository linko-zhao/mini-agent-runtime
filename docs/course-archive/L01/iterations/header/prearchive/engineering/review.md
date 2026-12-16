# 标题栏独立工程审查

审查范围为 56570d45fceda180505244b9879dc6a68248202e 至 b5adc7a4e21a9037dc8be793c43f4c78855532aa 全部 11 个文件。仅审查 MAR 工程，不签 S7，不发布。当前页实测无阻断，以下自动检测缺口列为 P2，已通知主控另行整改。本报告仅适用于此冻结点。

核对 AGENTS、STATUS、生产 README 与 mar-cli、渲染契约及 LDS v0.2.0 包 docs/integration.md 页首集成规则。原生页首在跳转链接与 Shell 之间，Builder 默认使用 H1 纯文本及 HTML 转义，正文唯一 H1 保留格式，未复刻滚动控制器。固定历史页校验指向原提交，本轮新记录待生产。差异未写正式课程、候选、Runtime、LDS 或调度。git diff --check 通过。仓内包与正式 ZIP SHA-256 同为 54d36bc54af4c9c6b14a74d0bb7c7c8fd549b9b81a822049ca931079f67f5a12。

## 独立实跑

source /workspace/work/environment 后以 Python 3.12.14、Node v24.22.3、Chromium 151.0.7922.34 运行。D 指本目录。

- python -m unittest discover -s scripts -p 'test_course*.py' -v 全部 37 项通过，见 unit.log。覆盖缺页首、错误标题、缺样本、越界和错误焦点等拒绝路径。
- python scripts/build-course-preview.py --source docs/course-v2/l01-candidate/content.md --output "$D/L01.html" 输出 SHA-256 faa1450a250a9457da5c97c6c9af930ff66dbd685900796fcad8206efa900e67。
- node tests/test_mar_presentation.mjs --html "$D/L01.html" 通过，presentation.log 中目录漂移、图溢出、缺页首、定位错误、透明、偏移与遮挡 7 个注入均命中预期诊断。
- node tests/test_mar_folded_figures.mjs 通过，见 folds.log。70 帧和折叠图通过，独立 _Preview.feed 后 _scroll 可取得标题。
- 复制 common 夹具并将 H1 改为含强调、特殊字符、行内代码与连续长串的标题，以相同 Builder 构建 long.html。node "$D/probe.mjs" 见 probe.log。两页各测开关 JS 与 320×900、1200×641、640、639、900 五组视口共 20 例。滚动 300px 后常规屏顶边为 0，短屏为 -300。Tab 到目录、展开、Tab 到首链接及 Enter 后标题均落在可视区，焦点正确。窄屏长课名框 42px，内容高 441px，页面横溢 0。以上未见误拒。未独立执行整套正式 S7、原生 200% 或视觉签核。

## P2 自动检测缺口

node "$D/edge.mjs" 在离线临时页分别注入变异，见 edge.log。scripts/smoke-mar.mjs 的 scrollProbe 仅取首个匹配课名并检查外层唯一性、布局、可见性 API 和命中点。删除 MAR 品牌、仅将课名字色改为 transparent、运行时克隆整个 inner，均回报 visible=true、error=null。对照组错误标题和 visibility:hidden 正确被拦。scripts/course_domain.py 的静态解析会拦重复 inner，但无法发现运行时副本，也未核对品牌。建议分别校验唯一内层、品牌文本与可见性、课名字色透明及对应负例，保留视觉席对实际可读性的检查。现有 Builder 产物未发现上述异常。
