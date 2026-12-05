# ADR-004 · 阶段源码基线与实践隔离

日期：2026-12-04｜状态：Accepted｜适用：R0–R7 及课程

确认：2026-12-05（北京时间），由当前 Codex 对话用户确认。见 [R0-T0 确认记录](../stages/R0-T0.md)。

## 问题
课程需在后续源码演进中仍能复现，个人实践不能被发布或标准实现覆盖。

## 备选
每天复制独立 Runtime（严重重复）；长期每阶段一分支（维护/合并分叉）；**一套 main Runtime + 不可变 SHA/tag**（选择）。

## 决定
每个 stage 或验收子里程碑使用同一 main 延伸的新源码，Gate A 后记录完整 SHA、工具链、依赖、测试/fixture、能力缺口和真实结果；经授权创建 runtime-v2-r0、runtime-v2-r4a 等不可变 tag，永不移动，R4/R5 完整标签需全部子里程碑。课件 manifest 固定完整 SHA，引用实际符号；后续开发不改旧已验收基线。修正错误用新 commit/新版本和证据，不移动 tag。学习者从阶段 SHA 建独立学习分支/fork/worktree、独立 fixture/Test，原工作区不允许自动化读写个人代码；main 不建第二 Runtime。归档分支保持原状，不从中取新实现。阶段工程和课程发布独立授权、基于最新 main 安全合并；无法合并先重新审查，不强推。

## 代价与验证
需维护 SHA/证据/manifest 一致；复现从 tag checkout 与固定 Go 工具链执行验收。检查 tag 指向正确 SHA、后续 main 无第二核心、课程 source SHA 可解析、个人实践未触及；不改归档。若需要发布修订版，设计新 tag 与 manifest 版本策略；不能覆盖旧事实。用户确认项：阶段标签、个人 worktree/branch 隔离及滚动交付。
