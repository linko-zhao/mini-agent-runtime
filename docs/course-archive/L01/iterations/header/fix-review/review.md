# MAR 历史导航独立工程复核

本次 P1 复测通过，未发现本次变更新增的阻断问题。仅工程复核，不签 S7。只读工作区起点 7a5583389efd7d6d334ad00dd6c513209bd5dd86 加 fragments.js 未提交修改，复核结束时两文件内容与 0d4597cf425e964840cc0f4ed6c80814955d3a86 一致。相对 88b6b0a 只有测试和 MAR 片段适配。origin/main 本地引用 159ba6f。对照授权与 AGENTS、Roadmap，未触及 LDS、Runtime、候选、正式发布或调度。vendor 相对 56570d4 无差异，verify-vendor.mjs 搭配锁和 ZIP 通过（vendor.log）。

从仓库根目录 source /workspace/work/environment 后，设 d=/workspace/work/header/fix-review，运行 python scripts/build-course-preview.py --source docs/course-v2/l01-candidate/content.md --output "$d/page.html"。页面 SHA256 db6114a7edf67028782b8904b391bbc40baa0f0c5c5d75ef72a43633c29efb7b。node tests/test_mar_presentation.mjs --html "$d/page.html" 退出 0（test.log，Node 24.22.3，Chromium 151.0.7922.34）。390×844 第 5 次、320×900 第 2 次命中 back → frame → hashchange，回退末章焦点、当前项、可见性及前进首章检查通过。前进未要求焦点转移。40 次上限仍有环境时序风险，未命中会报错。

另用 node "$d/check.cjs" 独立检查，等待六帧，manual.log 的 BFH 即上述顺序。320、390 普通与同帧回退均回到末章 y=24446、21714，前进回到首章，目录收起且当前项匹配。适配仅在目录链接点击后一帧内观察不同 hash 的 popstate，检测滚动变化且旧目标被重新对齐后才纠偏。未修改历史条目或接管焦点。

限制：在末章手动偏移 ±140px 后通过目录切换，普通与同帧返回都重新对齐末章，不能承诺保留打开目录前的像素位置。manual.log、plus.log、wheel.log 的 ok=false 含严格像素比较。仅用 88b6b0a 的 fragments.js 替换页内同段脚本作对照，baseline.log 普通回退同样如此。无 hash 起点 y=2200 以 DOM click 触发目录时，原版普通回退也是 y=2592（directbase.log），目录展开会改变布局。未见新引入的偏移差异。未测其他浏览器或真机。
