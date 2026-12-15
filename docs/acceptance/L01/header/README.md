# L01 · 通用 LDS 常驻标题栏接续预览

[离线预览](../L01.html) · [运行记录](run.json) · [校验清单](SHA256SUMS) · [追加授权](authorization.txt) · [补充派工](supplementary.jsonl)

#39 的 `mar39` 沿用原候选与 S5 内容结论，按[断点恢复规则](../../../production/README.md#断点失效与恢复)从 S6 重建。MAR 通用构建器默认接入 LDS 0.2.0 原生标题栏，LDS 本体保持原样。内容为 Content Ready，构建为 Built，页面为 Verified。仅交付隔离预览，未正式发布或启用调度。正式发布以 [manifest](../../../course-v2/manifest.json) 为准。

| 项目 | 标识 |
| --- | --- |
| 构建提交 | `0d4597cf425e964840cc0f4ed6c80814955d3a86` |
| candidateId | `e2b6f2e17b91550d06b3bc26f41b0961e2f26d92d3105572e7b76b78381f34d2` |
| pageId | `a6daf30a7f29a4c51cfa8f19a281b9ca1417bd45417a307e4d3532b91f05b55c` |
| HTML SHA-256 | `db6114a7edf67028782b8904b391bbc40baa0f0c5c5d75ef72a43633c29efb7b` |

## 从首次失败到复审

1. [工程审查](prearchive/README.md)发现检测未能拒绝三类异常，整改后独立复查通过。[首次构建](reports/build-0a47e8e6b6d5.json)通过。S7 [功能席](reports/functional-0692efd47b51.json)在 320×900、[视觉席](reports/visual-62312c09e8f1.json)在 390×844 分别发现 P1。键盘从末章跳到首章再立即后退，地址已回到末章，屏幕仍停在首章。见[事件轨迹](history-archive/README.md)。
2. [一次 page-fix](reports/page-fix-f08dfe70b5f0.json)修复紧凑目录点击后同帧内的历史定位冲突。MAR 仅在过期定位覆盖浏览器恢复位置时纠偏。[工程复核](fix-review/review.md)通过。回退后仍可能重新对齐章节，不能保证保留手动滚动的像素偏移。页面整改用量 1/3，内容 0/3。
3. [重建提交](reports/build-4a4731c5eb31.json)直接引用空的 `command-7.log`，收件拒绝。两次输出一致时 `cmp` 成功且无输出。运行记录保留拒收决策，原件在该任务 evidence 下。重派的[独立构建席](reports/build-a59a0ee527a1.json)以 `build.json` 的退出码及非空 `verify.log` 证明一致性，通过收件。
4. [功能复审](reports/functional-d6290e610bc1.json)与[视觉复审](reports/visual-8b9caab940de.json)均将两项 P1 判定为 fixed。[S8 独立交付审查](reports/delivery-de00d3b4ca30.json)通过，运行状态为 Completed。

## 标题栏与定位实测

两席分别以 Chromium 151.0.7922.34、Playwright 1.62.1 离线打开同一 HTML。各自 `tasks/<任务 ID>/evidence/browser.jsonl` 中有 95 条 header 记录，高度均为 65 CSS px，error 均为空。scroll 记录含往返逐帧坐标。1200 宽时，高 639 和 640 的标题栏随页面滚出，高 641 时吸顶。原生 200% 缩放后 320×406 也释放标题栏。

| 复审席 | 320 和 390 宽分别复核的后退、前进、刷新落点 | 遮挡核对 |
| --- | --- | --- |
| 功能 | 各 78 个 | 后退目标顶边分别为 80.69、81.19，均在页眉底边 65 下方，焦点框可见 |
| 视觉 | 各 72 个 | 目标顶边为 80.625–81.188，地址、唯一当前项与可见章节相符 |

视觉席原图可对照[桌面首屏](screenshots/HD1440-top.png)、[图解](screenshots/HD1440-diagram.png)、[单步演示](screenshots/HD1440-step.png)、[390 首屏](screenshots/HD390-top.png)、[320 单步](screenshots/HD320-step.png)、[640 高滚出](screenshots/more640x1200-target.png)和[641 高吸顶](screenshots/more641x1200-target.png)。

**遗留 P3**　320 和 390 宽时，图内 16 px 图例缩至约 8.23 和 10.23 px，低于 14 px 目标。可读图后逐项说明或打开原始尺寸查看细节。此次未覆盖所有真机、浏览器或读屏软件。

## 还原与校验

在本目录执行。保留相邻 v020 的四个原始 ZIP。本轮 `mar39-delta-*.zip` 只保存新增内容的首份副本。[还原脚本](restore.py)按[完整路径与摘要](mar39.json)从两组包中重组文件并逐一校验，包含失败、拒收、复审及历史记录。目录用 null 标识。日志绝对路径保留采集现场值。

```sh
sha256sum -c SHA256SUMS
dest=$(mktemp -d) || exit 1
python3 restore.py "$dest"
cmp run.json "$dest/mar39/run.json"
cmp ../L01.html "$dest/mar39/tasks/build-a59a0ee527a1/artifacts/preview.html"
```

如需复跑，在上述构建提交的独立完整检出中，按 [CLI 手册](../../../production/mar-cli.md)准备 Python 锁定依赖、Node、Playwright 和 Chromium。在仓库根目录执行以下命令。完整命令与退出码见还原后构建席的 `evidence/build.json`。

```sh
set -e
d=$(mktemp -d)
src=docs/course-v2/l01-candidate/content.md
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
for name in preview repeat; do
  python3 -B scripts/build-course-preview.py --source "$src" --output "$d/$name.html"
done
cmp "$d/preview.html" "$d/repeat.html"
sha256sum "$d/preview.html"
node scripts/smoke-mar.mjs --html "$d/preview.html" --source "$src" --engineering "$PWD" --out "$d/browser"
node tests/test_mar_presentation.mjs --html "$d/preview.html"
```

## 复验原预览

#39 的 [LDS v0.2.0 运行记录](../v020/run.json)和[校验清单](../v020/SHA256SUMS)属于 `mar39`。清单中的 `../L01.html` 对应提交 `56570d45fceda180505244b9879dc6a68248202e` 的[原版 HTML](https://github.com/linko-zhao/mini-agent-runtime/blob/56570d45fceda180505244b9879dc6a68248202e/docs/acceptance/L01/L01.html)，SHA-256 为 `7d90a444af9e8d1222d182da5a24be9d797dab5606c340a0e41a3dfbf7fc75d5`。

在仓库根目录执行以下命令，将原页与整套 v020 记录恢复到同一临时目录，保留工作区中的接续预览。

```sh
base=56570d45fceda180505244b9879dc6a68248202e
tmp=$(mktemp -d) || exit 1
git archive "$base" docs/acceptance/L01/L01.html docs/acceptance/L01/v020 | tar -xC "$tmp"
(cd "$tmp/docs/acceptance/L01/v020" && sha256sum -c SHA256SUMS)
```

更早的 LDS v0.1.0 运行 `mar-20261214` 使用另一份清单，见[历史记录与恢复命令](../README.md)。
