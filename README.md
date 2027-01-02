# Mini Agent Runtime · Greenfield

一个面向 Go 后端工程师的 Agent Runtime 架构工程学习项目。目标是理解 Agent 系统的工程问题、运行机制、设计取舍与故障边界，并从零构建一套可渐进演进、可验证的 Runtime。

## 当前状态

当前工程能力、阶段详细设计、课程发布、标签和自动化授权统一见 **[STATUS.md](STATUS.md)**。README 只提供运行与学习入口，不另维护状态副本。

下载仓库后在本地打开[个人学习目录](index.html)，可离线阅读 L01、L02。L03 起新课使用 `lessons/<lesson-id>/lesson.html`。

[L01 首课冻结基线](docs/acceptance/L01/README.md)提供离线预览、验收证据与历史恢复入口。

MAR 维护 Runtime 事实、知识路线、Markdown 写作与专业复核、教学领域规范和正式发布清单。当前课件生产只需要仓库内工具，不以 Learning Toolkit 为前置；共享表现层及未来工具链接入仍按 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链) 独立授权。

## 设计文档

| 文档 | 作用 |
| --- | --- |
| [01 · Historical Architecture Audit](docs/refactoring/01-Current-Architecture-Audit.md) | 旧 Day34 工程历史审计，仅记录过去的事实和风险 |
| [02 · Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md) | 新 Runtime 目标、职责、状态、契约、分阶段设计 |
| [03 · Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) | 新知识地图、学习路径、课件形态、交互实验与验收 |
| [Daily Engineering Pipeline](docs/architecture/engineering/pipeline.md) | 工程选题、授权、实现验证与固定 SHA 证据交接 |
| [单课生产契约](docs/production/README.md) · [新会话指令](docs/production/prompts.md#新会话一句话入口) | 选课、双审、整改、交付和恢复的执行规范，[主控与本地 CLI](docs/production/controller.md) |
| [MAR 领域规则](docs/production/domain.md) | 知识与工程证据、教学门禁、离线预览和发布核对 |
| [ADR 决策索引](docs/architecture/adr/README.md) | 四项已确认的 R0 设计决定及未来决策点 |
| [R0 详细规格](docs/architecture/stages/R0.md) | 最小调用链、契约、边界、测试/课程与任务拆解 |
| [04 · Greenfield Implementation Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) | 每日增量交付、独立授权、工程/教学门禁、自动化与冲突暂停 |

[规划入口](docs/refactoring/README.md) · [AI 协作规范](AGENTS.md) · [现有视觉与交互基线](DESIGN.md) · [教学规范](TEACHING-GUIDE.md) · [旧课件归档](docs/course-archive/index.html)

## 学习新课程

新一轮从 L01 开始。打开 `docs/course-v2/index.html` 查看当前入口，或从仓库根目录启动仅供本机访问的服务，同时浏览新课程与归档：

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs
```

[在本机打开新课程](http://127.0.0.1:8765/course-v2/) · [打开旧课件归档](http://127.0.0.1:8765/course-archive/) · [当前发布清单](docs/course-v2/manifest.json)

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
| [新一轮前课件归档](docs/course-archive/index.html) | 旧正式 L01、L02 候选、教学样板、旧入口/manifest、资源、审阅与外部隔离验证索引 |
| [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04) | 原 Day01–34 课件、所有原始资源、学习者及参考代码 |
| [archive/pre-greenfield-reset-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04) | 第一次 main 清理后的完整代码和原规划文档 |

固定历史 SHA 分别为 e3feaadaa0d013dc5e2785ab384a87a526ff6c8e 与 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。历史材料仅用于回顾，不作为新实现的代码、接口、教材结构或发布进度依据。

## 启动与验收

[R0-T0 确认记录](docs/architecture/stages/R0-T0.md) 载明设计确认和工程启动授权。本地验证结果见 [R0 验收记录](docs/architecture/stages/R0-Acceptance.md)。阶段标签、正式课件与自动化需要各自的授权。
