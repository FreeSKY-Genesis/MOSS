# core 核心运行基础

`moss/core/` 存放不依赖具体硬件和模型 provider 的基础结构。它应该保持轻量、稳定、可测试。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `context.py` | 保存最近多轮对话，控制上下文长度 | 可用 |
| `session.py` | 生成 session_id、turn_id、created_at | 可用 |
| `fsm.py` | 定义 MOSSState 和简单状态机 | 待验证 |
| `exceptions.py` | 项目异常类型 | 简单实现 |
| `event_bus.py` | 未来事件总线 | 占位 |
| `runtime.py` | 未来运行时对象 | 占位 |

## 当前职责边界

core 可以定义：

- session。
- turn。
- context。
- state。
- 通用异常。
- 未来事件结构。

core 不应该定义：

- Qwen API 调用。
- 麦克风或音箱操作。
- 摄像头操作。
- 工具执行逻辑。
- reward 或 Bandit 逻辑。

## 近期任务

1. 为 `ConversationContext._trim()` 补测试。
2. 为 `SessionManager.next_turn()` 补测试。
3. 明确 FSM 合法转移。
4. 决定是否真的需要 event bus；在同步主链路稳定前不要复杂化。
