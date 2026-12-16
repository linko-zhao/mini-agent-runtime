# L01 标题栏工程审查与开发回归

先读[初审原文](engineering/review.md)与[复查原文](recheck/review.md)。本包仅记录 MAR 工程开发期间的验证，不能作为正式 S7、视觉签核或发布依据。所有行号从 1 开始。

## 三项 P2 整改

初审冻结点为 `b5adc7a4e21a9037dc8be793c43f4c78855532aa`。初审在离线页[注入异常](engineering/edge.mjs)，三项变异均得到 `visible: true` 和 `error: null`。这些结果说明检测存在漏报。初审未在 Builder 生成页发现这些异常。整改提交为 `88b6b0a12ac001232892900ee68b34c090b0158c`。

| 变异 | [初审漏报](engineering/edge.log) | [整改后拒绝](fix/browser.log) | [独立复查拒绝](recheck/browser.log) |
|---|---|---|---|
| 删除 MAR 品牌 | 第 1 行 | 第 2 行 | 第 2 行 |
| 课名字色透明 | 第 12 行 | 第 30 行 | 第 30 行 |
| 运行时复制页首内层 | 第 23 行 | 第 62 行 | 第 62 行 |

初审取起始状态，新增回归覆盖滚动时出现副本的情况。初审另有错误标题和隐藏元素两个对照组。整改后的两份浏览器日志各含 10 项拒绝记录。[正常页探测](fix/positive.log)在 320×900、320×406、1536×864 三组视口分别记录顶部、中段和末尾。[领域测试](fix/python.log)通过 9 项。[静态校验](fix/static.log)与 [smoke 摘要](smoke/summary)内容相同，不能据此认定整改后重新采集了整套浏览器数据。

## 开发记录

- **Builder**　[初始失败](builder/before.log)显示缺少页首。[回归](builder/tests.log)通过 13 项。[探测](builder/probe.log)比较正常与长标题、开关 JS 和三组视口。[重复构建](builder/digest)的两份 HTML 与两轮工程审查的 L01 页面 SHA-256 均为 `faa1450a250a9457da5c97c6c9af930ff66dbd685900796fcad8206efa900e67`。
- **浏览器开发测试**　[原有负例](smoke/negative.log)与 [test.log](smoke/test.log)、[初审展示日志](engineering/presentation.log)内容相同。保留[浏览器关闭中断](smoke/full.log)和[解析器缺少 title 的失败](smoke/folds.log)，另见[折叠图复跑](smoke/folds2.log)与[最终开发采样摘要哈希](smoke/final.log)。
- **证据校验**　[运行记录不全](gate/full.log)与[滚动样本不足](gate/real.log)均触发拒绝。[分项检查](gate/final-partial.log)列出 8 组滚动视口。[完整开发记录校验](gate/complete.log)通过 430 行，其中 95 行为页首样本。这里的 final 是开发目录名，采样发生在三项整改前。
- **初审**　[37 项测试](engineering/unit.log)、[20 组导航探测](engineering/probe.log)、[折叠图](engineering/folds.log)与上述负例对应初审报告。脚本仅供核对方法，原工作路径和环境依赖未改写。
- **复查**　[37 项测试](recheck/unit.log)与浏览器负例分开记录。导航探测先后出现 [Promise 被回收](recheck/nav.log)和[夹具图片数量断言失败](recheck/nav2.log)。见[最终探测脚本](recheck/run.mjs)、[第三次运行](recheck/nav3.log)、[56 帧滚动数据](recheck/scroll.json)与[折叠图校验](recheck/fold.log)。

## 文件核对

在本目录运行 `sha256sum -c SHA256SUMS` 可检查包内文件。[开发采样清单](smoke/final/browser.json)引用的截图、原临时 HTML、浏览器与缓存均未随包收录。开发 JSONL 仅做无损压缩，运行 `gzip -dc smoke/final/browser.jsonl.gz | sha256sum` 后与 [RAW.sha256](RAW.sha256) 对照即可。其余日志和审查报告按原字节保存。各子目录内的 digest、digests、sha256 记录当时的输入或产物，不能用来校验本包。
