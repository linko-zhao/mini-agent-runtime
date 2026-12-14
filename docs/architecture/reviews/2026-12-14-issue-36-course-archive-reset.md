# Issue #36 · 旧课件归档与新一轮课程入口重置验证

日期：2026-12-14｜开工 main：`7e33262fb0932908949cfe5f174a9ce3a9347ea3`（与 `origin/main` 一致）｜类型：文件、课程入口与检查契约重整；不制作或发布新课，不修改 Runtime。

## 交付结果

- [归档索引](../../course-archive/README.md)逐项登记开工 main 的旧正式 L01、L02 候选、教学样板、HTML/CSS/JS、源码附件、manifest、Toolkit Profile、生成入口和相关审阅，并登记 L03–L06、旧 Day01–34、首次清理前快照、Toolkit/LDS 隔离验证的固定来源。
- `main-2026-12-14/` 保存 22 份旧文件。21 个 `git mv` 重命名均保持 100% 相似度；旧 manifest 按开工提交原文保存。逐文件 `cmp <(git show <开工SHA>:<原路径>) <归档路径>` 全部通过。
- 当前 [manifest](../../course-v2/manifest.json) 为 `units=[]`，[课程入口](../../course-v2/index.html)显示 0 个已发布单元、首个新单元 L01，没有 `lXX/index.html` 正式课目录。[归档 HTML 入口](../../course-archive/index.html)提供旧正式 L01、样板、L02 候选及固定历史链接。
- [README](../../../README.md)、[AGENTS](../../../AGENTS.md)、[STATUS](../../../STATUS.md)、[生产流程](../../course-v2/pipeline.md)和 [Learning Plan](../../refactoring/03-Learning-System-V2-Plan.md)已同步。R0 Gate A `78be98ad43752c007767bf1e66d4d8bd3e09ab59`、Go 源码/测试、Scenario、知识地图和通用检查器保留为现行事实来源。
- 两个既有归档远端引用分别仍为 `e3feaadaa0d013dc5e2785ab384a87a526ff6c8e`、`63ae49f8d2ad2ea8ad74bfae35f6630ad496d972`，未移动或改写。

## TDD 红绿记录

公共测试接缝是既有 `check-course-structure.py` 与 `course_map.py` CLI，覆盖 Issue 约定的空发布入口和下一单元选择，不测试内部函数。

1. 新增空目录正例后，`python3 -m unittest scripts.test_course_structure.CourseStructureCliTest.test_empty_course_has_zero_published_units -v` 按预期失败：`no lessons found`。移除“至少一课”限制并明确输出 `no published lessons` 后，同一测试通过。
2. 新增零发布选择测试后，`python3 -m unittest scripts.test_course_map.CourseMapCliTest.test_zero_publication_restarts_at_l01 -v` 按预期失败：实际 `publishedUnits=['L01']`。重置 manifest 与 STATUS 发布摘要后，同一测试通过，返回 `ready/L01`、R0 固定 SHA、K0/K1/K3 和空单元前置。
3. 既有 L01 HTML 与 L02 选择器反例继续使用归档 fixture，保留固定源码、导航、资源、重复 ID、失效前置和发布冲突覆盖，没有删除这些负例。

## 自动检查

环境：Linux x64，Python 3.14.4，Go 1.27.0。以下命令在最后一次代码/测试改动后执行，均退出 0：

| 命令/检查 | 实际结果 |
| --- | --- |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 15 项通过，含空课程、新 L01、归档 L01 正例及既有负例 |
| `python3 -m unittest docs/architecture/engineering/check_handoff_test.py -v` | 8 项通过 |
| `python3 scripts/check-course-structure.py` | `Course structure passed: no published lessons` |
| `python3 scripts/check-course-structure.py docs/course-archive/main-2026-12-14/course-v2` | 归档旧 manifest、入口与 `l01/index.html` 一致，固定源码摘录通过 |
| `python3 scripts/check-course-structure.py --markdown <7 份迁移 Markdown 与归档索引>` | 8 份文件通过；旧 R0、规范、Profile、交接和相对附件链接可解析 |
| `python3 docs/course-v2/course_map.py check` | `status=ok`、15 个主题、`publishedUnits=[]`、R0 Accepted |
| `python3 docs/course-v2/course_map.py next` | `ready/L01`，K0/K1/K3，R0 固定 SHA 与 Scenario 证据齐全 |
| `GOPROXY=off go test -count=1 ./...` | 全部 Go 包通过 |
| `GOPROXY=off go test -race -count=1 ./...` | 全部 Go 包通过 |
| `GOPROXY=off go vet ./...` | 无诊断 |
| `test -z "$(gofmt -l cmd internal integration)"` | 无格式差异；Go 文件未改 |
| 22 份归档文件与开工提交 `cmp`；manifest 单元数与当前 `lXX` 目录计数 | 字节全部一致；当前发布数 0、正式课目录数 0 |

## 真实浏览器与离线资源

通过 `python3 -m http.server 8765 --bind 127.0.0.1 --directory docs` 提供本机页面，使用 omp 管理的 Headless Chromium 157。

| 页面 | 实际结果 |
| --- | --- |
| 当前 `/course-v2/`，1280×800 | 可见“尚未发布单元”“首个新单元为 L01”和 0 单元 manifest 链接；截图确认无旧课单元链接 |
| `/course-archive/`，1280×800 | 归档导航、旧正式 L01、样板、L02 候选和固定历史入口可用；截图确认与当前课程分离 |
| 旧正式 L01，1280×800 | HTML、共享 CSS、控制 JS、课件 JS 共 4 个请求均 200；5 个源码区存在，页面错误为 0 |
| 旧 L01 样板，390×844 | HTML、样板 CSS、样板 JS 共 3 个请求均 200；5 个源码区存在，页面错误为 0，无页面横向溢出 |
| 两课分别加载后切换 `offline=true` | 提交正确预测并运行到 R0-X01A 第 8/8 帧；模型/工具 2/1、历史 4 条、final 正文正确；离线期间请求均为 0、页面错误均为 0 |

首次未填写预测直接点击“运行到结束”时表单未启动；读取页面状态后按原契约填写四项预测再运行，以上记录只采用实际完成结果。

## 双轴审查整改

固定点为开工 SHA `7e33262fb0932908949cfe5f174a9ce3a9347ea3`，首次实现提交为 `e70ceccc3564d485566efa9c83a61979013d9c34`。Standards 轴报告 2 个硬性问题和 1 个判断项，Spec 轴报告 3 个 P2；均在本提交前整改：

- #35 的历史发布回读改指归档 manifest；当前入口使用独立 `index.css`，归档入口使用归档样式，两者在桌面与 390px 恢复 DESIGN 基线且无页面横溢；测试夹具合并复制循环。
- 用兼容符号链接恢复旧 manifest、HTML 和审阅中的 R0/规范相对路径，22 份归档原文件未改；全部迁移 Markdown 链接复验通过。
- Toolkit 运行候选/收据与上一层 Profile/交接分别登记；LDS shell 预览单列未发布候选 ZIP 的 SHA-256 `672fc7712fa6d36765335c5b5f3ded6ad226b5b619fb3a239a769902360471f4`。

## 未验证项与边界

- 未运行远端 CI、Safari、Firefox、实体读屏或完整 WCAG 检查；本次浏览器验证只覆盖上述 Chromium 页面与交互。
- Toolkit/LDS 隔离产物按固定报告登记，没有重建外部临时 `r4-preview.html`、`r4-shell-preview.html` 或宣称其可直接打开。
- 新 L01 由 #38 独立制作，LDS 构建由 #37 独立接入；本任务没有制作、构建或发布任何新单元，也没有恢复自动化、操作个人工作区或创建标签。
