# Mini Agent Runtime · Greenfield

一个面向 Go 后端工程师的 Agent Runtime 架构工程学习项目。目标是理解 Agent 系统的工程问题、运行机制、设计取舍与故障边界，并从零构建一套可渐进演进、可验证的 Runtime。

## 当前状态：设计收敛，等待 R0 启动批准

**历史代码和课件均已归档，main 不含 Go 源码、Go 模块或正式课程。** 目标架构已设计，采用 R0–R7 阶段滚动交付：每阶段通过真实验收、固定 SHA 后才制作对应课程；下一阶段可与当前阶段学习并行。R0 的最小闭环为 User → Model → 固定只读 Tool → Model → Final Response；不要求 R0–R5 全部完成才开课。本次未启动工程。

| 项目 | 状态 |
| --- | --- |
| Project A · Runtime Architecture V2 | 目标架构与 R0 规格已收敛，未实现 |
| Project B · Learning System V2 | 弹性知识体系与 L01 样板规格，未发布 |
| 新课程 | 0 个正式单元，计划由 L01 开始 |
| 个人学习实践 | 后续独立分支或工作区，从新基线开始 |
| 原课程自动化 | 基线记录为暂停，本轮不触发、不恢复 |

## 设计文档

| 文档 | 作用 |
| --- | --- |
| [01 · Historical Architecture Audit](docs/refactoring/01-Current-Architecture-Audit.md) | 旧 Day34 工程历史审计，仅记录过去的事实和风险 |
| [02 · Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md) | 新 Runtime 目标、职责、状态、契约、分阶段设计 |
| [03 · Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) | 新知识地图、学习路径、课件形态、交互实验与验收 |
| [ADR 决策索引](docs/architecture/adr/README.md) | 四项 R0 启动前提案及未来决策点 |
| [R0 详细规格](docs/architecture/stages/R0.md) | 最小调用链、契约、边界、测试/课程与任务拆解 |
| [04 · Greenfield Implementation Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) | 从零实施顺序、前置条件、安全与教学门禁 |

[规划入口](docs/refactoring/README.md) · [AI 协作规范](AGENTS.md) · [视觉与交互规范](DESIGN.md)

## 当前目录

~~~text
.
├── AGENTS.md
├── DESIGN.md
├── README.md
├── .gitignore
└── docs/
    ├── architecture/
    │   ├── adr/              # 规范及四项启动提案
    │   └── stages/R0.md      # 仅 R0 详细实施规格
    └── refactoring/
        ├── README.md
        ├── 01-Current-Architecture-Audit.md
        ├── 02-Runtime-Architecture-V2-Plan.md
        ├── 03-Learning-System-V2-Plan.md
        └── 04-Refactoring-Roadmap.md
~~~

R0 工程批准后才新增一个根 Go module、cmd/internal/integration；课程目录待样板制作授权，其他阶段规范按需增加。main 只维护一个 canonical Runtime，不重建旧 examples，也不把个人学习实现并列放在主分支。目录随实际能力增加，不预建空包。

## 归档

| 备份 | 范围 |
| --- | --- |
| [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04) | 原 Day01–34 课件、所有原始资源、学习者及参考代码 |
| [archive/pre-greenfield-reset-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04) | 第一次 main 清理后的完整代码和原规划文档 |

固定历史 SHA 分别为 e3feaadaa0d013dc5e2785ab384a87a526ff6c8e 与 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。历史材料仅用于回顾，不作为新实现的代码、接口、教材结构或发布进度依据。

## 下一步

确认 [ADR-001–004](docs/architecture/adr/README.md)、[R0 规格与任务拆解](docs/architecture/stages/R0.md) 并明确授权启动 R0 后才实施。没有创建 module、源码、CI、课件、tag 或 Issue；旧自动化保持暂停（基线记录），联合验收及独立授权后才能恢复。
