# ADR-002 · 中立消息协议与 Model 边界

日期：2026-12-04｜状态：Accepted｜适用：R0 起

确认：2026-12-05（北京时间），由当前 Codex 对话用户确认。见 [R0-T0 确认记录](../stages/R0-T0.md)。

## 问题
不同 provider wire 格式不应成为运行时历史；模型建议工具，但不能代替执行、授权或事实。

## 备选
直接使用 SDK DTO（实现快、绑定厂商、易混权限）；自定义通用 event/schema 巨型协议（早期过度）；最小中立协议并按阶段扩展（选择）。

## 决定
R0 仅 user/assistant/tool、文本、单个 proposal ID/name/JSON args、关联 tool result、final/tool_call/length 与基础错误；Request 携带固定 definition；Model.Generate(ctx, Request) -> Response,error。R0 约束见 R0 spec，不从成熟设计复制 system、tenant、stream、usage、批调用字段。校验后才能执行；完整有序组才进入下一轮；拒绝 nil/未知 finish/非法形态（如适用）、ID 重复；拥有复制的消息数据。Model 无 Tool 或 Driver 引用；真实 provider wire adapter R1 按需求建设，禁止第二套长期协议。中立协议可演进而非旧兼容承诺。

## 代价与验证
映射工作由 adapter 承担；R0 fixture 变化会改变 final；错 ID/重复/非法 JSON 零新增工具、输入修改不污染历史。R1 多调用/usage/错误映射设计前复议；若真实 provider 有不兼容能力，新增 ADR，明确损失/兼容约束。用户确认项：接受 R0 最小消息形态、读工具协议与 fail-closed。
