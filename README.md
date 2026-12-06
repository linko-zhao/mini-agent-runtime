# Mini Agent Runtime · Greenfield

一个面向 Go 后端工程师的 Agent Runtime 架构工程学习项目。目标是理解 Agent 系统的工程问题、运行机制、设计取舍与故障边界，并从零构建一套可渐进演进、可验证的 Runtime。

## 当前状态：R0 工程已启动

历史代码和课件已归档。R0 实现一个离线闭环：User → Model → 固定只读 Tool → Model → Final Response。R0–R7 按阶段验收并固定完整 SHA，课程使用对应已验收基线。

| 项目 | 状态 |
| --- | --- |
| Project A · Runtime Architecture V2 | R0 已通过 Gate A，工程基线已固定 |
| Project B · Learning System V2 | L01 v1.0 已人工首发 |
| 新课程 | [课程入口](docs/course-v2/index.html) · [单元清单](docs/course-v2/manifest.json) |
| 个人学习实践 | 后续独立分支或工作区，从新基线开始 |
| 原课程自动化 | 基线记录为暂停，本轮不触发、不恢复 |

## 设计文档

| 文档 | 作用 |
| --- | --- |
| [01 · Historical Architecture Audit](docs/refactoring/01-Current-Architecture-Audit.md) | 旧 Day34 工程历史审计，仅记录过去的事实和风险 |
| [02 · Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md) | 新 Runtime 目标、职责、状态、契约、分阶段设计 |
| [03 · Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) | 新知识地图、学习路径、课件形态、交互实验与验收 |
| [ADR 决策索引](docs/architecture/adr/README.md) | 四项已确认的 R0 设计决定及未来决策点 |
| [R0 详细规格](docs/architecture/stages/R0.md) | 最小调用链、契约、边界、测试/课程与任务拆解 |
| [04 · Greenfield Implementation Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) | 从零实施顺序、前置条件、安全与教学门禁 |

[规划入口](docs/refactoring/README.md) · [AI 协作规范](AGENTS.md) · [视觉与交互规范](DESIGN.md) · [教学规范](TEACHING-GUIDE.md) · [L01 样板](docs/samples/l01/index.html)

## 学习 L01

下载或克隆仓库后，打开 `docs/course-v2/index.html`。如果浏览器限制本地文件访问，从仓库根目录启动仅供本机访问的服务，再打开下方地址：

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/course-v2
```

[在本机打开课程](http://127.0.0.1:8765/) · [Gate B 与首发记录](docs/course-v2/R0-Gate-B.md)

## 运行 R0

使用 Go 1.27.4，从仓库根目录运行：

```sh
GOTOOLCHAIN=local go run ./cmd/runtime 'Agent 安全规范要求什么？'
```

输出：

```text
安全规范要求：发布前必须由人工审核；工具建议不是执行授权。
```

`cmd/runtime` 是 CLI，`internal` 包含中立协议、脚本模型、只读文档与 Driver，`integration` 覆盖闭环和 CLI。运行与测试仅使用 Go 标准库。

## 归档

| 备份 | 范围 |
| --- | --- |
| [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04) | 原 Day01–34 课件、所有原始资源、学习者及参考代码 |
| [archive/pre-greenfield-reset-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04) | 第一次 main 清理后的完整代码和原规划文档 |

固定历史 SHA 分别为 e3feaadaa0d013dc5e2785ab384a87a526ff6c8e 与 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。历史材料仅用于回顾，不作为新实现的代码、接口、教材结构或发布进度依据。

## 启动与验收

[R0-T0 确认记录](docs/architecture/stages/R0-T0.md) 载明设计确认和工程启动授权。本地验证结果见 [R0 验收记录](docs/architecture/stages/R0-Acceptance.md)。阶段标签、正式课件与自动化需要各自的授权。
