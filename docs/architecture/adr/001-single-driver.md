# ADR-001 · 唯一 Runtime 执行核心

日期：2026-12-04｜状态：Accepted｜适用：R0–R7

确认：2026-12-05（北京时间），由当前 Codex 对话用户确认。见 [R0-T0 确认记录](../stages/R0-T0.md)。

## 问题
如何让模型、工具、审批、恢复和调度同在一条可解释控制路径，避免教学版本和实际 Runtime 各自调度？

## 备选
- 每阶段/场景各自 Agent loop：实验快但事实与机制割裂。
- 立即设计完整状态机/graph：可扩展但 R0 没有恢复问题，负担重。
- **单一同步 Driver 渐进演进**：R0/R1 用函数控制流和私有运行事实，R2 原位转显式 reducer；选此项。

## 决定和边界
CLI/Host 组装并调用同一 Driver；每 Run 一个写者、一个主 Model.Generate 调用点。Model/Tool 不推进状态，外部 I/O 与事实接纳分离，R0 不需要显式 RunState、revision、attempt ledger、通用 hooks。R2 reducer 纯转换；以后 resume、scheduler 调同一核心，auxiliary summarizer 独立标明，不是主 loop。观察只读投影，不作为第二事实源。

## 代价与验证
早期代码会按真实问题重构；不提前承诺接口稳定。R0 AST/import 审查+集成验证只有一个 production Generate 入口且真实工具同环；后期按 stage gate 验 reducer/ownership。若新增工作流场景确需另一控制模型，先提出 ADR，不能绕开核心。用户确认项：接受单核心和 R2 再物化状态。
