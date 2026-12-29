# M1-03 独立构建适配器

按 [C03–C06](integration-contract.md) 显式调用。保留 legacy 默认和原有课件入口。固定候选的联验另在 M1-05 授权后执行。

## 准备与调用

在受控、独占的 Linux 环境中使用已审核的仓库、运行时及安装树。按[安装说明](../../../tools/learning-toolkit/README.md)在隔离仓库副本的 tools/learning-toolkit 内完成锁定安装与验证。保留 tgz，确保 PATH 首个 node 来自锁定发行目录且 npm 与它同目录。doctor 核三锁、规范、实装 Toolkit 全部文件、依赖版本和实际环境，依赖缓存及传递依赖的完整性仍以 V01/V02 的干净安装为前提。禁止执行未核验的安装树。构图时设置已核验的 PUPPETEER_EXECUTABLE_PATH，或使用 PUPPETEER_CACHE_DIR 下 Puppeteer 的标准 Chrome Headless Shell 布局。无构图时不启动浏览器。沙箱、库或本地文件探测失败即停。

导出 TOOLKIT_RUN_ROOT 为已批准、可信、独占的仓外父目录真实绝对路径。不要与仓库、缓存、旧预览、其他用户可写位置重叠。04 每次独占创建一个 UUIDv4 直接子目录 R，置入 control/request.json、source 和 evidence。source 含目录在内清除写权限，doctor 也给空只读目录。请求必须按 C06 编码。04 负责从获准来源冻结并核验原件。03 核验来源字段、Git 提交及记录提交中清单的原始字节，重算 source 和 Local。下列命令各自从全新的 R 运行，参数与请求逐项对应。

~~~sh
python3 -B "$REPO/scripts/toolkit_adapter.py" doctor --mermaid
python3 -B "$REPO/scripts/toolkit_adapter.py" check --input source/content.md --mode single
python3 -B "$REPO/scripts/toolkit_adapter.py" build --input source/content.md --render source/render.json --mode directory --output product/lesson
~~~

doctor 可省略 --mermaid。check/build 只在显式传入 --render 时启用配置。单页构建指定 --mode single --output product/lesson.html。所有 CLI 调用均在 R，以实装 .bin 路径启动。临时 HOME、浏览器配置与环境探测数据在 tmp。原始 stdout 和 stderr 及元数据在 evidence/commands，顺序为 version、help、check、build 的实际尝试前缀。Git 原始流另存 evidence/adapter-before 和 adapter-after 前缀的 .index、.status。

## 结果与恢复

stdout 与成功封存的 control/result.json 是相同的 JSON 字节。成功退出 0，Toolkit 内容或运行错误保留 1 或 2，适配器错误返回 2。检查 errorSource 并回读原始流。非法根、锁冲突或写入中断可能没有回执，由外层保留退出状态和流。提升用 Linux renameat2 的无覆盖模式。保留 adapter.lock、临时回执、残片及诊断，无自动抢锁或清理。失败、中断、缺证、回执不符或保护漂移时隔离整个 R，核对旧预览和所有在途效果后另建新 R。即使 product 已出现，仍须通过 04 独立核证才能接受。

仓根运行 `python3 -B scripts/test_toolkit_adapter.py`。测试在临时 Git 仓模拟环境与进程边界，覆盖参数、四组合、原始流、错误分流、来源、快照、链接、争用与写入故障。真实 CLI 的独立复核需按上述环境另备合成夹具，先用无配置正文，再旁置坏配置比字节，显式传入规范样例的增强配置，并验证缺目标、缺资源与中文 Mermaid。外部保护、历史来源、交付与回退由对应阶段复核。

启动时用 Git 登记的全部工作树、当前 Git 目录和公共元数据目录核对 R 的真实位置。执行期间保持仓库布局与授权父目录独占、稳定。适配器持有 R 及各子目录的文件描述符，子进程返回后先重验目录身份，临时写入与无覆盖改名均相对已核实的目录执行。身份变化即停止写入，缺失的命令记录或回执按失败处理。CLI 自身仍按路径访问暂存区，需要可信的独占运行环境。

按 1.0.0 核验 check/build JSON 的成功字段、字节数、输出、诊断类型与位置。成功只允许警告或无诊断，失败须含错误；格式或严重性与退出码不符时保留原流并报 adapter 2。
