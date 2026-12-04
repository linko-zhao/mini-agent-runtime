# Mini Agent Runtime

使用 Go 学习并实现 Agent Runtime 的工程项目，面向具备后端与分布式系统基础的学习者。目标是从最小模型—工具循环逐步演进到具有统一执行主链路、明确状态所有权、可靠生命周期和上下文管理的 Runtime。

## 当前阶段：重构规划已确认，工程实施尚未开始

- 现有 Go 代码停留在 Day34 累计参考基线。它包含实际的基础 Agent Loop 及若干尚未接入主链路的状态、恢复、审批、Context 和 Memory 教学实现。
- 已确认 Runtime Architecture V2 与 Learning System V2 的方向；当前仅完成仓库整理、历史归档与规划文档入库。
- 原每日课程自动化保持暂停。不得依据历史课件、旧 56 天日序或经过的自然日继续生成内容。
- 新课件将在对应 Runtime 架构基线通过验收后独立设计及制作。

## 重构设计

| 文档 | 内容 |
| --- | --- |
| [01 · Current Architecture Audit](docs/refactoring/01-Current-Architecture-Audit.md) | 当前源码审计、调用链、割裂问题、测试基线 |
| [02 · Runtime Architecture V2 Plan](docs/refactoring/02-Runtime-Architecture-V2-Plan.md) | 单一 Driver、RunState、模块设计、演进与迁移 |
| [03 · Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) | Greenfield 知识体系、学习单元、实验与验收 |
| [04 · Refactoring Roadmap](docs/refactoring/04-Refactoring-Roadmap.md) | 项目 A/B 实施顺序、任务依赖、门禁和恢复条件 |

[规划入口与当前状态](docs/refactoring/README.md) · [AI 协作规范](AGENTS.md) · [界面设计规范](DESIGN.md)

上述四份文档保留 2026-12-04 审计与方案原文；执行状态以本 README、规划入口及 AGENTS.md 为准。方案中的目标架构不是已实现功能。

## 仓库结构

~~~text
.
├── cmd/                         # 学习者实现的可执行入口
├── internal/                    # 学习者累计实现，保留原样
├── examples/
│   ├── cmd/                     # 参考实现的可执行入口
│   ├── internal/                # 累计参考实现：尚待 Runtime V2 重构
│   ├── integration/             # 当前集成测试和验证说明
│   ├── README.md                # 参考基线说明
│   └── CONTRACTS.md             # 当前实现的行为契约
├── docs/
│   └── refactoring/             # 已确认的重构规划与状态入口
├── AGENTS.md                     # 当前 AI 工作边界和规范优先级
├── DESIGN.md                     # 保留的视觉与交互设计规范
├── go.mod
├── go.sum
└── README.md
~~~

根目录 cmd/internal 与 examples 是两套有意分离的学习者实现、参考实现，不混用 Go 类型，也不单独创建 Module。当前不因目录整理改动任何 Go 源码、测试或依赖。

## 快速验证当前参考基线

环境要求 Go 1.22.2 或更高版本。以下命令从仓库根执行：

~~~sh
go test ./examples/...
go run ./examples/cmd/demo
go run ./examples/cmd/knowledge
go run ./examples/cmd/access
go run ./examples/cmd/mcp
go run ./examples/cmd/mcpagent
go run ./examples/cmd/state
~~~

累计参考示例为离线脚本模型和内存 MCP 对端，不需要 API Key。观察状态的示例不提供可靠跨进程恢复；独立 runstate、Context、Memory 包未全部接入 Agent Loop。完整边界以 [源码审计](docs/refactoring/01-Current-Architecture-Audit.md) 和 [现有契约](examples/CONTRACTS.md) 为准。

~~~sh
go test ./...
go test -race ./examples/...
go test ./examples/integration -run TestWeek02EndToEndMatrix -v
~~~

全仓库普通测试包含学习者代码；竞态检查需要平台支持 race detector 及 C 工具链。测试结果不代表真实 LLM、生产 MCP 传输或持久恢复已验证。

## 学习者代码入口

根 cmd/demo 可使用 Mock 模型运行；真实模型需要使用者自行配置 API Key、完整 Chat Completions endpoint 与模型名称。当前阶段不修改其实现。

~~~sh
OPENAI_API_KEY= go run ./cmd/demo
# 如需接入真实模型，在自己的环境中配置：
# OPENAI_API_KEY、OPENAI_BASE_URL、OPENAI_MODEL
~~~

其他根 cmd 入口仍包括 knowledge、access、mcp 和 mcpagent。

## 历史课程

清理前的完整 main 已归档在 [archive/legacy-course-day34-2026-12-04](https://github.com/linko-zhao/mini-agent-runtime/tree/archive/legacy-course-day34-2026-12-04)，固定提交 [e3feaadaa0d013dc5e2785ab384a87a526ff6c8e](https://github.com/linko-zhao/mini-agent-runtime/tree/e3feaadaa0d013dc5e2785ab384a87a526ff6c8e)。

历史正式课程 Day01–34、旧首页、教学画布、代码附件、设计资源、验证记录及原任务规范均完整保留在归档分支；main 不再承载旧课程。历史发布进度不是新课程发布进度，也不是学习者掌握进度。后续新课程按重构规划进行桥接与理解验收，不自动重置学习进度。
