# Mini Agent Runtime · Greenfield

一个面向 Go 后端工程师的 Agent Runtime 架构工程学习项目。目标是理解 Agent 系统的工程问题、运行机制、设计取舍与故障边界，并从零构建一套可渐进演进、可验证的 Runtime。

## 当前状态：设计基线

**历史代码和课件均已归档，main 不含 Go 源码、Go 模块或正式课程。** 先独立设计整套课程和 Runtime 架构，再按实际能力阶段开发与验收。本次未开始新的工程实施。

| 项目 | 状态 |
| --- | --- |
| Project A · Runtime Architecture V2 | 目标设计与演进方案，未实现 |
| Project B · Learning System V2 | 独立知识体系与教学设计，未发布 |
| 新课程 | 0 个正式单元，计划由 L01 开始 |
| 个人学习实践 | 后续独立分支或工作区，从新基线开始 |
| 原课程自动化 | 暂停，未经授权不得恢复 |

## 设计文档

| 文档 | 作用 |
| --- | --- |
| [01 · Historical Architecture Audit](docs/refactoring/01-Current-Architecture-Audit.md) | 旧 Day34 工程历史审计，仅记录过去的事实和风险 |
| [02 · Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md) | 新 Runtime 目标、职责、状态、契约、分阶段设计 |
| [03 · Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) | 新知识地图、学习路径、课件形态、交互实验与验收 |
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
    └── refactoring/
        ├── README.md
        ├── 01-Current-Architecture-Audit.md
        ├── 02-Runtime-Architecture-V2-Plan.md
        ├── 03-Learning-System-V2-Plan.md
        └── 04-Refactoring-Roadmap.md
~~~

未来经批准才新增一个根 Go module、cmd/internal/integration，以及新架构规范和独立课件目录。main 只维护一个 canonical Runtime，不重建旧 examples，也不把个人学习实现并列放在主分支。目录随实际能力增加，不预建空包。

## 归档

| 备份 | 范围 |
| --- | --- |
| [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04) | 原 Day01–34 课件、所有原始资源、学习者及参考代码 |
| [archive/pre-greenfield-reset-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04) | 第一次 main 清理后的完整代码和原规划文档 |

固定历史 SHA 分别为 e3feaadaa0d013dc5e2785ab384a87a526ff6c8e 与 63ae49f8d2ad2ea8ad74bfae35f6630ad496d972。历史材料仅用于回顾，不作为新实现的代码、接口、教材结构或发布进度依据。
