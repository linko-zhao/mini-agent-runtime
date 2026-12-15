# L01 · 通用 LDS 常驻标题栏接续预览

[离线预览文件](../L01.html)沿用原路径。接续运行的内容、构建、页面验证和独立交付状态以本目录的 `run.json` 为准。查验时请将文件的 SHA-256 与该记录中对应的页面摘要核对，再按 `pageId` 查本轮报告。记录缺失或摘要不符时，不能据此确认新页通过验收。

按[单课生产契约](../../../production/README.md#断点失效与恢复)，仅构建或呈现输入变化且候选和专业事实不变时，可保留有效内容结论。新页需重新构建、功能与视觉双审及独立交付审查（S6–S8）。本次仅限隔离预览，正式发布以 [manifest](../../../course-v2/manifest.json) 为准。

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
