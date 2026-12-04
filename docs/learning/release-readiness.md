# V2 版本、导航与发布检查

以 [课程版本索引](lesson-index.json) 记录已发布日、首选版本和验收。正式日序由仓库中的 `agent-runtime-day-XX.html` 确定，从 01 连续到最后一日。历史新版使用 `agent-runtime-day-XX-v2.html`，与原版共用日序。未来直接发布的 V2 使用正式文件名并标记 `data-version="2"`。

- 首页周目录每一天只设一个主入口。历史 V2 查验通过后作为主入口，旁边保留 `legacy-edition` 原版链接。待验收时首选仍为原版。V2 相邻课件按索引的 `previous` / `next` 链接到对方的首选版本，尚未发布时省略对应链接。历史 V2 底部还需提供 `data-nav="original"`，全部 V2 提供 `data-nav="home"`。历史 V1 页面及其导航保持原样。
- 索引中仅手工登记 V2 的 `mapFocus` 与验收报告相对于本目录的 `verification`。未验收时留空。新增条目可先写 `day` 和这两项，再运行索引刷新命令。文件名、首选版本、迁移状态、相邻路径由脚本从工作树和这两项登记推导。验收报告应记录基线、教学审查和真实验证结果。
- 练习附件仍从 [既有练习 manifest](exercises/manifest.json) 读取。新课或迁移新增附件时更新对应日的练习登记，使用现有隔离验证脚本核对编译、预期红灯、参考绿灯及累计回归。

在仓库根目录执行以下检查。需要取得 Git 基线历史。

```sh
# 仅当正式页面、版本登记或验收状态变化时刷新派生索引，再同步实际首页和导航。
python3 docs/learning/verify-v2.py --update-index
python3 docs/learning/verify-v2.py --base origin/main
python3 docs/learning/exercises/verify.py --days 15 29
git diff --check
```

静态检查覆盖连续日序、首选及原版入口、六节、唯一 ID、共享地图及高亮、相邻链接、本地资源和练习原文。它核对初始迁移基线中的 V1、V1 样式、附件与生命周期画布。`--base` 额外保护指定基线中的 V1 正式页。未维护 GitHub Actions 工作流，当前按提交前命令运行。

浏览器用桌面与 390px 分别检查页面无横向溢出、章节与实验及键盘折叠。通过真实复制再粘贴到空白输入框，和仓库附件逐字比较。下载文件比较字节。在独立浏览器中打开 `file://`，断开网络后刷新，重复检查实验、折叠、复制下载以及同一文件的进度恢复。在相邻 V2 尚未迁移时点击原版回退入口。记录任何未验证项和确切原因。

Day 15/29 样板已获学习者确认；[Issue #3](https://github.com/linko-zhao/mini-agent-runtime/issues/3) 已获授权切换既有定时任务到 V2。首个新正式日 Day34 的实际验收见 [Day34 报告](reviews/day34-v2-release.md)。
