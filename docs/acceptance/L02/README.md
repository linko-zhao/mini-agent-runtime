# L02 消息角色、CallID 与完整工具组

这份记录供 MAR 候选复核与 Learning Toolkit #38 取样。仅限本课原生 Markdown 隔离试产，未发布。源文件在 [L02 候选](../../course-v2/l02-candidate/content.md)。需要复建时请从下表指定的课程提交提取全部输入。

## 取样与校验

| 项目 | 固定值 |
| --- | --- |
| 课程仓库 | https://github.com/linko-zhao/mini-agent-runtime |
| 课件提交 | `2be7ae3bcd87a1a87241938233193d371c57e796` |
| 正文 | `docs/course-v2/l02-candidate/content.md` |
| 资源根 | `docs/course-v2/l02-candidate/` |
| 可选增强 | `docs/course-v2/l02-candidate/render.json`，仅显式传入 |
| 文件身份 | [输入清单](input.json) 与 [全部 11 项原始字节 SHA-256](SHA256SUMS)，路径相对课程仓库根 |
| Toolkit | https://github.com/linko-zhao/learning-toolkit · `ef1cd1b9b98465d050451ad2f1ec91ba2d6fdd9e3e3961125fd7b404382e4fb3` |
| [作者规范 1.0](https://github.com/linko-zhao/learning-toolkit/blob/ef1cd1b9b98465d050451ad2f1ec91ba2d6fdd9e3e3961125fd7b404382e4fb3/docs/authoring.md) | `docs/authoring.md` SHA-256 `7ee0b18ff44751eaed32ad922f3a17415518b1590e939f92708bb4f2cbb125f5` |

记录在课件冻结后另行追加。可在含本记录的检出根执行以下命令，使用新建临时目录取样。不要将记录目录当作转换输入。

```sh
set -eu
sample=$(mktemp -d)
git archive 2be7ae3bcd87a1a87241938233193d371c57e796 docs/course-v2/l02-candidate | tar -x -C "$sample"
(cd "$sample" && sha256sum -c -) < docs/acceptance/L02/SHA256SUMS
```

## 教学行为与判据

1. 遮住实现和答案，用同一问题写出两轮 Request。第一轮一条 user，第二轮在其后追加 assistant 提案、tool 结果，工具定义单列。末次回答只进入结束后的历史。
2. 成功读取与历史接纳分开观察。X01A 正常结束时模型和工具尝试分别为 2、1，历史四条。X04 下轮请求超限时为 1、1，历史仅剩 user。X02 错字段为 1、0，重复提案号为 2、1，不能把组内回指判成重复申请。
3. 用三个请求副本先预测再逐步验证。A 正常作答，B 的回指不符，C 在长度判断处失败。切换、回退和复位只改变教学界面。脚本模拟不能证明 Driver 接受任意历史输入。
4. 无配置保留完整推演、Mermaid 静态图、七个原名原件和独立参考答案。增强版另提供源码预览、答案折叠和工作台。禁脚本或增强失败仍应能读讲义、查答案、下载源码。单文件可独立移动，目录需整体移动。

## 基线与工程实测

开工 main 为 `c51df8b27774550deee9763c81d5916a648cc979`，工作区干净。正式清单为空，选择器仍返回 L01。此次按明确授权以[冻结且未发布的 L01](../L01/README.md)作教学先修，只取 Learning Plan 中 R0、K1 的消息协议部分。选课检查、知识映射与 R0 交接核验通过，常规 L02 发布先修仍未满足。不写学习进度。

[Gate A](../../architecture/stages/R0-Acceptance.md) 的 `78be98ad43752c007767bf1e66d4d8bd3e09ab59` 与开工主线的 go.mod、cmd、internal、integration 零差异。七份链接附件与此提交逐字一致，放在 testdata 内避免参与 Go 包发现。历史验收使用 Go 1.27.4。本次 Linux amd64、Go 1.27.0、CGO 开启，以下命令均退出 0。

```sh
go test -count=1 ./...
go test -race -count=1 ./...
go vet ./...
go test -v -count=1 ./internal/runtime ./integration
```

独立工程审查另测得原例两轮请求 JSON 分别为 306 和 530 字节。上限 529 时读取成功，第二轮没有发出。练习副本将错误字段改填 c1 后，拒绝断言仍成立。接纳后、下一轮检查前的取消时机按源码推断，未强制重现。证据仅覆盖固定脚本和测试替身，未接入真实模型服务。

## 试产差异与内容审查

本轮只替换与原生输入冲突的旧选课、Source v1、绑定、旧构建器和控制器步骤，采用仓外任务记录、冻结提交、独立盲审和离线核验。未执行旧版渲染回归，未声称旧 CLI 流程或阶段 Gate B 通过。未改全仓制度。正文从 L01 与 R0 原件重新设计，无归档课件复用。工作台只演练三份输入，不做完整运行播放器。

初稿 `cd27924fa6612b794aafa9b6bd00c4b427553abb` 的独立教学、工程、规范三席均通过。采纳教学席 T01（P3），在调用号首次出现处补明非空要求，并说明双空回指在脚本和 Driver 上的差别。只改正文，素材与配置未动。

第 1 轮整改后，全新教学、工程和规范三席复核完整提交，T01 关闭，无新增问题。教学席遮住答案完成手推和迁移。技术席实测三条消息中双空编号仍可使脚本作答，首轮空号提案在 Driver 处则为协议错误、零读取。规范席用 GFM 独立解析，确认标题层级、三处答案片段、七个预览目标、单一折叠和章节挂载。记录的审核均由独立 AI 执行，没有据此判断真实学习者的掌握情况。

保护范围席在课件冻结提交复跑 `python3 scripts/check-course-structure.py`、`python3 docs/course-v2/course_map.py check`、`go list ./...` 与 `go test -count=1 ./...`。均退出 0，未发现新 Go 包或正式区差异。

## 离线复建

Linux x86-64，Node v24.22.3，npm 11.19.1，Playwright 1.66.1，Chrome Headless Shell 161.0.8219.4，Noto Sans CJK SC。以下命令在已检出指定 Toolkit 提交的独立目录执行，沿用前面的 sample 变量。先安装系统字体与浏览器系统依赖。

```bash
set -eu
npm ci --ignore-scripts --no-audit --no-fund
npm run build
export PLAYWRIGHT_BROWSERS_PATH="$(mktemp -d)"
node_modules/.bin/playwright install chromium --only-shell
export PUPPETEER_EXECUTABLE_PATH="$(find "$PLAYWRIGHT_BROWSERS_PATH" -name chrome-headless-shell -type f -print -quit)"
src="$sample/docs/course-v2/l02-candidate"
out=$(mktemp -d)
for profile in plain enhanced; do
  opts=()
  if [[ "$profile" == enhanced ]]; then
    opts=(--render "$src/render.json")
  fi
  node dist/cli.js check "$src/content.md" "${opts[@]}" --json
  for run in 1 2; do
    dest="$out/$run/$profile"
    mkdir -p "$dest"
    node dist/cli.js build "$src/content.md" "${opts[@]}" --mode single -o "$dest/L02.html" --json
    node dist/cli.js build "$src/content.md" "${opts[@]}" --mode directory -o "$dest/directory" --json
  done
done
diff -qr "$out/1" "$out/2"
```

无配置和显式配置共两次 check、八次 build，全部退出 0，诊断为空。重复构建逐文件比对 31 项全部一致。完整摘要见 [预览校验表](preview.sha256)，从移动后的四份产物共同父目录检查。预览单独交付，不纳入课程仓库。

| 模式 | 单文件字节数 | 目录合计字节数 |
| --- | ---: | ---: |
| 无配置 | 179130 | 194469 |
| 显式增强 | 472161 | 487635 |

## 浏览器验收与剩余限制

功能、视觉两席独立使用 Chrome for Testing 161.0.8219.4 与 Playwright，移动产物后断网以 `file://` 打开。系统 Chromium 156 受管理策略限制，未更改策略。四个入口均覆盖脚本启停，主页面另测 320、390、宽屏、原生 200%（1440 对应 720 CSS 像素，DPR 2）及断点。原生缩放时常规截图截不全，两席均改用浏览器整窗截图复核，未改页面。

| 检查 | 观察结果 |
| --- | --- |
| 标题和目录 | 中文 H1、七个二级与七个三级标题，深链、刷新、前进后退、键盘和折叠可用。目录按阅读区顶部更新，正文中心稳定。 |
| 静态学习 | 四个入口禁脚本仍可见图与等价讲解，三处答案链接均能阅读对应答案。无配置保留完整两轮 JSON 和纸笔题。 |
| 源码 | 56 次下载原名和字节一致，增强模式 14 次复制保留末尾换行。390 宽度下切换换行，driver.go 滚动宽度由 1347 缩至 352。 |
| 图与交互 | Mermaid 静态 SVG 一致，脚本启用可放大、切换原始尺寸和返回焦点。两种增强产物均以键盘完成三例预测、步进、回退、复位、切换与重试，减少动效模式可用。另在隔离副本模拟动态执行受阻，局部提示保留静态路径。 |
| 视觉 | 宽屏和移动视口未见整页横向溢出。焦点、步骤、错误提示和禁用状态可辨。抽样对比度通过，未穷举语法色。 |

V01（P3）暂缓。320 像素下若系统隐藏滚动条，首表没有显式横向提示。可在表内横滑或聚焦后按方向键读到末列，紧随正文也解释了两个编号。保留标准 Markdown 表格，建议共享工具后续评估滚动提示，未改外部仓库或 Issue。作者规范未规定滚动提示及目录高亮切换的精确位置，本轮按实际可达性与可读性验收。未发现需绕过公开接口的挂载歧义，未做转换适配返工。

本轮未验证 Firefox、WebKit、真机触控、屏幕阅读器播报、跨环境字节一致性或真实学员表现。验收范围止于候选与本地预览。未更新 manifest、发布入口、L01 基线、Runtime、归档及自动化。
