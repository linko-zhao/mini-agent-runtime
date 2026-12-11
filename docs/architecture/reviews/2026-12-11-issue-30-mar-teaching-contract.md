# #30 · MAR 专业教学契约与 Toolkit 交接验证

类型：设计契约与只读样例，不是 Toolkit 接入、课程制作或发布。开工 main `96ea127c1e9a68bdd578eb901ce7a093a9e0d3cb`；工程 `sourceSha` 固定为 R0 Gate A `78be98ad43752c007767bf1e66d4d8bd3e09ab59`。依赖 [#25 治理](../../refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链)、[#27/#28 知识和证据](../../refactoring/03-Learning-System-V2-Plan.md#43-工程证据映射与状态契约)、[#29 工程交接](../engineering/examples/r0-accepted.json) 和 [#31 质量门禁](../../../TEACHING-GUIDE.md#可重复质量门禁)。#27/#29 的相关交付已有仓库证据，不以 Issue 是否关闭代替核验。

## L01：回读正式输入与输出，不重新生产

- **输入。** Learning Plan §4.1 给出运行机制型、R0、K0/K1/K3 入门，无正式单元前置；目标是从同一文档问题比较单次模型、固定工作流和 Runtime，并推导调用及历史。`sourceSha` 及 R0-X01A/B、X02、X03 来自 [R0 Gate A](../stages/R0-Acceptance.md)。TEACHING-GUIDE、DESIGN 和 [样板审查](../../samples/l01/REVIEW.md)用于回验教学约束，不作为源码行为证据。
- **实际输出。** [L01 v1.0](../../course-v2/l01/index.html)、[源码附件](../../course-v2/l01/r0-source-excerpts.txt)、实验与理解验收、[首发记录](../../course-v2/R0-Gate-B.md)和 [manifest](../../course-v2/manifest.json)；只有 `L01/1.0` 为 Published。这些是 HTML 历史交付，不存在本次 Toolkit 源包或 review。回读同一清单条目、页面和证据是只读 no-op，不执行重新发布；若同版本的任一期望字节不同则是冲突。

## L02：从真输入投影 Markdown 交接，不生成候选

| 部分 | MAR 事实或交接结果 |
| --- | --- |
| 选题 | `course_map.py next` 给出 `ready/L02`，R0、K1，运行机制型「消息角色、CallID 与完整工具组」。目标：手推第二轮消息，以错 ID／半组反例检验。`context.unitPrerequisites=[L01]`；K1 的直接知识前置 K0 不变成 Toolkit 课号。L01 的闭环只是起点，不重讲其全文，也不提前讲 L04 预算。 |
| 方法与数据证据 | 固定 `internal/model/model.go:25–57` 定位 `Call`、`Message`、`Model.Generate`；`internal/runtime/driver.go:60–101,104–140` 定位 `Driver.Run` 复制请求、调用 `Generate`，经 `internal/runtime/protocol.go:48–83` 校验才调用注入的读取函数，并一起接纳 proposal 与 result。`Call.ID` 来自提议，`ToolCallID` 由 Driver 写入；已尝试读取不等于历史已接纳。仅讨论 R0 的 Run 内历史，不宣称持久恢复或 R1 多工具。 |
| Scenario 样例 | R0-X01A `TestR0X01A_ReadDocument/actual`：第二轮输入为 user → assistant(c1) → tool(c1)，模型／读取 `2/1`、正常完成。R0-X02 `TestR0X02_InvalidProposal/wrong_tool_result_ID`：模型自行填结果 ID，在读取前拒绝，`1/0`、仅 user 已接纳。命令、实测结果与限制见 [R0 验收](../stages/R0-Acceptance.md)及 [#32 候选固定 Go 对照](../../course-v2/l02-candidate/REVIEW.md#固定源码与真实-go-场景)；页面回放只是 `simulation`，不升级为实测。 |
| Toolkit 操作计划投影 | `id=L02`，`content_root=docs/course-v2/toolkit-profile`，`prerequisites=[{"id":"L01"}]`。`engineering` 用实际文件字节的 SHA-256，绑定三个源码文件、集成测试、R0 原始交接 JSON、Gate A 与 #32 实测记录（下方命令列出）。`documents.mar_handoff` 是本次快照中的只读简报，供两个独立 worker 各自通过 Profile 发现；不是进度副本。不填写安装锁或 worker，不持久化计划投影。 |
| 预期交付，不是现有文件 | 运行副本目标 `docs/course-v2/toolkit-profile/L02/`，独立 `content.md`、`lesson-source.json`、`sources.json`、必要声明附件；正文给出第二轮预测及错 ID 反例，理解验收要求读者说明半组为何不能进入下一轮。运行目录记录独立 Toolkit review 与绑定摘要；MAR 另记专业审查。#32 的 HTML 候选只作已知输入和复跑证据，不迁移或冒充这次 Markdown 输出。 |
| 启动判断 | `blocked`：#30 未授权 Toolkit 接入或 L02 的新 Markdown 制作；未生成源包、review、构建产物或发布条目，不写入候选就绪状态。|

## 验证范围与后续

只读检查使用 `course_map.py` / `check_handoff.py` 的公共 CLI 与 Toolkit Profile 读取 API；不增加可执行逻辑或 TDD 测试。失败验证在隔离输入上执行，正式清单、入口、L01 与 Go 源码不写入。发布幂等和冲突为手工事务契约，不执行真实发布或并发写入。

| 实际验证（Linux amd64） | 结果 |
| --- | --- |
| `python3 -m unittest discover -s scripts -p 'test_*.py'` 和 `python3 -m unittest docs/architecture/engineering/check_handoff_test.py` | Python 3.14.4，两组分别 11 项、5 项通过。 |
| `python3 scripts/check-course-structure.py`；`python3 docs/course-v2/course_map.py check`、`next K4` | 结构通过，15 个主题，只有 L01 Published；L02 `ready`，K4 `blocked`（R1a/R1b）。 |
| `python3 docs/architecture/engineering/check_handoff.py check` 对 `r0-accepted.json`、`r1-unapproved.json` | 分别退出 0（`ready`）、1（`blocked`）；不交接规划实现。 |
| 下方只读 Profile 命令（固定 Toolkit `b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3`，Node 26.8.1） | Profile 成功加载当次简报，零进度诊断、仅 L01、发布禁用、无 builder。投影 `L02 / docs/course-v2/toolkit-profile / [L01]` 与七项原件的 SHA-256；隔离移走 Gate A 时 `next` 退出 1，未启动 worker。读回 manifest、入口与 L01 原字节未变。 |
| 固定 R0 源码归档执行 `GOPROXY=off GOFLAGS=-buildvcs=false go test -count=1 -v ./integration -run 'TestR0X(01A\|01B\|02\|03)'` | Go 1.27.0，退出 0；5 个顶层测试通过，含错 ID、重复 ID 及预算。不是重跑全阶段 Gate A。 |
| `git diff --quiet` 对固定 R0 Go 路径和开工 main 的正式课程/候选；`git ls-remote --exit-code origin 'refs/heads/archive/*' refs/heads/main` | Go、L01、正式入口、manifest 与 #32 候选无差异；开工远端 main 和两个归档 SHA 不变。 |

### 复跑只读 Profile 与交接投影

从 MAR 根目录用 Bash 执行。只在临时快照声明简报，对真实包安装和 worker 均不作演练。`GIT_DIR` 仅供此处的 MAR 只读 CLI/固定源码查询，不是生产 worker 的授权或依赖。

```bash
set -euo pipefail
base=96ea127c1e9a68bdd578eb901ce7a093a9e0d3cb
pin=b259a035b65ca3f418dd966a9ce710a8899ff2e177ad814dbd813eb83279a6c3
export GIT_DIR=$(git rev-parse --absolute-git-dir)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
snapshot=$tmp/mar
mkdir "$snapshot" "$tmp/toolkit"
git archive "$base" | tar -x -C "$snapshot"
cp STATUS.md TEACHING-GUIDE.md "$snapshot/"
cp docs/course-v2/pipeline.md "$snapshot/docs/course-v2/"
cp docs/course-v2/toolkit-profile/{README.md,learning.yaml} "$snapshot/docs/course-v2/toolkit-profile/"
sed '/^documents:$/a\  mar_handoff: docs/course-v2/handoff.md' docs/course-v2/toolkit-profile/learning.yaml > "$snapshot/learning.yaml"
curl -fsSL "https://codeload.github.com/linko-zhao/learning-toolkit/tar.gz/$pin" | tar --strip-components=1 -xz -C "$tmp/toolkit"
cd "$tmp/toolkit"
npm ci --ignore-scripts --no-audit --no-fund
node --input-type=module - "$snapshot" "$base" <<'JS'
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, renameSync, writeFileSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { loadProjectProfile, readProjectProgress } from './src/profile.js';
const [root, baseSha] = process.argv.slice(2);
const read = name => readFileSync(join(root, name));
const next = () => spawnSync('python3', ['docs/course-v2/course_map.py', 'next'], {cwd: root, encoding: 'utf8'});
const selection = JSON.parse(next().stdout);
const {unit, knowledge, stage, sourceSha, context} = selection;
assert.deepEqual([selection.status, unit, knowledge, stage, context.knowledgePrerequisites, context.unitPrerequisites],
  ['ready', 'L02', ['K1'], 'R0', {K1: ['K0']}, ['L01']]);
const gateA = context.evidence[0].source;
const sources = [...context.sourcePaths, 'integration/runtime_test.go'];
for (const path of sources) assert.deepEqual(read(path), execFileSync('git', ['show', `${sourceSha}:${path}`]));
const evidence = [...sources, 'docs/architecture/engineering/examples/r0-accepted.json', gateA, 'docs/course-v2/l02-candidate/REVIEW.md'];
const brief = '# L02 交接（仅只读演练）\\n\\n'
  + `- ${baseSha} → ${sourceSha}; ${stage}, ${unit}, ${knowledge.join(', ')} / ${context.topicAndType}\\n`
  + `- 前置 K0 / L01；${context.objective}\\n`
  + '- Driver.Run 复制历史并调 Generate；validateResponse 在读工具前拒绝错 ID；只接纳完整 proposal/result 组。\\n'
  + '- R0-X01A 与 R0-X02，见原件；不涵盖 R1 或持久恢复。\\n'
  + evidence.map(path => `- \`${path}\`\\n`).join('');
writeFileSync(join(root, 'docs/course-v2/handoff.md'), brief, {flag: 'wx'});
const profile = await loadProjectProfile(root);
assert.equal(read(profile.documents.mar_handoff).toString(), brief);
const progress = await readProjectProgress(profile);
assert.deepEqual(progress.diagnostics, []);
assert.deepEqual(progress.published.map(({id}) => id), ['L01']);
assert.equal(profile.publishing.enabled, false);
assert.equal(profile.generation.builder, undefined);
const protectedPaths = [profile.progress.release_record, 'docs/course-v2/index.html', 'docs/course-v2/l01/index.html'];
const before = protectedPaths.map(read);
const {units: [l01]} = JSON.parse(before[0]);
assert.deepEqual([l01.id, l01.version, l01.sourceSha], ['L01', '1.0', sourceSha]);
console.log(JSON.stringify({
  id: unit, content_root: profile.content.roots[0], prerequisites: context.unitPrerequisites.map(id => ({id})),
  engineering: evidence.map(path => ({path, sha256: createHash('sha256').update(read(path)).digest('hex')}))
}));
renameSync(join(root, gateA), join(root, gateA + '.hidden'));
const missing = next();
assert.equal(missing.status, 1);
assert.match(missing.stderr, /missing evidence file/);
assert.deepEqual(protectedPaths.map(read), before);
console.log('L01 readback unchanged; missing Gate A blocked; no workers started.');
JS
```

变更文件：`docs/course-v2/pipeline.md`、`generation-prompt.md`、`toolkit-profile/README.md`、`toolkit-profile/learning.yaml`（后 3 个同属 `docs/course-v2/`），根 `TEACHING-GUIDE.md`、`README.md`、`STATUS.md` 及本记录。提交 SHA 以 Git 中本记录所在的实现提交为准。

后续由 [#34](https://github.com/linko-zhao/mini-agent-runtime/issues/34)独立批准固定安装组合，在上游支持的隔离环境验收真实 Markdown、独立审查和所有者接受；新 HTML、浏览器、正式发布或调度均不在本次范围。
