# Issue #25 · 工程状态与每日增量治理审查记录

日期：2026-12-06｜类型：治理设计审查，不是阶段 Gate A/B｜Issue：[#25](https://github.com/linko-zhao/mini-agent-runtime/issues/25)

## 审查基线与范围

| 项目 | 事实 |
| --- | --- |
| 开工 main | `3c3f4a947ac23d4b853212243f86479152c81c31`，包含 Issue #21/#24 及各自审查修正 |
| 初次治理提交 | `3f9178c597d7c9804cc35a182b78100055ccd615`；双轴审查后的修正以后续提交追加，不改写历史 |
| R0 Gate A 基线 | `78be98ad43752c007767bf1e66d4d8bd3e09ab59` |
| L01 | v1.0 已人工发布并通过其单元教学检查，[历史首发记录](../../course-archive/main-2026-12-14/course-v2/R0-Gate-B.md)；不据此宣称 R0 全阶段 Gate B |
| 阶段标签 | 开工时 `git tag --list 'runtime-v2-*'` 无输出；未创建或移动标签 |
| 本次范围 | 当前状态单一入口、每日增量交付、工程/教学权限、Gate A/B、自动化与冲突暂停 |
| 非范围 | Go/CI 实现、课件页面或 manifest、标签、发布、个人工作区、旧调度操作 |

## 验收覆盖矩阵

| Issue #25 验收项 | 交付位置 | 审查结论 |
| --- | --- | --- |
| R0/L01 当前事实、R1–R7 规划/详细设计/实现区分、固定 SHA；历史记录不改写 | [STATUS](../../../STATUS.md)、README、AGENTS、ADR/规划入口 | STATUS 分列 Design baseline、详细设计、Gate A、Gate B 和前置；R0/L01 链接固定证据；历史启动/验收文档未改 |
| 整体框架→每日研究/设计/实现/验证/课件；允许无代码单元；保留阶段 Gate A/B | [Roadmap §2–4](../../refactoring/04-Refactoring-Roadmap.md)、[Learning Plan §4/10](../../refactoring/03-Learning-System-V2-Plan.md)、[Teaching Guide](../../../TEACHING-GUIDE.md) | 日增量和阶段门禁分开；理论/复盘可使用批准设计/历史证据，不能冒充 tested 实现 |
| 工程/教学权限、可写路径、独立授权、失败暂停/冲突、个人隔离、发布边界 | [Roadmap §4–6](../../refactoring/04-Refactoring-Roadmap.md)、[AGENTS](../../../AGENTS.md) | 各工作流有授权路径和禁止事项；失败不提升状态，冲突暂停，发布/标签/个人工作区独立 |
| 批准前自动化不写 Runtime、不触发旧调度；规范入口互链且不冲突 | Roadmap §5–6、STATUS、Learning Plan §10 | 自动化默认无 Runtime/个人/Issue 权限；未声称实时查询调度；STATUS 为当前状态唯一汇总入口 |

## 单一事实与历史边界

- `STATUS.md` 只汇总当前状态，并链接固定 SHA 的源码/验收证据；它不以文字覆盖真实代码。
- `02` 管目标架构和候选契约，`03` 管知识与学习路线，`04` 管流程和权限，ADR 管决策，increment/stage spec 管获批范围，Gate A/B/首发/设计审查记录管历史证据。
- R0-T0、R0-Acceptance、R0-Gate-B 及 Issue #21/#24 审查记录保持历史时点；本次仅修正规范入口中的过时“当前状态”。
- R1–R7 的 Design baseline 不等于详细设计批准；日增量通过不等于阶段 Accepted，单元发布不等于阶段 Gate B。

## 后续依赖

1. [Issue #26](https://github.com/linko-zhao/mini-agent-runtime/issues/26) 使用本治理基线审查现有 Go 骨架；实际 Go 改动仍需明确授权，已有骨架足够则不做无益重构。
2. [Issue #23](https://github.com/linko-zhao/mini-agent-runtime/issues/23) 继续跟踪 R1–R7；最近的 R1a 必须先有增量/stage spec、必要 ADR、独立实施授权和真实验证。
3. 后续任何能力、课程或授权状态变化须在同一提交更新 STATUS 并链接证据；本 Issue 不授权发布、标签或自动化。

## 改动文件

- `STATUS.md`（新增）
- `README.md`
- `AGENTS.md`
- `TEACHING-GUIDE.md`
- `docs/architecture/adr/README.md`
- `docs/refactoring/README.md`
- `docs/refactoring/02-Runtime-Architecture-V2-Plan.md`
- `docs/refactoring/03-Learning-System-V2-Plan.md`
- `docs/refactoring/04-Refactoring-Roadmap.md`
- `docs/architecture/reviews/2026-12-06-issue-25-governance.md`（本记录）

## 双轴审查与修正

固定点为开工 SHA `3c3f4a947ac23d4b853212243f86479152c81c31`，审查初次治理提交 `3f9178c597d7c9804cc35a182b78100055ccd615`。

| 轴 | 发现 | 修正 |
| --- | --- | --- |
| Standards | 单元发布与阶段 Gate B 混同；设计/发布缺少 STATUS 写权限；自动化可把个人/归档当授权路径；日增量证据未对齐 ADR-004；无代码分支无后续循环；当前状态重复 | 分列 Published 与 Gate B(stage)；补 STATUS 路径；个人/归档永久禁止；日增量定义为固定 SHA 的验收子里程碑；补无代码/单元循环；移除重复状态 |
| Spec | 阶段 Gate B 未要求全部单元；个人工作区隔离冲突；发布缺少 STATUS；设计推演仍强制 Go fixture；设计证据未固定 SHA；交付 SHA 待记录 | Gate B 图同时依赖 Gate A 和全部单元；保护个人路径；发布写 STATUS；tested 与设计推演分流；#21/#24 链接固定版本和审查；记录初次及最终提交 SHA |

两轴均未发现 Go、课件或自动化 scope creep。审查后规则保持阶段 Gate A/B、个人/归档隔离和单一 STATUS 来源。

## 验证与未验证项

| 检查 | 真实结果 |
| --- | --- |
| R0 实现范围 | 下列 `git diff --exit-code … -- go.mod cmd internal integration` 退出 0；当前工作树未改 Go/CI |
| Whitespace | `git diff --check` 初次检出 Learning Plan 一处 trailing whitespace，修正后退出 0 |
| 文档与范围 | 下列 `python3` here-doc 初次检出 ADR/审查记录相对链接错误，修正后退出 0；覆盖 10 个文件、越界路径、链接、表格、图状态、过时状态和治理规则 |
| 标签 | `git tag --list 'runtime-v2-*'` 无输出；未创建或移动 |
| Go/浏览器/调度 | 未运行；本 Issue 无 Go、课件页面或外部调度改动。本机 Go 1.25.14 已确认低于 `go.mod` 的 ≥1.27.0，不宣称新回归或实时调度证据 |

实际执行命令：

```sh
git diff --check
git diff --exit-code 78be98ad43752c007767bf1e66d4d8bd3e09ab59 -- go.mod cmd internal integration
python3 - <<'PY'
from pathlib import Path
import re, subprocess
files = [Path(p) for p in ['STATUS.md', 'README.md', 'AGENTS.md', 'TEACHING-GUIDE.md', 'docs/architecture/adr/README.md', 'docs/refactoring/README.md', 'docs/refactoring/02-Runtime-Architecture-V2-Plan.md', 'docs/refactoring/03-Learning-System-V2-Plan.md', 'docs/refactoring/04-Refactoring-Roadmap.md', 'docs/architecture/reviews/2026-12-06-issue-25-governance.md']]
allowed = {str(p) for p in files}
changed = {line[3:] for line in subprocess.check_output(['git', 'status', '--porcelain'], text=True).splitlines()}
assert changed <= allowed, f'out-of-scope changes: {sorted(changed - allowed)}'
for path in files:
    text = path.read_text()
    for match in re.finditer(r'(?<!!)\[[^]]+\]\(([^)]+)\)', text):
        target = match.group(1).split()[0].strip('<>')
        if target.startswith(('http://', 'https://', '#')):
            continue
        target = target.split('#', 1)[0]
        assert not target or (path.parent / target).resolve().exists(), f'{path}: missing link {target}'
    table = []
    for n, line in enumerate(text.splitlines() + ['']):
        if line.startswith('|'):
            table.append((n + 1, line.count('|')))
        elif table:
            assert len({count for _, count in table}) == 1, f'{path}:{table[0][0]}: inconsistent table'
            table = []
for name in ['docs/refactoring/02-Runtime-Architecture-V2-Plan.md', 'docs/refactoring/04-Refactoring-Roadmap.md']:
    lines = Path(name).read_text().splitlines()
    for n, line in enumerate(lines):
        if line == '~~~mermaid':
            assert '**图状态：' in '\n'.join(lines[max(0, n-3):n]), f'{name}:{n+1}: unlabelled diagram'
all_text = '\n'.join(p.read_text() for p in files[:-1])
for stale in ['等待 R0 启动授权', '新课程 0 单元、Go 源文件 0', '工程启动待独立授权', 'R0 工程已启动', '当前任务保持暂停', '所有阶段现为 planned']:
    assert stale not in all_text, f'stale current status: {stale}'
status = Path('STATUS.md').read_text()
for required in ['R0 Gate A', 'L01 v1.0 Published', 'Detailed design approved', 'Gate B(stage)', '未单独验收', 'blob/827bcf263a7dd33a4b236263eecf982d3054a08f', 'blob/3c3f4a947ac23d4b853212243f86479152c81c31', 'R1a', 'R1b', 'R2', 'R3', 'R4a', 'R4b', 'R4c', 'R5a', 'R5b', 'R6', 'R7']:
    assert required in status, f'missing STATUS coverage: {required}'
roadmap = Path('docs/refactoring/04-Refactoring-Roadmap.md').read_text()
for required in ['研究/设计', '理论/复盘单元', '日增量工程验收', '验收子里程碑', 'Gate A(stage)', 'Gate B(stage)', '全部计划单元证据', 'T --> I', 'U --> I', '可写路径', '个人学习实践', '个人分支/工作区和归档始终禁止操作', '实际批准前', '冲突']:
    assert required in roadmap, f'missing governance rule: {required}'
learning = Path('docs/refactoring/03-Learning-System-V2-Plan.md').read_text()
assert '宣称 tested 行为的实验' in learning and '明确没有 Go fixture' in learning
assert 'R0 已完成 Gate A，L01 已发布' not in Path('AGENTS.md').read_text()
print(f'governance checks passed: {len(files)} files; scope, links, tables, diagrams, current status and workflows')
PY
```

本次只有治理文档变化，未实施 R1–R7、未生成课件、未恢复自动化。最终提交完整 SHA 在 Issue #25 完成回复中记录。
