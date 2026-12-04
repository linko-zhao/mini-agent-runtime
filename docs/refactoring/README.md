# Greenfield 设计入口

2026-12-04：用户选择完全从零开始。旧代码、旧课件、旧模块与第一次迁移型计划均已完整归档，main 只保留设计文件，未开始新的实现。

| 设计 | 当前状态 |
| --- | --- |
| 01 历史审计 | 保留历史事实与风险证据，不是新代码依据 |
| 02 Runtime 架构 | Greenfield 目标与 R0–R7 演进计划 |
| 03 课程体系 | 独立知识地图和候选学习单元，L01 起始 |
| 04 实施路线 | 从空代码基线构建，不迁移旧实现 |
| 自动化 | 原任务保持暂停，不开启新任务 |

## 阅读顺序

1. [01 · Historical Architecture Audit](01-Current-Architecture-Audit.md)（归档前的审计记录）
2. [02 · Runtime Architecture V2 Plan](02-Runtime-Architecture-V2-Plan.md)
3. [03 · Learning System V2 Plan](03-Learning-System-V2-Plan.md)
4. [04 · Greenfield Implementation Roadmap](04-Refactoring-Roadmap.md)

01 保留审计原文及其当时的源码/执行证明。02–04 已从旧实现迁移方案更新为全新构建方案。未来新代码使用单一标准 Runtime、独立个人实践工作区、阶段 SHA/tag；旧接口、旧代码/测试、旧模板和旧课时不能成为新设计约束。

## 归档与阶段边界

- [旧课程及全部代码](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)（e3feaadaa0d013dc5e2785ab384a87a526ff6c8e）
- [第一次清理及原迁移规划](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/pre-greenfield-reset-2026-12-04)（63ae49f8d2ad2ea8ad74bfae35f6630ad496d972）

新代码 0 个 Go 文件，新课件 0 个正式单元。根 [DESIGN.md](../../DESIGN.md) 保留视觉规范；[AGENTS.md](../../AGENTS.md) 明确工程与课程的工作边界。下一步为用户独立授权后确认 A00–A02，而非自动创建代码。
