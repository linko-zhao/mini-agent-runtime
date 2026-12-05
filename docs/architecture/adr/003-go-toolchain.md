# ADR-003 · Go 工具链与最小依赖

日期：2026-12-04｜状态：Accepted｜适用：R0

确认：2026-12-05（北京时间），由当前 Codex 对话用户确认。见 [R0-T0 确认记录](../stages/R0-T0.md)。

## 问题与选择
Greenfield 不沿用旧 module。选择官方受支持稳定 Go 版本、最少依赖；不为远期 SDK 预装模块。对比较老 Go（安全修复窗口较短）与当前稳定版本；对比第三方测试/Agent SDK（功能丰富但隐藏机制）与标准库（透明可复现）。

## 决定
采用 Go 1.27 系列，R0 精确工具链为 go1.27.4（2026-12-04 查 [Go release history](https://go.dev/doc/devel/release)，启动时复核最新安全补丁、平台及可获取性）；go.mod module github.com/linko-zhao/mini-agent-runtime，最低受支持版本指令为 go 1.27.0，CI 明确固定补丁，GOTOOLCHAIN=local 防止静默下载/切换。若补丁变更在验收记录中明确。R0 stdlib only（context、encoding/json、testing 等），不引入第三方 SDK、test framework、数据库或 dotenv；新依赖按解决问题、license、安全与可复现性审查，记录版本。常规运行无需 cgo，race 测试使用支持平台、CGO_ENABLED=1 与 C compiler；建议 Linux amd64 CI，开发平台 Go 版本同一补丁，Windows/macOS 若未验证如实标记。

## 验证/代价
启动时 go version、go env、编译器/平台；记录 go list -m all、go test、race、vet、build 与离线 smoke；普通运行无网络和凭据，依赖清单仅主 module。工具链/CI 环境不足时阻断或报未验证，不伪造绿灯。R1+ 真实 Provider/MCP/存储依赖各自 ADR。用户确认项：Go 1.27 稳定补丁、根 module 与 stdlib-only 策略；R0 项目测试在工程启动后执行。
