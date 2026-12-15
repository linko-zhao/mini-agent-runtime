# L01 · LDS v0.2.0 资源升级与回滚

## 发布来源

从 [v0.2.0 正式 Release](https://github.com/linko-zhao/learning-design-system/releases/tag/v0.2.0) 的固定下载地址取得下列三件资产。GitHub [Release 元数据](https://api.github.com/repos/linko-zhao/learning-design-system/releases/tags/v0.2.0) 显示发布时间为 2026-12-15 06:57:01 UTC，`draft=false`、`prerelease=false`。三个文件的实测 SHA-256 分别匹配 API 的资产摘要。Release 正文确认沿用验收归档，包内 CHANGELOG、版本说明和[集成契约](https://github.com/linko-zhao/learning-design-system/blob/v0.2.0/docs/integration.md) 保留候选措辞。

| 资产 | SHA-256 |
| --- | --- |
| [旧版 v0.1.0](https://github.com/linko-zhao/learning-design-system/releases/tag/v0.1.0) ZIP | `3e724e782c93faa0575ed8d1bdb22e01ad6c8f836cc9193019b22f1c4977923a` |
| 旧版 vendor-lock.json | `cf39e6d08bfb314e5a81b6af633939b943a8ff6185f548c4015424e124c89e40` |
| learning-design-system-0.2.0.zip | `54d36bc54af4c9c6b14a74d0bb7c7c8fd549b9b81a822049ca931079f67f5a12` |
| learning-design-system-0.2.0.zip.sha256 | `3321fed6d9cb99101fc8fd4efad7c9b9285e05a8b94ba2ed5bb54a80e58e473a` |
| learning-design-system-0.2.0.vendor-lock.json | `3bdfe43fc9eb19cfed6ac5f87feb607f1c1bad7ea4720c0a5456ea09eced64c6` |
| 两版共用 verify-vendor.mjs | `62a162bb3c4f3a4e35f155a133ddbf47924db09894656d76c049677ff13c0faf` |

## 隔离检查与接入

在仓外 `/workspace/work/lds` 核对 ZIP 与指定摘要，运行 `sha256sum -c learning-design-system-0.2.0.zip.sha256` 和 `unzip -tq learning-design-system-0.2.0.zip` 均通过。使用仓内校验器验证发布锁和 ZIP 后解包到空的 preview 目录。确认包内 Agent Runtime 参考页各内嵌一次页壳、插图与工作台脚本，三份脚本均通过 Node.js v24.22.3 的 `node --check`。此处仅检查资源，L01 实际页面验收另计。

仓内成对切换原始 ZIP 与原样更名的 vendor-lock.json。包内校验器与仓内逐字节相同。运行以下命令通过，将 ZIP 换为仓外同名的 512 字节截断副本则以 SHA-256 mismatch 退出 1。

```sh
v=scripts/course_render/vendor
node "$v/verify-vendor.mjs" "$v/vendor-lock.json" "$v/learning-design-system-0.2.0.zip"
```

构建器从校验通过的 ZIP 直接读取资源。新版页壳自行解析中文片段，移除旧版字符串替换。普通插图采用 `lds-figure-media`，先内嵌 controls.css 再内嵌 figure.css，并加载一次 figure.js。域内附件继续使用原数据 URL 校验和编码规则。无需调整 resources.py 或放宽离线权限。

## 回滚演练

旧基线为 `65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1`。从该提交在仓外恢复 ZIP、锁、校验器、构建器、模板和原候选，旧版校验通过。用锁定 Python 依赖执行下列步骤，预览 SHA-256 为 `c81e9064420790195cdb7a8b87846e6f2105d69ade6ca676dfe83f95ccf24aba`，与历史 L01.html 相同。

```sh
base=65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1
tmp=$(mktemp -d)
git archive "$base" scripts docs/course-v2/l01-candidate | tar -xC "$tmp"
v="$tmp/scripts/course_render/vendor"
node "$v/verify-vendor.mjs" "$v/vendor-lock.json" "$v/learning-design-system-0.1.0.zip"
GIT_DIR="$(git rev-parse --absolute-git-dir)" GIT_WORK_TREE="$PWD" \
  python "$tmp/scripts/build-course-preview.py" \
  --source "$tmp/docs/course-v2/l01-candidate/content.md" --output "$tmp/old.html"
sha256sum "$tmp/old.html" docs/acceptance/L01/L01.html
```

实际回退时同步撤回新版资源、模板及放大脚本入口，恢复旧版中文片段适配。在独立目录重建目标候选并复验目录、插图、工作台和附件。上述演练只证明旧基线可复现，历史验收页保持原样。
