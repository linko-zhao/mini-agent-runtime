# L01 · LDS 0.2.0 工程独审材料

[工程证据包](./engineering.zip) 收录三轮工程独审原件、失败样本与试修观察。各轮均以 `65c97cb0345a5c7ffcfa3bbe91b83470afacb9e1` 为变更基线。本文只索引工程验证，不能替代正式 S7 双席验收、Verified 或发布授权。

| 受审提交 | 包内原文 | 查证入口 |
| --- | --- | --- |
| `6de8d682755b026d9749fa4f762b7df10155c749` | `engineering/review.md` | 折叠图计数 P1。对照 `gate.log` 与 `scroll.json`，162 帧各记录 3 张，收件端只认初始可见的 1 张。 |
| `6061b4fc17c88174cd92e2e9aa4a471296cd79f7` | `recheck/review.md` | 折叠图复测见 `results`，七宽度滚动见 `clean`、各宽度 JSON 与 `receipt`。200% 缩放端点 P1 见 `zoom/browser.jsonl`、`half/browser.jsonl`，后者注入小数像素间距。 |
| `9450ea05be726216fc1fc23237a8c881001f596c` | `finalcheck/review.md` | 工程复审通过。`tests.log` 含 L01 测试，`smoke/browser.jsonl` 与 `receipt.log` 是合成页实跑和缺项拒收记录。`half.json`、`half.log` 记录 200% 下 174 帧到达 2072.5 CSS px。 |

## 整改与对照

- `figures/` 保存历史 L01 页面两图的截图和取样脚本。文件名中的数字为视口宽度，`right` 前缀记录向右滚动后的区域。原始矢量图可从基线的 `docs/course-v2/l01-candidate/{history,run}.svg` 提取。`redraw/` 保存重绘脚本、图解草案、SVG、两档容器截图与检查日志。两份 SVG 与首审提交逐字节一致。文案以受审提交为准。
- `scrollneg-current.log` 记录目录横移和普通图越界两个拒绝样本及工作台场景数。`engfix/` 保留折叠夹具、放大层归焦及滚动的试修过程，含失败。重点看 `full2.log` 的 2073 与 2072.5 差异，及 `full4.log` 的试跑结果。`zoomfix/` 含原生缩放、负例和复跑，`negative.log` 对应目的地与目录偏移两项拒绝。试验脚本可能含中间修改，未给每次试跑推定提交。
- `engineering/synth/` 是专用折叠夹具，构建页 SHA-256 为 `a91eb3437fd30ef47dbec297adf92000282f10909e95800dcf93dec8301435ec`。L01 候选页为 `7d90a444af9e8d1222d182da5a24be9d797dab5606c340a0e41a3dfbf7fc75d5`。可按各轮日志中构建命令再生。浏览器记录按首行 inputs 区分输入。包内选存浏览器数据与专项截图，未打包生成页、全部截图、缓存和运行环境，不能直接作为完整收件目录。

## LDS 来源

[正式发布 v0.2.0](https://github.com/linko-zhao/learning-design-system/releases/tag/v0.2.0) 的 API 元数据节选见 `lds/release-summary.json`。三件下载物的摘要均与 API 记录相符。发布 ZIP 的 SHA-256 为 `54d36bc54af4c9c6b14a74d0bb7c7c8fd549b9b81a822049ca931079f67f5a12`。已核对引入提交 `8130c0b75424b3777fd7fbe2c571e95796dd3fad` 和末审提交的 `scripts/course_render/vendor/` 下 ZIP 与锁文件，均与下载件逐字节一致。包内只保留原始校验文件和锁文件，发布 ZIP 取自上述提交。

## 离线核对

在本索引所在目录执行以下命令，使用空目录解包。原件保留采集机路径，查阅时以包根替代 `/workspace/work/`，以对应提交的仓库根替代 `/workspace/mini-agent-runtime/`。复现时在单独副本中调整路径和浏览器环境变量，避免改写原始日志。

```sh
echo 'd5e952dc179a96a9d3211f5f2dfa4e12769b7b3207038d90a6288aa65946039b  engineering.zip' | sha256sum -c -
unzip -q engineering.zip -d evidence
(cd evidence && sha256sum -c SHA256SUMS)
```
