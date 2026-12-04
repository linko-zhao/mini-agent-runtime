# Agent Runtime 统一知识地图 · V2

[概念图（SVG）](assets/v2/knowledge-map.svg) · [既有交互式生命周期画布](../architecture/index.html)（基于 examples 的离线教学模拟，而非真实 Go 调用）。

概念地图覆盖 56 天目标架构，统一 ID/名称；**不是源码调用图**。箭头只表示逻辑数据或控制依赖。实际源码位置由对应日的契约确认。按当前课件基线 Day34 区分：已有教学参考（不等于生产或 learner 能力）、部分基础、规划。样板应以其历史日边界解读，不能把 Day34 能力提前视为已接线。

一次请求由宿主提交，Agent Loop 管理轮次；Context Management（29 起可选宿主构建）生成模型输入，Model Adapter 转换 Message Protocol，模型响应可能请求工具；Tool Registry 提供描述/查找，Tool Executor 校验/授权/执行，MCP 是远端工具适配通道。结果关联回历史，下一轮继续。Run State 记录阶段与待处理数据；Checkpoint 保存选定边界；Recovery 判断下一合法动作而非无条件重试；Human-in-the-loop 控制工具开始门禁。Memory 为未来输入提供有来源的数据，不是 Run 历史。Scheduler/Concurrency/Isolation 管理多个执行单元及资源；Tracing/Evaluation 观察而非控制状态；Deployment/Reliability 是跨层生产化问题。

| ID / 模块 | 职责、生命周期与依赖 | 学习日 / 后续演进 | Day34 教学事实与目标差距 |
| --- | --- | --- | --- |
| loop · Agent Loop | 接请求、模型/工具交替、控制轮次；依赖 protocol、model、executor | 01、04、07、09、14 → 15–28 | agent.Run / RunWithState 有同步闭环；独立 runstate 宿主未自动替换它 |
| model · Model Adapter | 请求前编码消息与工具描述、返回规范化 | 02–03 → 29–31 | Mock、非流式 Chat Completions；不证明真实 Provider 通用性 |
| protocol · Message Protocol | user/assistant/tool 角色、调用 ID、结果关联，跨模型与执行器 | 01–03、09 → 15、29 | model.Message/ToolCall；教学规则比完整 Provider 协议窄 |
| registry · Tool Registry | 工具说明/名称、装配查找 → executor | 03、08、11 → 13 | Registry、Meta/Invoke、旧 Tool 适配；可见性不等于授权 |
| executor · Tool Executor | 执行前整批验证和授权、I/O、回填、受控失败 | 09–11、14 → 22–28、38 | 顺序执行、只读重试；无任意副作用 exactly-once |
| mcp · MCP | 工具发现/远端调用，依赖 executor、registry | 12–14 → 50 | 内存 JSON-RPC 教学子集；真实传输/认证仍需验证 |
| state · Run State | 控制阶段、Step、Pending、Messages，纯转换与逐 Run 所有者 | 15–16 → 17–28 | runstate.New/Advance/Run 与独立观测 RunWithState，不能混用状态 |
| checkpoint · Checkpoint | 快照与版本化保存边界；依赖 state | 17–18、21、25 → 51 | 候选、内存 Store/CAS、编码暂停快照；非生产持久存储 |
| recovery · Recovery | 判读恢复位置、确认外部执行、重放/竞争边界 | 19–21、26–28 → 52–53 | 判读/决策/宿主组合已有；不承诺自动恢复或幂等外部事务 |
| hitl · Human-in-the-loop | 工具执行前暂停、决定绑定、批准后继续 | 22–25、28 → 52、54 | Gate、审批与宿主；非通用鉴权或生产审批服务 |
| context · Context Management | 每次模型调用之前由可信宿主构建独立视图；依赖 protocol/state | 29–31、35 → 40 | Builder、Window、Compressor 可显式使用，非自动接线、非 token 精算 |
| memory · Memory | 跨输入保存/读取有来源摘要；供 context 选择，不改 state | 32–35 → 51 | Store/Recall 内存、精确键/来源；条件替换与失效（按完整 Entry 比较）；无长期检索、生产权限/TTL/防 ABA |
| scheduler · Scheduler | 接收与选择可运行任务，管理预算/背压 | 36–37、41–42（前置 state/recovery） | 第6周规划，不能从现有同步 Loop 推断具备队列 |
| concurrency · Concurrency | 并发单位、结果归并、隔离所有权 | 06、16、27 → 38–42 | 有局部锁/副本基础；多 Run 调度并发模型待研究 |
| isolation · Isolation | 租户、资源和取消边界 | 11、16 → 40–42、54 | 工具授权/所有权基础；非进程级隔离 |
| tracing · Tracing | 事件、跨轮次观测和关联 | 05–06 → 43–45 | 同步 EventSink；非完整分布式 trace |
| evaluation · Evaluation | 以数据和断言分析行为/回归 | 07、14、21、28 → 46–49 | 行为测试基础；非模型效果评估平台 |
| deployment · Deployment | 装配、生命周期、外部存储、服务运行 | 07、14、28 → 50–52 | 离线 demo/host；无生产多实例部署证明 |
| reliability · Reliability | 超时、恢复、故障隔离与端到端保证 | 04、10、19–28 → 53–56 | 合作取消、选择性重试、故障矩阵；非跨系统原子或 exactly-once |

更新规则：新课仍使用固定 ID，不另造同义词；若新增概念或改变依赖，说明理由并同步 SVG 与本表。从 canonical SVG 原样复制快照（仅节点 class 添加 focus/related），保持同一 viewBox，在课件中以焦点/关联标记高亮；不要求绘制全图实际调用边。需要看实际代码链时打开既有生命周期画布，选择对应阶段和夹具。当前 Day15 强调 state、loop、executor、protocol 及未来 checkpoint/recovery；Day29 强调 context、protocol、state、model 与未来 memory。
