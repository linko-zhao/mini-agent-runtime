# MAR L02 · 同一份规范读两遍，正文归哪次申请？

从 [content.md](content.md) 开始。先读随身讲义，在纸上按五次运行分别记录申请和结果，再展开 HTML 中的参考答案或翻到 Markdown 末章。Markdown 原文直接显示答案。图解使用正文内的 Mermaid 代码，无需另找图片。

[model.go](model.go)、[driver.go](driver.go)、[protocol.go](protocol.go) 和 [runtime_test.go](runtime_test.go) 为原件。正文的“可选的源码核验”标明它们在 R0 工程中的路径。四个文件可离线对照，运行集成测试需要完整的 R0 工程及 Go 1.27.0。

[render.json](render.json) 配置源码预览和答案折叠。若已安装 Learning Toolkit 1.1.0 候选（内置 LDS 0.3.0）及其图解构建依赖，可在本目录执行以下命令，输出到未占用的路径。

```sh
learning-toolkit build content.md --mode single --resource-root . --render render.json -o ../MAR-L02.html
```

冻结归档 `a1c60526623a13828f449edc265090ca66732eca`。正文和四份附件保持冻结字节，阅读成品无需安装构建工具。

## 消息运行工作台

[work.js](work.js) 中的五段路径由 [work.css](work.css) 配色及排版，render.json 按「盖住末章，独立推演 / 五次运行」绑定。源码和脚本均来自本包，构建时请只使用可信副本。无脚本时照正文空表逐题推演，再手动展开末章。

选择场景，预测最终历史，提交后逐步观察每一份请求、计数和已接纳历史。每 3.5 秒播放一步，切到后台时暂停，减少动效模式仅手动推进。退回只回看同次推演的教学快照，复位清除当前预测，换案从新输入重新开始。

下列内容含答案。浏览器展示根据固定工程推导的检查点，不运行 Go，不代表实测耗时或真实模型。参照 78be98ad 的 driver.go 以及 runtime_test.go，未覆盖取消、并发或任意输入。P 与 T 以相同的 c1 回指。

| 场景 | 测试行 | 模型/工具 | 结束历史 | 结果 |
|---|---|---|---|---|
| R0-X01A | 52–100 actual | 2/1 | U P T F | 安全规范终答 |
| R0-X01B | 101–111 | 1/0 | U F | direct answer |
| R0-X02 | 176–186 | 2/1 | U P T | ErrProtocol |
| R0-X04 | 220–266 next request 少一字节 | 1/1 | U | ErrBudget |
| R0-X05 | 350–388 tool error | 1/1 | U | ErrToolFailure |
