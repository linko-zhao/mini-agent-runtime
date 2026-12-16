# MAR 接入代码独立复审

结论为通过。比较基线为 0ff25c8bceaa48693172c38693b867c740f07927，范围为工作树中的渲染、回归与接入说明，含待跟踪 ZIP。离线开发预览 mar4.html 的 SHA-256 为 f8672c8eadd8d96321c39a77f543796edb233c77f590146c0e17058301468a70。本次未修改仓库，复查不代替正式 S6–S8 验收。

## 发现及修复验证

原预览 mar3.html 在 1440、768px 下八个面板均出现 18px 操作区位移。提交首个预测，前进一步再播放，状态由“● 执行中”变为“● 执行中 · ● 执行中”，首面板控制区相对顶部从 781px 变到 799px，暂停后恢复。与 LDS DESIGN.md 第 140 行的稳定布局要求冲突。原测试只比较手动步进，未覆盖中间步的播放状态。

修正位于 scripts/build-course-preview.py 第 130–131 行，为状态文字预留两行并放宽可用宽度。tests/test_mar_presentation.mjs 第 137–150 行加入中间步播放和暂停的高度断言。用 Chromium 1234 离线加载 mar4.html，在 2560、1920、1440、1280、768、520、390、320px 各遍历 8 个面板，逐步触发播放、暂停、下一步，记录控制区与面板顶部相对距离，最大绝对变化 0px。该项同步检查状态切换，不测定时器时长。

## 其余核查

- scripts/build-course-preview.py 第 26–39、80–94 行依锁验包并从包中内嵌资源。Node 校验器通过，ZIP 摘要 e7e5f5b5c726ea00693cc284d4ffe4f92e5750adf648fa392e10f98342e9aa11 匹配正式包。HEAD 可检出 0.2.0 的 ZIP 及配套锁，摘要相符。提交应包含新 ZIP。docs/markdown-render-contract.md 记录替代冻结生产示例的核验命令。
- 对照 LDS docs/integration.md、DESIGN.md 第 59、112、138–147 行及 showcase/agent-runtime.html 第 812–823 行。页壳、Figure 和工作台的原版 JS 在 HTML 中各出现一次。scripts/course_render/lesson.py 保留普通标题锚点，给图头及图注分配唯一 ID。fragments.js 沿用展开与历史偏移补偿，未另建目录跟踪器。scenario.js 复用 LearningWorkbench.create，不自建播放计时器。场景定位是独立面板之间的跳转，保留每组预测，不替换输入。
- 与历史 runs/mar39/tasks/build-a59a0ee527a1/artifacts/preview.html 逐项比对，26 个原文标题及 ID、2 个图像数据 URL、9 个下载名及地址、8 组场景数据、13 段源码证据代码一致。
- 390px 下启用和停用脚本均用 Enter 从页眉进入“预测实验”。无脚本时逐面板核对静态矩阵行数与步骤数一致。启用脚本后播放首面板再跳至第三面板，原面板进入 paused。紧凑目录 End 后返回，中文 hash 与唯一当前目录项同步至“06 预测实验”。
- git diff --check 通过。独立检查限 Chromium 及上述路径，未实跑完整生产链或其他浏览器。

## 57020d6 至 be73149581903b07b9abe6536dcddce3d434c851 追加审查

复审通过。scripts/course_domain.py 第 406–433、468–473 行依据 HTML 原始字节 SHA-256 仅切换原页头结构、旧工作台换行判据。两个摘要分别匹配 build-0a47e8e6b6d5 和 build-4a4731c5eb31（与 build-a59a0ee527a1 同内容），不会依据日志或 HTML 声明自行降级。其余宽度、溢出、状态保留和证据检查未移除。scripts/test_course_domain.py 第 163–176 行覆盖附加单字节、旧规则用于新版及反向误用。实跑 test_course_domain.SmokeEvidence 5 项通过。另读取历史 HTML 与 browser.jsonl 调用 validate_smoke，functional-0692efd47b51、functional-d6290e610bc1、visual-62312c09e8f1 的 retry 和 visual-8b9caab940de 通过。visual-62312c09e8f1 初次失败日志仍因 run 证据拒绝，未列入的 7d90a444… 预览被拒。

mar4 在 800px 高度的 5 次往返未失焦，900px 高度的 10 次往返中第 7 次焦点从首个目录链接退回 BODY。修订版 scripts/build-course-preview.py 第 104–106 行让焦点交给 LDS 媒体查询监听器后才隐藏原控件，无重复导航脚本。tests/test_mar_presentation.mjs 第 177–195 行新增键盘焦点、可见性和展开状态检查。离线实测 mar5.html（SHA-256 a89bb7edd88b6b626a2d2752e3200bafef438ddb9041be1e953072fd142e8032）在 900px 高度下连续 25 轮 1280→320→1280，均由首个目录链接交给紧凑目录 select，再交还桌面目录 summary。目录开合均为开→关→开。未发现剩余阻断项。

## 独立验收工作树相对 be73149 的增量复核

功能通过。仅检查 /workspace/mini-agent-runtime 的三个渲染文件、指定开发预览及其 final 版。git diff --check 通过。

- scripts/course_render/fragments.js 第 22–65 行将历史定位保护扩至桌面目录。离线 Chromium 1280×900，在 177ed5ed… 预览中从末项导航到首项并立即后退，再前进，共 15 轮。包含一次 back→frame→hashchange 的关键时序。后退均恢复原标题纵坐标（容差 1px）及当前目录，前进均能对应首项并避开页眉。
- scripts/build-course-preview.py 第 142–150 行及 scripts/course_render/lesson.py 第 366–370 行。320、390、576px 下 8 个场景输入与预测均堆叠，按文字测宽并扣除内边距和箭头后，选中标签仍有余量。577、768、1280px 恢复并排，均无页面横向溢出。仅 576px 及以下有放大控件时出现 2 个提示。320px 实际操作“原始尺寸”后 Esc 返回按钮，无脚本模式提示为 0。提示只改善查看入口，不改变原图字号。
- final/preview.html（983ee0bb26197fa74bcb3bf193e6504a81c0aa9383bacccac9480d07fe2b78d9）新增 focusin 保护，只在同一待处理链接、hash 仍匹配且 LDS 把焦点移至目标标题时还给 select。390px 使用三次 Tab 进入紧凑目录后，连续 20 轮 ArrowDown、Shift+Tab 均回到目录，End 后正常聚焦“来源与附件”。另在标题获得焦点时同步返回 select，下一帧仍保留选择器焦点。旧版 20 轮常规按键亦未失焦，该轮常规检查不能独立证明原竞态出现频率。
- 非阻断说明。docs/markdown-render-contract.md 第 49 行仍写 22.5rem，当前场景堆叠实际为 36rem，建议接入说明注明此例外。此增量未新增仓内持久测试。

## 639f32f 后 popstate 增量复核

针对章节间前进、后退后 Tab 错位的修正通过。已确认 docs/markdown-render-contract.md 第 49、53 行更新了 36rem 条件，关闭此前关于文档断点的提示。scripts/course_render/fragments.js 第 22–35 行只处理两个不同的编号章节 H2，下一帧确认焦点与片段未改变且目标完整落入视口后，使用 preventScroll 转交焦点。未改目录状态机。git diff --check 通过。

离线 Chromium 对照旧版 983ee0bb… 与 page-fix-d3de010b20eb/evidence/test.html（4cbadc5450d0a7accf9b573a0426648c1df1d3993284007f08f6023df2964c31）。1280、390、320px 均从“预测实验”导航到“来源与附件”，后退、Tab、前进后再次导航到“预测实验”并后退。旧版 hash 在“来源与附件”，焦点留在“预测实验”，Tab 把视口拉回“实验答案”。新版聚焦“来源与附件”，Tab 进入该章首条源码链接，纵向位置分别保持 18098、24746、27866px。前进到“预测实验”再 Tab 可进入“实验答案”。在 popstate 期间另将焦点交给跳到正文链接，三档均未被延迟回调抢回。

边界观察：另测从“预测实验”手动下滚 900px 再导航到“来源与附件”后后退，两版在三档均回到“预测实验”章首。本次修正不覆盖所有手动偏移恢复情形，未新增仓内回归脚本。
