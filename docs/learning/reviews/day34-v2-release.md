# Day 34 正式 V2 首发与自动化切换验收（Issue #3）

2026-12-04（Asia/Shanghai）。基线 main：`e63fc3987e1db04854a24b24414fe1d696057d12`，Issue #2 已完成。核对连续正式 Day01–33、索引与首页一致，Day15/29 历史 V2 不计新日。由本次获授权的 Issue #3 实施者手动首发 Day34，**不是定时任务执行结果**；后续同一任务从真实 Day34 之后恢复 Day35。未提前生成 Day35。

## 教学、架构与资料核对

- 按路线选择「记忆更新、失效策略」，先写独立讲义（部署摘要 r7 → r8 的竞态），再推导完整观察条件、原子修改、冲突、ABA 与 TTL/墓碑取舍；不是从源码缺陷反推选题。六章、共享全局 SVG 的 memory 焦点、Day29/31/32/33/18/28 关联、理解题和下一日复盘均已核对。
- etcd v3.5.17 真实源码 checkout `507c0de87bd5034e3de4ab76ebf96b54dae0cd52`，核对 client/v3/compare.go Compare/Value/ModRevision、txn.go If/Then/Else/Commit、op.go OpDelete。课程区别源码机制与自研设计映射；未部署真实 etcd，未验证网络事务、持久化或模型效果。
- 新增可选 MemoryStore 条件维护端口和测试；不改旧 Store.Put/Get、Recall、Agent、RunState 及学习者实现。维护是独立宿主操作，无新增模型/工具执行调用路径，故原生命周期画布及原记录的真实参考 SHA 不改。

## 实际 Go 与练习验收

Go 1.22.2 linux/amd64（官方发行包 SHA256 `5901c52b7a78002aeff14a21f93e0f064f74ce1360fce51c6ee68cd471216a17`）。默认 PATH 上 /usr/bin/go 非 Go 语言编译器；使用核验过的临时官方工具链，未改仓库依赖。实际执行：

| 命令 | 退出码与结果 |
| --- | --- |
| `go test -race ./examples/internal/memory -run '^TestDay34' -count=1 -v` | 0，四组测试及两个并发子测试通过 |
| `python3 docs/learning/exercises/verify.py --days 34 --report docs/learning/exercises/day34/verification.json` | 0；隔离骨架 compile=0，真实 TODO red=1，原测试参考/race=0，兼容累计副本回归=0 |
| `go test ./examples/...` | 0 |
| `go test -race ./examples/...` | 0 |
| `python3 docs/learning/verify-v2.py --base origin/main` | 0；34 个正式日、3 个 V2 页面、附件/首页/历史资源核验 |
| `node --check docs/learning/assets/v2/memory-update-lab.js`、`git diff --check` | 0 |

[隔离练习原始日志](../exercises/day34/verification.json)、[普通回归](../exercises/day34/examples.log)、[race 回归](../exercises/day34/examples-race.log)。没有运行真实学习者工程的测试；练习完成与知识掌握不得由本报告推断。

## 真实浏览器

使用已下载的官方 Chrome Headless Shell 158.0.8127.107（Linux，独立临时上下文）；系统 chromium 二进制缺失，完整 Chrome 启动被环境 socket 权限拒绝，改用官方 headless shell 成功。浏览器启动即离线，打开本地 file://；1440×844、390×844 两宽度。均无页面横向溢出、六节齐备、附件默认关闭；截图人工核对灰度阅读、地图与单列控件。两宽度分别通过竞争下的条件/无条件维护四条路径，以及无竞争时条件更新/失效两条路径，重置、终态禁用、键盘 Enter/Space、刷新自评、前一课/首页及首页 Day34 主入口。通过实际复制按钮 + Control+V 粘贴至测试文本框，再与 9 份附件原始 UTF-8 字节比较；实际离线下载文件名与字节均匹配。两宽度共 18 次逐附件复制/下载配对比较。首次加载及刷新期间 navigator.onLine=false，外部 HTTP(S) 请求/页面错误均为零。[浏览器验证记录](../exercises/day34/browser-verification.json)。

## 定时任务切换核对

实际查询并更新已存在的「Agent Runtime 56 天学习」任务，只提交 prompt 字段；更新后再次独立读取，保存的 prompt 与 [V2 规范正文](../automation-v2.md#可直接使用的任务提示词) 完全相同。以下字段前后一致（不公开任务私有标识）：

- task ID、标题、启用状态（active）、定时模式 exact_schedule、时区 Asia/Shanghai、每日 03:00，DTSTART 2026-12-06 03:00，RRULE FREQ=DAILY;COUNT=23，下一计划 2026-12-06 03:00。
- 原既有会话 thread_id、thread_mode、模型、reasoning、继承的环境及工作目录均一致。没有新建任务或强制触发额外运行。
- 课程持久进度由 main 正式页 + 首页 + lesson-index.json 三者核对，手动发布 Day34 后，余 Day35–56（22 课）；仍保留旧 23 个触发时隙，若最后一个触发时已完整发布 Day56，则只返回已结束，不发布 Day57、不重置、不覆盖任何历史页。Day56 结束条件保留。
- 回滚：参考 [V1 提示词历史快照](automation-v1-prompt-backup.md)，仅替换同一任务提示词（回滚时根据 main 实际进度去除过时静态日号）；保留原启用状态、时间、频率与结束条件，已发布 Day34 不删除、不回拨，无须重写历史页。

本报告提交前完成实际校验。发布结果以包含本报告的 main 提交和 Issue #3 完成状态为证；未来定时触发本身尚未发生，不能宣称已验证未来运行。
