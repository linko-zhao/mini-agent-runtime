# MAR L01 · 预览验收归档

当前版本入口见 [L01 冻结基线](../../acceptance/L01/README.md)。LDS 0.3.0 的原预览、报告、校验清单与复用证据包仍在 [v030](../../acceptance/L01/v030/)。既有 [MAR 旧课件归档](../README.md)保留各自的索引与恢复方式。

## 原路径与归档位置

原路径均相对 `docs/acceptance/L01/`，归档位置相对本页。历史 README、报告、运行记录、恢复脚本及 SHA-256 清单按原字节保存。

| LDS 版本或迭代 | 原路径 | 归档位置 | 原布局出处 |
| --- | --- | --- | --- |
| 0.1.0 · `mar-20261214` | 根下的运行记录、报告、校验清单、证据 ZIP 与截图 ZIP，加原版 `L01.html` 和 `README.md` | [lds-0.1.0](lds-0.1.0/README.md) | [65c97cb](https://github.com/linko-zhao/mini-agent-runtime/tree/65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1/docs/acceptance/L01) |
| 0.1.0 · 后续注释 | 冻结前的根 `README.md` | [README-with-annotations.md](lds-0.1.0/README-with-annotations.md) | [960d935](https://github.com/linko-zhao/mini-agent-runtime/blob/960d9357c8a6f2e5564225f46029d842f0cc3d0f/docs/acceptance/L01/README.md) |
| 0.2.0 · `mar39` 初版 | `v020/` 与当时的 `L01.html` | [lds-0.2.0/v020](lds-0.2.0/v020/README.md) 与[当时的预览](lds-0.2.0/L01.html) | [56570d4](https://github.com/linko-zhao/mini-agent-runtime/tree/56570d45fceda180505244b9879dc6a68248202e/docs/acceptance/L01) |
| 0.2.0 · 常驻标题栏 | `header/` 与冻结前根 `L01.html` | [iterations/header](iterations/header/README.md) 与[接续预览](iterations/L01.html) | [0ff25c8](https://github.com/linko-zhao/mini-agent-runtime/tree/0ff25c8bceaa48693172c38693b867c740f07927/docs/acceptance/L01) |
| 0.3.0 · 冻结验收 | `v030/` | [活动验收目录](../../acceptance/L01/v030/) | [960d935](https://github.com/linko-zhao/mini-agent-runtime/tree/960d9357c8a6f2e5564225f46029d842f0cc3d0f/docs/acceptance/L01/v030) |

## 恢复与校验

大型历史验收 ZIP 已从 main 移出，原始报告、校验清单和验收结论保留采集时的语境。请在[清理前的完整归档](https://github.com/linko-zhao/mini-agent-runtime/tree/history/pre-cleanup-2027-01/docs/course-archive/L01)中按原路径读取附件。冻结基线 v030 的证据重组也需要旧版 ZIP。恢复任一层前，先从仓库根独立检出恢复点，再在该检出中运行原脚本。

```sh
git fetch origin tag history/pre-cleanup-2027-01
git worktree add --detach ../history-review history/pre-cleanup-2027-01
cd ../history-review
```

每层使用一个独立的空仓外目录。恢复脚本先核对该层原始 SHA-256 清单。0.1.0 解开原证据和四个截图 ZIP。0.2.0 解开 `v020` 的四个运行 ZIP。标题栏用这四个基础 ZIP 和两个增量，0.3.0 再用七个后续增量。后两层在临时原布局中调用原恢复脚本，按各自的 `mar39.json` 校验重组文件。

```sh
for layer in v010 v020 header v030; do
    dest=$(mktemp -d) || exit 1
    python3 docs/course-archive/L01/restore.py "$layer" "$dest" || exit 1
done
```

原报告中的相对和绝对路径记录采集时的布局。跨目录链接或原校验命令需要原布局时，可用上表固定提交的 `git archive` 将所需路径提取到独立目录。CLI 严格重放仍需原仓库路径、运行根和构建绑定。历史拒收与局限按各版本报告保留。
