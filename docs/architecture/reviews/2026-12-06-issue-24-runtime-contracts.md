# Issue #24 · Runtime 核心契约蓝图设计审查记录

日期：2026-12-06｜类型：设计审查，不是阶段 Gate A/B｜Issue：[#24](https://github.com/linko-zhao/mini-agent-runtime/issues/24)

## 审查基线与范围

| 项目 | 事实 |
| --- | --- |
| 开工 main | `827bcf263a7dd33a4b236263eecf982d3054a08f`，包含 Issue #21 的目标架构与审查修正 |
| 初次设计提交 | `a8e49e253fe854076e20984d20252077eea64e9d`；双轴审查后的修正以后续提交追加，不改写历史 |
| R0 Gate A 基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| R0 源码一致性 | 开工时 `go.mod`、`cmd`、`internal`、`integration` 相对 R0 Gate A 基线无差异 |
| 设计文件 | [Runtime Architecture V2 Plan](../../refactoring/02-Runtime-Architecture-V2-Plan.md) §4–7，阶段决策点见 §8.2 |
| 本次范围 | 核心类型关系、模块输入/输出、错误/Unknown、控制权、依赖注入、预算、并发与事实所有权 |
| 非范围 | Go 源码、R1–R7 实现、完整结构体/占位接口、Provider/MCP/Store 选型、课件、标签、发布和调度 |

## 验收覆盖矩阵

| Issue #24 验收项 | 设计位置 | 审查结论 |
| --- | --- | --- |
| 类型关系图覆盖指定模块，区分实现与候选 | Plan §4.1–4.2 | R0 图链接实际 Message/Call/Model/Driver/Result/document.Read；目标图覆盖 Tool、RunState、Lifecycle、Context/Memory、Scheduler，并明确候选状态 |
| 正常、失败、取消、暂停/恢复的控制权；建议、I/O、接纳、外部事实分离 | Plan §5.1–6.2 | 控制权矩阵逐场景列出转移、I/O、接纳和禁止行为；只有 Driver 接纳控制事实，Unknown 不伪造外部结果 |
| 模块 I/O、错误/Unknown、扩展 Seam、DI、预算、并发所有权；未决决策点 | Plan §4.3–4.4、§5.3–7、§8.2 | 八类模块有输入/输出/错误/所有权/扩展约束；DI、预算、并发独立列出；接口和选型按 R1a–R7 决策 |
| ADR-001–004、R0 实际代码、目标设计与 Gap | Plan §3.4、§4.1、§9；本文对照 | R0 固定基线不变；候选能力均标阶段，不冒充已有 API；未出现需要新 ADR 的决策冲突 |

## ADR 与 R0 实际契约对照

| 项目 | R0 实际事实 | 目标蓝图及 Gap | 结论 |
| --- | --- | --- | --- |
| ADR-001 / Driver | [`Driver.Run`](../../../internal/runtime/driver.go) 是唯一 loop 和主 Generate 调用点，私有 history/计数为局部事实 | R2 才物化 RunState；Resume/Scheduler/Recovery 复用同一 Driver；当前没有显式 State/Store | 一致，无第二执行核心或在线事实源 |
| ADR-002 / Model、Message、Call | [`model.go`](../../../internal/model/model.go) 已定义中立 Request/Response/Message/Call；[`Scripted`](../../../internal/model/scripted.go) 不访问 Tool | R1b Provider Adapter 翻译 wire，不渗透历史；候选 Usage/批调用等字段尚未冻结 | 一致，无厂商 DTO 或第二消息协议 |
| ADR-003 / 依赖与类型粒度 | 根 module、stdlib-only；只有具体 document.Read，没有通用 Tool Interface | R1a/R1b/R4 等按真实调用者引入 Registry、MCP、Store 和依赖；本章不创建占位接口 | 一致，未新增 Go 依赖或选型 |
| ADR-004 / canonical 基线 | R0 Gate A SHA 和现有源码保持不动；L01 使用固定 R0 SHA | 后续从已验收 main 增量演进，个人实践与归档隔离；候选图不是新分支实现 | 一致，无平行 Runtime 或基线移动 |
| Tool / 外部事实 | 固定进程内只读读取；错误即 terminal，无写效果 | R1a 引入 PreparedBatch/Outcome；R1b 区分 MCP 结果；R4b 才处理持久 intent/receipt/Unknown 恢复 | Gap 已标阶段，不把 R0 只读语义外推为写恢复能力 |
| Lifecycle / Context / Memory / Scheduler | 均不存在；R0 只有同步 Run、完整 history、字节/次数/时间预算和 context 取消 | R3/R4、R5a/R5b、R6 分别引入；等待、恢复、摘要、长期数据和排队均非当前 API | Gap 明确，未虚构现有类型 |
| 错误与并发 | typed terminal error 保留原因和实际 attempts；独立并发 Run 已有 race 证据 | R1+ 增加 Outcome/Unknown；R4c stale owner；R6 bounded workers/稳定归并 | 当前事实与候选约束分离 |

本设计没有改变 Accepted 决策，不新增 ADR。具体接口字段、State/Event schema、Store、Provider、MCP transport/SDK、预算单位和 Scheduler 资源参数仍按 [Plan §8.2](../../refactoring/02-Runtime-Architecture-V2-Plan.md) 在对应阶段决策。

## 后续依赖

1. [Issue #25](https://github.com/linko-zhao/mini-agent-runtime/issues/25)：统一工程状态与每日增量治理；本蓝图不替代其授权规则。
2. [Issue #26](https://github.com/linko-zhao/mini-agent-runtime/issues/26)：在 #21/#24/#25 后审查现有 Go 骨架；没有真实需求不得创建本蓝图中的候选包。
3. [Issue #23](https://github.com/linko-zhao/mini-agent-runtime/issues/23)：R1–R7 长期增量跟踪；每个实现增量仍需独立 stage spec、ADR、授权和真实 Gate A 证据。
4. 最近的工程前置为 R1a：多 Tool/Call 形态、Registry/Executor、整批预检、Outcome/Unknown 与预算契约必须先细化，不能在 R0 直接落地成熟 RunState/Store。

## 改动文件

- `docs/refactoring/02-Runtime-Architecture-V2-Plan.md`
- `docs/architecture/reviews/2026-12-06-issue-24-runtime-contracts.md`

## 双轴审查与修正

固定点为开工 SHA `827bcf263a7dd33a4b236263eecf982d3054a08f`，审查初次设计提交 `a8e49e253fe854076e20984d20252077eea64e9d`。

| 轴 | 发现 | 修正 |
| --- | --- | --- |
| Standards | R0 校验顺序和 R1 授权混写；R1a 提前使用 R2 CallKey/attempt；R3/R4 恢复混写；Memory maintenance 指向 Reader | CallID/name/args 在读取前校验，拆出 R1 整批授权；CallKey/attempt 标为 R2+；拆分 R3/R4a/R4b/c；Memory Reader/Store/maintenance 分离 |
| Spec | R0 Driver 输入与候选 principal/config 混写；R0 ID 校验顺序错误；恢复阶段混写；已核验模型响应缺少接纳转移；验证命令和 SHA 不完整 | R0 与 R2+ Driver 分行；修正读取顺序；拆分恢复；模型 final/proposal 分别进入 Completed/ToolsPending 且不重新 Generate；记录完整检查命令和提交 SHA |

两轴均未发现 scope creep；Standards 将 R1a 提前使用 R2 词汇同时标为 Speculative Generality 判断项，已随阶段修正消除，不另计新问题。

## 验证与未验证项

| 检查 | 真实结果 |
| --- | --- |
| R0 源码基线比较 | `git diff --exit-code 78be98ad43752c007767bf1e66d4d8bd3e09ab59 HEAD -- go.mod cmd internal integration` 退出 0，开工时实现路径与验收基线一致 |
| Whitespace | `git diff --check 827bcf263a7dd33a4b236263eecf982d3054a08f` 退出 0 |
| 文档静态检查 | 下列 `python3` here-doc 实际执行；初次检出本记录 3 个源码相对链接错误，修正后及审查修正后均退出 0 |
| Go 全量测试 | 本 Issue 无 Go 改动，未重复启动；同一工作区在 Issue #24 开工前已实测 `GOTOOLCHAIN=local go test -count=1 ./...` 因本机 Go 1.25.14 低于 `go.mod` 的 ≥1.27.0 而在编译前退出 1。本次不宣称新的回归证据 |

```sh
python3 - <<'PY'
from pathlib import Path
import re
files = [Path('docs/refactoring/02-Runtime-Architecture-V2-Plan.md'), Path('docs/architecture/reviews/2026-12-06-issue-24-runtime-contracts.md')]
for path in files:
    text = path.read_text()
    for match in re.finditer(r'(?<!!)\[[^]]+\]\(([^)]+)\)', text):
        target = match.group(1).split()[0].strip('<>')
        if target.startswith(('http://', 'https://', '#')):
            continue
        target = target.split('#', 1)[0]
        assert not target or (path.parent / target).resolve().exists(), f'{path}: missing link {target}'
    lines = text.splitlines()
    in_mermaid = False
    for n, line in enumerate(lines):
        if line == '~~~mermaid':
            assert '**图状态：' in '\n'.join(lines[max(0, n-3):n]), f'{path}:{n+1}: unlabelled diagram'
            in_mermaid = True
        elif line == '~~~' and in_mermaid:
            in_mermaid = False
    assert not in_mermaid, f'{path}: unclosed Mermaid diagram'
    table = []
    for n, line in enumerate(lines + ['']):
        if line.startswith('|'):
            table.append((n + 1, line.count('|')))
        elif table:
            assert len({count for _, count in table}) == 1, f'{path}:{table[0][0]}: inconsistent table'
            table = []
plan = files[0].read_text()
for term in ['Driver', 'Model', 'Message', 'Call', 'Tool', 'RunState', 'Lifecycle', 'ContextEngine', 'Memory', 'Scheduler', '依赖注入', '预算所有权', '并发与所有权']:
    assert term in plan, f'missing coverage: {term}'
for correction in ['Run(ctx,input string)', 'R2+ 才增加 CallKey/attempt', 'Tool 返回后检查 ctx/error/result bytes/UTF-8', '审批恢复', '稳定检查点恢复', '外部效果恢复与接管', 'RecoveryRequired --> Completed: verified model final accepted', '不重新调用 Generate', 'Reader --> Mem', 'Maint --> Mem', 'R1 停止同批，R2 才进入 RecoveryRequired', 'R3 进程丢失仍不可恢复']:
    assert correction in plan, f'missing review correction: {correction}'
print('contract documentation and review-correction checks passed')
PY
```

Mermaid 仅检查状态标注与 fence，未用特定渲染器渲染。R1–R7 类型均为候选设计，未编译、未运行；真实 Provider/MCP/Store、持久恢复和多 worker 并发没有实现证据。本次只有文档变化，既有 R0 Gate A 证据保持原样。

最终提交完整 SHA 在 Issue #24 完成回复中记录。
