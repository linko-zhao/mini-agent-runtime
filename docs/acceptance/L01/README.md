# MAR L01 · 首课冻结基线

《模型如何通过工具回答文档问题》的内容基线为 **1.0.0**，渲染基线为 **LDS 0.3.0**。[冻结清单](baseline.json)记录状态 `Frozen` / `Unpublished`、候选与页面 ID、固定提交及文件摘要。正式发布状态见[课程清单](../../course-v2/manifest.json)。

- [Markdown 与附件](../../course-v2/l01-candidate/)固定在源码提交 `6de8d682755b026d9749fa4f762b7df10155c749`。
- [离线预览](v030/MAR-L01-LDS-0.3.0.html)来自构建提交 `eb32ab5d4e38d1f2498b688eb4a4ad6fe6a31fac`。构建方式见[本地构建与验证](../../markdown-render-contract.md#本地构建与验证)，依赖见 [Vendor 锁](../../../scripts/course_render/vendor/vendor-lock.json)。
- `mar39` 的 S8 第三轮独立交付审查通过。见[运行记录](v030/run.json)、[独立报告](v030/reports/delivery-f45ab94efb03.json)与[验收及已知限制](v030/README.md#领域差异)。

## 校验与恢复

在仓库根运行。恢复器会核对原 SHA-256 清单，并从原包恢复运行证据。每层使用一个新的空仓外目录。

```sh
dest=$(mktemp -d) || exit 1
python3 docs/course-archive/L01/restore.py v030 "$dest"
```

[历史归档索引](../../course-archive/L01/README.md)列出 LDS 0.1.0、0.2.0 与常驻标题栏迭代的原路径、归档位置、固定提交和恢复命令。历史 CLI 严格重放依赖原绝对路径与环境，仓外恢复用于核对内容。
