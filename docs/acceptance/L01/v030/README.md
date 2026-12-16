# L01 · LDS 0.3.0 离线预览

[MAR-L01-LDS-0.3.0.html](MAR-L01-LDS-0.3.0.html) · [运行记录](run.json) · [独立报告](reports/) · [校验清单](SHA256SUMS)

仅交付预览。候选、工程事实与正式发布状态保持不变。沿用既有运行标识和 S1–S5 证据，重新执行 S6 双构建、S7 功能与视觉双审、S8 独立审查。当前版本以构建提交、页面摘要和 vendor lock 为准。

| 项目 | 标识 |
|---|---|
| 构建提交 | `eb32ab5d4e38d1f2498b688eb4a4ad6fe6a31fac` |
| candidateId | `e2b6f2e17b91550d06b3bc26f41b0961e2f26d92d3105572e7b76b78381f34d2` |
| pageId | `2c46d70fec0a79fea055d521126950579f92f217b530c7624564c7760f8ef06b` |
| HTML SHA-256 | `4cbadc5450d0a7accf9b573a0426648c1df1d3993284007f08f6023df2964c31` |
| 页面整改 | 3 / 3 |

## 升级范围

初始分支 `codex/course-production-s4-s8` 的提交为 `0ff25c8bceaa48693172c38693b867c740f07927`，工作区干净。旧版 0.2.0 ZIP、0.3.0 正式发行清单与新包均通过[官方校验](mar-vendor)。两版 ZIP 的 SHA-256 分别见 [起点](mar-start) 和 [发行清单](learning-design-system-0.3.0.zip.sha256)。[内嵌核对](mar-verify) 按原始资源内容逐项计数，并与旧页面比对附件数据和锚点。

```text
M	docs/markdown-render-contract.md
M	scripts/build-course-preview.py
M	scripts/course_domain.py
M	scripts/course_render/fragments.js
M	scripts/course_render/lesson.py
M	scripts/course_render/mar.py
M	scripts/course_render/scenario.js
R093	scripts/course_render/vendor/learning-design-system-0.2.0.zip	scripts/course_render/vendor/learning-design-system-0.3.0.zip
M	scripts/course_render/vendor/vendor-lock.json
M	scripts/smoke-mar.mjs
M	scripts/test_course_domain.py
M	scripts/test_course_render.py
M	tests/test_mar_presentation.mjs
```

## 额外回归

[本地生产契约模拟](mar-unit) 与 [规范检查](mar-contract) 均已运行。模拟中 25 个子项由仓库标为 SKIP，涉及发布、独立上下文、排队、仲裁及预算结果等本地接口无法独立观察的条件。实际构建与页面双审见独立报告。

## 视觉对照

| 旧版实验 | 本次实验 | 步进之后 |
|---|---|---|
| ![升级前](screenshots/before/1440-lab.png) | ![升级后](screenshots/after/1440-lab.png) | ![步进](screenshots/after/1440-active.png) |


同一浏览器离线采集。参考页为正式 ZIP 内的 agent-runtime.html。六个视口的计算样式与溢出量见各目录 metrics.json。

| 区域 | 旧版 | 本次 | LDS 参考 |
|---|---|---|---|
| 1440 · 首屏 | [查看](screenshots/before/1440-top.png) | [查看](screenshots/after/1440-top.png) | [查看](screenshots/lds/1440-top.png) |
| 1440 · 阅读 | [查看](screenshots/before/1440-reading.png) | [查看](screenshots/after/1440-reading.png) | [查看](screenshots/lds/1440-reading.png) |
| 1440 · 图表 | [查看](screenshots/before/1440-figure.png) | [查看](screenshots/after/1440-figure.png) | [查看](screenshots/lds/1440-figure.png) |
| 1440 · 实验 | [查看](screenshots/before/1440-lab.png) | [查看](screenshots/after/1440-lab.png) | [查看](screenshots/lds/1440-lab.png) |
| 390 · 首屏 | [查看](screenshots/before/390-top.png) | [查看](screenshots/after/390-top.png) | [查看](screenshots/lds/390-top.png) |
| 390 · 阅读 | [查看](screenshots/before/390-reading.png) | [查看](screenshots/after/390-reading.png) | [查看](screenshots/lds/390-reading.png) |
| 390 · 图表 | [查看](screenshots/before/390-figure.png) | [查看](screenshots/after/390-figure.png) | [查看](screenshots/lds/390-figure.png) |
| 390 · 实验 | [查看](screenshots/before/390-lab.png) | [查看](screenshots/after/390-lab.png) | [查看](screenshots/lds/390-lab.png) |
| 320 · 首屏 | [查看](screenshots/before/320-top.png) | [查看](screenshots/after/320-top.png) | [查看](screenshots/lds/320-top.png) |
| 320 · 阅读 | [查看](screenshots/before/320-reading.png) | [查看](screenshots/after/320-reading.png) | [查看](screenshots/lds/320-reading.png) |
| 320 · 图表 | [查看](screenshots/before/320-figure.png) | [查看](screenshots/after/320-figure.png) | [查看](screenshots/lds/320-figure.png) |
| 320 · 实验 | [查看](screenshots/before/320-lab.png) | [查看](screenshots/after/320-lab.png) | [查看](screenshots/lds/320-lab.png) |

工作台步进后可查看 [桌面](screenshots/after/1440-active.png)、[手机](screenshots/after/390-active.png) 与 [窄屏](screenshots/after/320-active.png)。

## 领域差异

L01 使用原有封面元数据、提问与学习目标，不从强调文字推断关键结论。八组独立 Run 可以互相定位，保留各自预测、输入与回放。题目有逐选项反馈，须先检查预测，随后可查看状态快照、操作回放和完整静态对照。画布按原始步骤显示进度，长输入、快照和多项单选使面板高于参考页。保留折叠内容定位与紧凑目录的历史偏移纠正。未改动正式课程或运行时。

首次双审确认快速后退时可能触发桌面目录二次滚动，窄屏场景选择也会截断长标签。现已扩展历史位置保护，窄屏改用整行选择。两幅 560px 原图保留原始字节和等比显示，320px 与 390px 视口最小图内文字约为 7.8px 和 9.8px，低于 14px 目标。已增加手机放大提示，可用右上角放大镜进入原始尺寸，或展开文字说明与来源。原图重排会改变冻结附件，未在本次渲染升级中进行。

样式采样可见普通正文段后距 16px，参考的机制说明为 20px，分别继承 LDS 正文和机制组件。768px 宽时实验面板与正文同轴同宽 696px，参考页的流式工作台宽 704px。共用标题、正文、图头、面板和操作按钮的字号、行高、字重、配色与边框对照见计算样式记录。首课没有复选框，使用正式 showcase/index.html 验证共享复选框与单选框首行对齐。

后续快进场景出现键盘焦点留在旧章的问题。第三轮仅在原焦点仍为旧章标题且目标章节可见时，以 preventScroll 交还焦点。窄屏断点与说明见 docs/markdown-render-contract.md。
浏览器历史遍历核对章节位置、目录高亮和键盘落点。手动向下滚动后跳到其他章节再后退，仍可能回到原章节开头，不能保证像素级恢复。图解查看器关闭时单独核验阅读位置。静态步骤表中的英文状态名在窄屏可能断词。

功能席另记 P3 建议。从无片段的页面用键盘进入答案再后退，页面偏移恢复，但焦点可能仍在屏外答案标题，下一次 Tab 可能退出文档。该路径与有章节片段的前进、后退及 Figure 关闭还焦分开验证。

页面整改预算含上轮已用的一次，本次两次，合计 3/3。末轮另对静态步骤表做隔离试修。320px 和 390px 下 B 表状态列 32px，running 可折为四行。试样让八组状态词完整显示，但两档表内横向滚距均增加 58px，320px 下快照文字离开初始可视范围。试样仅作证据。原预览的静态表与快照可局部滚动，页面没有整页横溢。

视觉席另记 P3 建议。从 02 到 04 后退，先按 Tab 选中 02 源码折叠控件，再前进到 04，浏览器可能保留旧控件焦点，下一次 Tab 可能回到 02。单次历史跳转与目录定位已通过。当前逻辑仅在旧标题持焦时转移焦点，避免打断读者主动操作。


## 复核

在本目录执行 `sha256sum -c SHA256SUMS`。本次沿用 [header 的恢复方法](../header/README.md)，仅保存新增字节的首份副本。保留同级 v020 和 header 两组原包，在本目录执行 `python3 restore.py "$dest"`，其中 dest 指向已有的空仓外目录。脚本按 [完整清单](mar39.json) 恢复 mar39 全部常规文件并逐一核对摘要。浏览器临时套接字及悬空锁链接不归档。原验收目录不变。恢复后可逐文件比对。CLI 的 report 还会比较命令行中的绝对路径和构建环境，须复现原仓库路径、运行根 /workspace/work/runs 及 build.json 所载环境。异址解压仅用于内容核验。
