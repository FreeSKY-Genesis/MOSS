# Agent 系统设计

Agent 系统负责让 MOSS 从“普通语音聊天”升级为“能判断、能调用工具、能追问、能按用户偏好回复”的个人助理。当前 Agent 层已经实现第一版轻量框架，采用规则意图识别、结构化 Planner、ToolExecutor、ResponseBuilder 和 AgentController。它可以通过 `configs/agent.yaml` 的 `agent.enabled` 接入主语音循环。

## 当前状态

已实现：

- `moss/agent/controller.py`
- `moss/agent/planner.py`
- `moss/agent/executor.py`
- `moss/agent/intent.py`
- `moss/agent/tool_policy.py`
- `moss/agent/style_policy.py`
- `moss/agent/response_builder.py`
- `moss/agent/tools/base.py`
- `moss/agent/tools/registry.py`
- `moss/agent/tools/system_status.py`
- `moss/agent/tools/note.py`
- `moss/agent/tools/reminder.py`
- `moss/agent/tools/camera_describe.py`
- `moss/agent/tools/weather.py`
- `moss/agent/tools/web_search.py`

## 目标职责

Agent 层应解决以下问题：

1. 用户这句话是什么意图。
2. 是否能直接回答。
3. 是否需要追问澄清。
4. 是否需要调用工具。
5. 是否需要视觉。
6. 应该使用哪种工具策略。
7. 回复应该简短、均衡还是详细。
8. 工具失败后如何降级。

## 目标流程

```text
asr_text + context
  -> intent 识别
  -> planner 决策
  -> tool_policy / style_policy
  -> executor 可选执行工具
  -> response_builder 组合结果
  -> LLM 生成或润色
  -> logging 记录轨迹
```

## Planner 输出建议

Planner 不应只返回字符串，建议返回结构化对象：

```text
decision_type: direct_answer | clarify | tool_call | vision_call
intent_type: chat | qa | vision | reminder | note | weather | system | unknown
risk_level: low | medium | high
tool_name: optional
tool_args: optional
clarification_question: optional
reason: string
```

这样后续 reward、日志和测试都能解释“为什么调用工具”。

## Executor 要求

Executor 统一执行工具并返回结构化结果：

```text
success: bool
tool_name: string
result: object | null
error_type: string | null
error_message: string | null
latency_ms: int
safe_to_retry: bool
```

工具失败不能直接让主语音链路崩溃。Executor 应把失败转换成可回答的错误信息。

## 工具协议

每个工具应定义：

- 稳定名称。
- 描述。
- 输入 schema。
- 输出 schema。
- 超时时间。
- 是否有副作用。
- 是否需要用户确认。
- 是否允许策略探索。

高风险工具必须确认，例如发送、删除、支付、修改日程等。第一版不建议实现高风险工具。

## 第一批工具

| 工具 | 优先级 | 说明 |
| --- | --- | --- |
| `system_status` | P1 | 已实现，返回运行环境和关键路径状态。 |
| `note` | P1 | 已实现，写入本地 JSONL 笔记。 |
| `camera_describe` | P1 | 已实现，调用视觉链路描述当前画面。 |
| `reminder` | P2 | 已实现为本地草稿，不做系统定时通知。 |
| `weather` | P2 | 未配置 provider 时返回 `not_configured`。 |
| `web_search` | P2 | 未配置 provider 时返回 `not_configured`。 |

## 策略层

Agent 后续要和自我进化模块对接，因此策略不要散落在 prompt 中。建议拆成：

- 工具策略：快、稳、最小调用、按需视觉、主动视觉。
- 澄清策略：直接做、先追问、低置信度追问。
- 风格策略：简短、均衡、详细。
- 主动性策略：被动、轻主动、主动给下一步。

第一版可以写死策略，等日志和 reward 稳定后再接 Bandit。

## 验收标准

- Planner 能对常见输入给出稳定决策。
- Executor 能统一处理成功、失败、超时。
- 工具返回结构化结果。
- 高风险动作不会自动执行。
- 工具调用可被日志记录。
- 工具失败时用户得到明确说明。

## 测试建议

- Planner 用固定输入输出测试。
- Executor 用 fake tool 测试成功、失败、超时。
- ToolRegistry 测试注册、覆盖、缺失工具。
- 每个具体工具都要有无外部依赖的单元测试。
