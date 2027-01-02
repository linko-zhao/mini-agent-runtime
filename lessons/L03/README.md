# L03 · 唯一 Driver 与控制权：谁来问第二次？

下载 [离线课件](lesson.html)，用浏览器打开。也可以从 [Markdown 正文](_source/content.md) 阅读，正文末尾包含答案。

沿用 L02 的申请与结果配对。先画出直接终答和读文档再回答两条路径，分别数模型调用点和运行次数。最后用三道题检查自己能否识别宿主越权。选 E0 纸笔推演，因为目标是独立画出控制权边界，页面无需运行模型。

[四份 Go 原件](_source/src/) 供对照，来自 [MAR 487bddae](https://github.com/linko-zhao/mini-agent-runtime/tree/487bddae80d915c8862c150d65da889b36a5ca50)，不是一个独立 Go 包。在该版本完整仓库根目录使用 Go 1.27.0 复核：

```sh
go test ./integration -run 'TestR0ProductionArchitecture|TestR0X01' -count=1 -v
```

个人学习候选。增强配置见 [render.json](_source/render.json)。
