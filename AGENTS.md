# Mini Agent Runtime · AI 协作入口

本项目以 Go 自研 Runtime 学习 Agent 架构。根 `internal/`、`cmd/` 是学习者成果，未经明确授权不可自动修改；`examples/` 是独立累计参考，共用根 go.mod，禁止跨包混用类型。

## 课程生成必读与优先级

1. 先 fetch 并核对 main 完整 SHA、实际正式课件、[版本索引](docs/learning/lesson-index.json)、首页和任务日序；不能从学习者实现推断发布进度。
2. [课程路线](docs/learning/agent-runtime-56-day-schedule.md) 决定日序/主题和发布门禁；[教学指南](docs/learning/teaching-guide.md) 决定解释深度与质量；[每日标准](docs/learning/daily-lesson-standard.md) 决定六章节和交付；[知识地图](docs/learning/knowledge-map.md) 决定概念命名、依赖及事实标签；[正式设计系统](DESIGN.md) 与 [模板](docs/learning/page-template.html) 决定页面；[复盘规范](docs/learning/progress-review.md) 决定三种独立进度。读取前一日与相关章、[示例 README](examples/README.md)、[工程契约](examples/CONTRACTS.md)、有关 examples 源码和 [练习说明](docs/learning/exercises/README.md)、manifest。
3. 工程事实以该日固定附件、对应版本契约及实际源码/测试为准（冲突时标出先后版本；不得为页面改接口）。教学目标不覆盖代码事实；页面不是修改契约的授权。生成者发现冲突必须定位、修正职责所在文档并记录原因，不能叠加规则。
4. [生成流程及待启用任务提示词](docs/learning/automation-v2.md) 定义逐阶段审查。**Day 15/29 历史 V2 样板已获确认；现有定时任务的提示词、时间、日序尚未迁移。** 任务获授权切换前仍依原提示词及 V1 基线（`af94e6cb8f47a3c1b84f75c7b2f0c309bd1b124a` 中的 schedule、daily-lesson-standard、STYLE、page-template），不自动切换 V2。历史迁移和未来正式发布按[版本与门禁规则](docs/learning/release-readiness.md)执行，启用时不重置序号。
5. 经既有自动发布授权，只在当日范围内更新 docs/learning（课件、附件和必要索引）、examples（仅必要增量及契约）、docs/architecture（有真实增量时）、根 index.html。除非用户另外授权，不修改根 learner 代码、依赖或无关文档。每周复盘不强制新增代码。
6. 先写讲义并审查，再做图解/实验/练习；实际执行验证并记录失败。提交前检查 diff，保护历史页、学习者实现和并发修改；严禁强推。发布不受学习者编码/知识掌握进度阻塞。
