# #37 · Markdown → LDS 隔离构建记录

开工 `main`：`2c6673cbf8398e307b91a3638d224f50d599c0a4`（本地与远端一致）。[#35](https://github.com/linko-zhao/mini-agent-runtime/issues/35) 和 [#36](https://github.com/linko-zhao/mini-agent-runtime/issues/36) 已完成。构建及浏览器只写隔离临时路径；不写候选课文、正式入口、manifest、归档、Runtime、CI 或旧自动化。

## 交付与阻断

| 阶段 | 结果 |
| --- | --- |
| A（本仓） | [独立长期契约](../../markdown-render-contract.md)及协作、视觉、生产入口已同步。公共基线沿用两份议题的 CommonMark/GFM、锚点、角色、五类绑定和 C01–C08；合成夹具包含中性 Markdown/图与 MAR 专业扩展。 |
| A（跨仓） | [MBI #21](https://github.com/linko-zhao/modern-backend-infrastructure/issues/21) 仍开放；未获得双边设计确认或共同夹具的对方执行结果。按语义而非整份文档摘要对齐，不声明双仓兼容通过。 |
| B | `scripts/build-course-preview.py`、固定 ZIP/lock、五类绑定、源码/Scenario 适配与本地回归可用。合成正负向 C01–C06 和适用 MAR 自动门禁通过。 |
| C | 未取得 [#38](https://github.com/linko-zhao/mini-agent-runtime/issues/38) 经内容复核的 `docs/course-v2/l01-candidate/content.md`、绑定与附件。未构建真实 L01，不登记 L01 Built 或 Gate B。下述真实浏览器结果只覆盖合成预览。#37 保持开放。 |

实现决策：用锁定的 `markdown-it-py==4.0.0` / `mdurl==0.1.2` 解析，`Pillow==12.3.0` 校验并解码栅格图，不引入共享构建依赖。`--render-markdown` 与 Builder 使用同一份 AST，普通文本档案仍用旧链接检查。LDS v0.1.0 壳使用编码 hash 比较 Unicode ID，内嵌时仅改两处 ID 查找为解码后的值；没有第二个目录控制器。相对证据资源不跨候选目录；候选外的 Git 证据使用固定链接。来源附件的可选链接 title 和 Scenario JSON 字段是 MAR 适配，需由后续正式候选复核，不是公共 DSL。

## 本次可重复证据

环境：Linux/WSL2 x86-64、Python 3.13.13、Node 26.8.1、Playwright 1.61.1、Chromium 149.0.7827.55。固定源码 `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。官方 LDS v0.1.0 Tag `102acb850a6587cd0ddd0166c0fe51d21e8f016ae6e890ede5deb5f370a787a3`；官方 ZIP 与发布清单 `sha256sum -c` 一致。锁路径 `scripts/course_render/vendor/vendor-lock.json`，升级/回滚需要 ZIP 与锁成对切换。

| 对象 | SHA-256 |
| --- | --- |
| LDS ZIP | `3e724e782c93faa0575ed8d1bdb22e01ad6c8f836cc9193019b22f1c4977923a` |
| `vendor-lock.json` | `cf39e6d08bfb314e5a81b6af633939b943a8ff6185f548c4015424e124c89e40` |
| 合成 `content.md`（`common` + `workspace`） | `2164a92a8ad825afd71e88132e16f8c6eed1a4e3a0b3b224b42c540e6630512e` |
| 合成 `render.json` | `e14113b70394c6b4d47ec6abf5e1ee9ccedafc8c1bba51b10166463b06072c14` |
| `flow.svg` | `83f873a6397fb1f5c6af18cb98b2104fd5e3a6b1c141dd227bc7af36ab834991` |
| `scenario.json` | `1eeb97ded761c877275bdae917a5690c5b00824ee8eb98b3747576ac1e267972` |
| 合成 `preview.html` | `bb9a011580747d19505fc3ac067b2765122205f13eb8387ea629b8695e3bbac2` |

从 `scripts/fixtures/markdown-render/common/` 复制候选目录，在 `content.md` 末尾追加 `workspace/content.md`，复制 `workspace` 下的 `render.json` 和 `scenario.json`。将候选与预览放到 Git 工作区之外。实际验证：

| 命令或实测 | 结果 |
| --- | --- |
| `uv pip install --offline --require-hashes --python /tmp/mar-37-venv/bin/python -r scripts/course_render/requirements.txt` | 依赖满足锁定。 |
| `python -m compileall -q scripts`；`node --check scripts/course_render/{fragments,scenario}.js`（逐文件执行） | 通过。 |
| `python -m unittest discover -s scripts -p 'test_*.py' -v` | 25 项通过，含 10 项构建测试、正负向 C01–C06、坏 ZIP、损坏 PNG/JPEG/GIF、越界符号链接和原文件保护。 |
| `python scripts/build-course-preview.py --source "$candidate/content.md" --output "$preview/preview.html"`；`python scripts/check-course-structure.py --render-markdown "$candidate/content.md"` | 合成预览与 AST 校验通过，固定 Go 模块摘录逐行校验。 |
| `python scripts/check-course-structure.py`；`python docs/course-v2/course_map.py check` | 通过，正式发布 0，下一单元仍为 `ready/L01`，R0 固定 SHA 未变。 |
| `node <隔离目录>/check-browser.cjs`（临时 Playwright 驱动） | Chromium 断网 `file://`；320/390/1440px 页面无横向溢出、阅读／工作台各自居中、宽图局部滚动、图片加载、目录键盘焦点和中文 `aria-current`；合成折叠深链、正确及错误预测的具体反馈、步进、播放、复位、减少动效、内嵌下载通过。无 JS 时答案和宽图替代可键盘展开，静态回放可读，720px 的行内图在 320px 视图内缩放。`tabs.setZoom(2)` 确认原生 200% 下为 720 CSS px，中心轴和页面宽度通过。三个脚本开启视图无 HTTP(S) 请求及页面脚本错误；查看了 390px 截图。 |
| 基线对照 | 归档文件、正式索引与 manifest、Runtime、CI 对照开工 SHA 无差异；未推送、未更新远端引用或调度。 |

未验证：真实 L01 C01–C08、内容复核及 Gate B、MBI 互验、实体读屏、其他浏览器、远端 CI。合成快照不是 R0 Scenario 的实测结果；不重跑 Go 工程 Gate A 来替代本次教学验收。

## 双轴审查

- Standards：5 个规范问题（最严重为固定验收章节链接被拒）和 1 项重复解析判断。已修复验收链接、下载字节保真、行内图布局、宽图静态说明、预测反馈，并合并固定来源行号解析。
- Spec：4 个问题。相同的验收链接、预测反馈问题已修复；另从 AST 顶层列表提取 `sourceSha`，代码示例不会参与声明；损坏的栅格图不再生成或覆盖预览。真实 L01 和 MBI 的外部阻断不因审查修复解除。
