# MAR L02 · 同一份规范读两遍，正文归哪次申请？

从 [content.md](content.md) 开始。先读随身讲义，在纸上按五次运行分别记录申请和结果，再展开 HTML 中的参考答案或翻到 Markdown 末章。Markdown 原文直接显示答案。图解使用正文内的 Mermaid 代码，无需另找图片。

[model.go](model.go)、[driver.go](driver.go)、[protocol.go](protocol.go) 和 [runtime_test.go](runtime_test.go) 为原件。正文的“可选的源码核验”标明它们在 R0 工程中的路径。四个文件可离线对照，运行集成测试需要完整的 R0 工程及 Go 1.27.0。

[render.json](render.json) 配置源码预览和答案折叠。若已安装 Learning Toolkit 1.1.0 候选（内置 LDS 0.3.0）及其图解构建依赖，可在本目录执行以下命令，输出到未占用的路径。

```sh
learning-toolkit build content.md --mode single --resource-root . --render render.json -o ../MAR-L02.html
```

冻结归档 `a1c60526623a13828f449edc265090ca66732eca`。正文和四份附件保持冻结字节，阅读成品无需安装构建工具。
