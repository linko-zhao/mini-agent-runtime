# MAR L01 · 首课冻结基线

《模型如何通过工具回答文档问题》的内容基线为 **1.0.0**，渲染基线为 **LDS 0.3.0**。[冻结清单](baseline.json)记录状态 `Frozen` / `Unpublished`、候选与页面 ID、固定提交及文件摘要。正式发布状态见[课程清单](../../course-v2/manifest.json)。

- [Markdown 与附件](../../course-v2/l01-candidate/)固定在源码提交 `6de8d682755b026d9749fa4f762b7df10155c749`。
- [离线预览](v030/MAR-L01-LDS-0.3.0.html)来自构建提交 `eb32ab5d4e38d1f2498b688eb4a4ad6fe6a31fac`，使用 [Vendor 锁](../../../scripts/course_render/vendor/vendor-lock.json)固定的 LDS ZIP。
- `mar39` 的 S8 第三轮独立交付审查通过。见[运行记录](v030/run.json)、[独立报告](v030/reports/delivery-f45ab94efb03.json)与[验收及已知限制](v030/README.md#领域差异)。

## 重建离线预览

准备 Python 3.10+、Node.js 和 Git，从仓库根执行。命令在仓外先创建空输出目录，再用散列锁定的依赖构建并逐字节比对冻结页面。环境及资源校验见[本地构建与验证](../../markdown-render-contract.md#本地构建与验证)。

```sh
set -eu
build_dir=$(mktemp -d /tmp/mar-l01-build.XXXXXX)
mkdir "$build_dir/output"
python3 -m venv "$build_dir/venv"
py="$build_dir/venv/bin/python"
"$py" -m pip install --require-hashes -r scripts/course_render/requirements.txt
"$py" scripts/build-course-preview.py \
  --source docs/course-v2/l01-candidate/content.md \
  --output "$build_dir/output/preview.html"
cmp "$build_dir/output/preview.html" docs/acceptance/L01/v030/MAR-L01-LDS-0.3.0.html
```

## 校验与恢复

在仓库根运行。恢复器会核对原 SHA-256 清单，并从原包恢复运行证据。每层使用一个新的空仓外目录。

```sh
dest=$(mktemp -d) || exit 1
python3 docs/course-archive/L01/restore.py v030 "$dest"
```

[v030 原验收说明](v030/README.md#复核)记录的是归档前同级目录布局。当前布局按上方命令恢复。[历史归档索引](../../course-archive/L01/README.md)列出各层的原路径、归档位置、固定提交和恢复命令。

使用归档后恢复的证据，在原构建提交、仓库路径、运行目录和工具环境下执行 `/workspace/work/env/bin/python -B scripts/course.py report --root /workspace/work/runs --run mar39`，返回 S8 Completed、preview delivery，33 份任务报告均通过校验。仓外恢复可直接核对内容，严格 CLI 回放仍需原环境。
