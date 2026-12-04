# 重构规划 · V2

## 状态

2026-12-04：用户已认可两项目规划方向，并授权将旧课程完整归档、清理 main 和整理文件结构。**本次没有正式开始工程实施或新课程制作；旧自动化仍暂停。**

| 规划项目 | 状态 | 下一阶段（需独立授权） |
| --- | --- | --- |
| 当前架构审计 | 完成 | 固定工具链下补齐 race 基线 |
| Project A · Runtime Architecture V2 | 规划方向已确认，未实施 | A00–A02，确认 ADR、基线与具体实施任务 |
| Project B · Learning System V2 | Greenfield 规划方向已确认，未实施 | 对应架构基线验收后设计教学样板 |
| 自动化 | 暂停 | 联合恢复门禁、学习者确认及明确授权 |

## 文档阅读顺序

1. [01 — Current Architecture Audit](01-Current-Architecture-Audit.md)：实际源码与测试事实。
2. [02 — Runtime Architecture V2 Plan](02-Runtime-Architecture-V2-Plan.md)：架构目标和演进方案。
3. [03 — Learning System V2 Plan](03-Learning-System-V2-Plan.md)：新的知识体系、教学设计与迁移。
4. [04 — Refactoring Roadmap](04-Refactoring-Roadmap.md)：实施任务、依赖关系、验收及风险。

四份文件为审计及设计原文，文内关于「待审查」「未写入仓库」等描述对应编写时点。此入口记录本次批准后归档与入库状态。实际源代码仍是审计基线，不能将目标设计认定为实现；之后的具体 ADR、代码实施和样板验收仍须按路线推进。

## 历史归档

- 分支：[archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)
- 固定提交：[e3feaadaa0d013dc5e2785ab384a87a526ff6c8e](https://github.com/linko-zhao/mini-agent-runtime/tree/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e)
- 历史发布 Day01–34，包含正式页面、旧 V2 样板、所有练习代码附件、旧导航与生命周期画布。新课程不得以旧课件作为设计依据。

保留 [界面规范](../../DESIGN.md) 的视觉与控件原则，新课件形式仍以独立新方案和后续样板审查为准。当前 [AI 协作边界](../../AGENTS.md) 禁止自动开始工程实施。
