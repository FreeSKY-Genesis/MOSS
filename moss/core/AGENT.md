# core 开发规则

## 原则

- 保持纯逻辑、低依赖。
- 数据结构应可序列化。
- 不直接访问硬件、网络或模型 API。
- 状态变化要可测试。
- 异常类型要让上层能做明确处理。

## 禁止

- 不要在 core 中 import `sounddevice`、`requests`、具体 LLM client。
- 不要把 Agent 工具逻辑放入 core。
- 不要为了未来扩展提前引入复杂事件总线。

## 验收

修改 core 后应补充或运行：

- context trimming 测试。
- session/turn 测试。
- FSM 状态测试。
- 异常类型测试。
