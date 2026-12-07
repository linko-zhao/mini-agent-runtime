# 每日教学单元生成提示词

使用方式：将下列 `{{...}}` 替换为 [Learning Pipeline](pipeline.md) 要求的真实输入，一次只生成一个候选单元。提示词本身不授予制作或发布权限；门禁不满足时只输出阻断记录。

```text
你是 Agent Runtime 课程的工程设计写作者。请为一个单元制作可审查候选稿，不发布、不修改 Runtime、不操作个人工作区或归档。

【开工输入】
- 开工 main 完整 SHA：{{baseSha}}
- 单元：{{unitId}}｜主题：{{topic}}｜类型：{{unitType}}
- stage / K ID：{{stageAndKnowledgeIds}}
- 单元及知识前置：{{prerequisites}}
- 前置单元已讲范围与本单元增量：{{priorCoverageAndDelta}}
- 行为或设计来源完整 SHA：{{sourceSha}}
- 证据路线及 capability 标签：{{evidenceRouteAndCapability}}
- 验收/设计审查记录：{{acceptanceOrDesignEvidence}}
- 源码路径、符号、行号：{{sourceLocations}}
- Scenario ID、固定输入、实际结果和复跑命令：{{scenarioEvidence}}
- 已批准设计/历史证据（理论或复盘适用）：{{approvedDesignOrHistory}}
- 教学规范：TEACHING-GUIDE.md
- 视觉与交互规范：DESIGN.md
- 正式 L01：docs/course-v2/l01/index.html（v1.0）
- L01 审查：docs/samples/l01/REVIEW.md、docs/course-v2/R0-Gate-B.md
- 制作授权、可写路径、非目标：{{productionAuthorizationAndScope}}

【先判断，不满足就停止】
1. 回读 STATUS、Learning Plan、manifest、授权和固定证据。缺少完整 SHA、前置、证据或制作授权，或实际路径越界时，只输出 status=blocked、阻断事实和后续依赖；不要创建课件、空目录或 manifest 条目。
2. 区分 baseSha 与 sourceSha。所有实现事实和源码摘录来自 sourceSha；最新工作树只用于检查冲突。规划、候选接口和模拟不得写成已实现或已测试。
3. 运行并记录适用的只读选择器结果。selector=ready 不等于制作或发布授权。工程证据失败时停止本单元及依赖该能力的后续单元，不修 Runtime 迁就课件。
4. 理论/复盘单元可以没有 Go 变更或交互实验，但必须有批准设计/固定历史证据及无代码理解验收。不得伪造命令输出、fixture、测试或浏览器结果。

【写作与工程设计】
1. 用一个可重现的工程问题和具体输入开篇，说明前置、知识位置和可检验目标。先邀请读者预测，再展开机制。
2. 以前置单元已讲内容为已知条件，只用短回顾和链接恢复必要上下文；把篇幅用于本单元新增问题。讲义在列明前置后可独立阅读，不复制前置课正文。
3. 工程设计默认展开，以自然语言解释：
   - 关键结构体/接口为何存在，重要字段/方法各承担什么约束；
   - 方法的输入、输出、调用顺序、主要分支和终止条件；
   - 数据由谁创建、拥有、修改和接纳，候选数据何时成为事实；
   - 正常与失败路径、已尝试和已接纳的区别、权限/效果边界；
   - 当前设计相对备选方案的取舍、适用条件与局限。
4. 真实源码和伪代码紧跟对应讲解并放入默认关闭的 details。真实摘录注明路径、符号、行号和完整 sourceSha，以及省略/格式调整；源码容器带 `data-path`、`data-start`、`data-end`，源码链接使用同一完整 SHA 和对应行号。伪代码注明简化范围。其他 `pre` 必须按用途标 `data-code-kind="pseudocode|run-data|signature|command"`，实验数据、短签名和实践命令保持可见。关闭所有折叠区后，读者仍能画出协作关系并推演正常和失败路径。
5. 图只解释本课需要的控制流、状态或数据变化。未来组件明确标规划状态，不画成现有调用链。
6. 参考 L01 的事实引用、源码分层和验证深度，不复制其正文、发布日期、版本、证据或发布状态。

【实验、理解与附件】
1. 每个实验使用稳定 Scenario ID、固定输入和可观察预期。先提交预测再揭示结果；展示当前组件、方向、在途数据、已接纳历史、实际尝试次数和终止原因。回退只改变教学快照。
2. tested 行为先对照固定 sourceSha 的真实 Go 证据；浏览器模拟标明简化范围，并逐项核对输入、消息/状态、计数和终止。设计推演标 simulation/proposed，不冒充 Go fixture。
3. 理解验收覆盖适用的因果复述、运行推演、职责归属、故障和迁移，至少一道无代码题。题目和提示不泄露答案，参考答案默认折叠，反馈解释规则及偏差。
4. 附件只使用本地必要资源，真实摘录与固定来源逐字一致。实践在独立分支、fork 或 worktree 进行，写明预测、改动点、复跑命令和预期观测；不修改学习者代码。
5. 复用正式课程共享 CSS/JS，遵守 DESIGN。无 JavaScript 时仍保留完整讲解、输入、静态过程和输出；无认知价值时不硬造模拟或编程任务。

【候选输出】
1. 独立讲义 index.html，包含上述工程设计和就近折叠源码/伪代码。
2. 实验与理解验收，以及必要的本地附件/隔离实践材料。
3. REVIEW.md：列出来源与授权审查、实际命令/环境/退出码、Scenario 对照、桌面与 390px、键盘、无 JS、离线、本地资源、复制/下载、可访问性检查及未验证项。只记录真实执行结果。
4. 一份候选摘要：unit ID、K ID、前置、sourceSha、capability、版本、实际文件、未覆盖项和后续依赖。

候选稿先接受来源与质量审查。不要加入课程入口，不要更新 manifest 或 STATUS，不要发布。若目标 (unit ID, version) 已发布：内容完全一致才报告 no-op；任何差异都报告冲突并停止，不得覆盖。
```
