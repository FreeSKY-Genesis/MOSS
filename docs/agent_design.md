# Agent 系统设计

Agent 系统负责让 MOSS 从“普通语音聊天”升级为“能判断、能调用工具、能追问、能按用户偏好回复”的个人助理。当前 Agent 层已从纯关键词规则升级为 LangChain/LangGraph 优先编排：`AgentController` 保持主链路入口，默认使用 `langgraph` runtime；行为、工具和视觉调用判断由 LangChain runnable structured planner 完成。

也提供可选 `react` runtime。它参考 ReAct 的 Reason -> Act -> Observe -> Final 形态，但保持受控：最多一次工具调用，工具仍走 `ToolExecutor`、确认 guard、日志、reward 和 RL policy，不允许开放式无限工具循环。

## 当前状态

已实现：

- `moss/agent/controller.py`
- `moss/agent/chains.py`
- `moss/agent/graph_runtime.py`
- `moss/agent/graph_state.py`
- `moss/agent/llm_planner.py`
- `moss/agent/memory_extractor.py`
- `moss/agent/langchain_tools.py`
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

待真实长链路验收：

- `langgraph` runtime 连续语音主链路。
- LLM planner 在真实 Qwen/OpenAI provider 下的 JSON 稳定性。
- 高风险确认的 human-in-the-loop 中断恢复。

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
  -> LangGraph load_memory
  -> LangChain runnable planner 结构化决策
  -> deterministic guard / route
  -> executor 通过 LangGraph ToolNode 可选执行工具
  -> response_builder 组合工具上下文
  -> LLM 生成或润色
  -> logging / reward / bandit
```

LangGraph 当前节点：

```text
START
  -> load_memory
  -> plan
  -> apply_style
  -> route
      -> clarify
      -> vision_disabled
      -> execute_tool
      -> direct_answer
  -> finalize
  -> END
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

当前 `LLMPlanner` 通过 `moss/agent/chains.py` 组合 `ChatPromptTemplate`、`RouterChatModel` adapter、`JsonOutputParser` 和 parser runnable，要求模型只输出 JSON，并复用上述字段。示例：

```json
{
  "decision_type": "tool_call",
  "intent_type": "note",
  "risk_level": "medium",
  "tool_name": "note",
  "tool_args": {
    "content": "明天买电池"
  },
  "clarification_question": null,
  "reason": "用户明确要求记录内容"
}
```

LLM 可以决定语义类别、是否追问、工具名和工具参数。以下内容不能交给 LLM 决定：

- 工具是否真的存在。
- 摄像头是否启用。
- provider/API key 是否配置。
- 高风险动作是否需要确认；`risk_level: high` 一律要求确认。
- 日志、reward、Bandit 是否写入。
- 敏感信息过滤。

## 记忆写入判断

长期事实和偏好写入也由 LangChain runnable 调用 LLM 做结构化判断，避免只依赖“记住”“我喜欢”等前缀规则。`LLMMemoryExtractor` 输出：

```json
{
  "should_write": true,
  "kind": "preference",
  "content": "用户喜欢简短回答。",
  "reason": "用户明确表达回答偏好"
}
```

旧前缀规则仅在手动配置 `memory.extractor.provider: "rule"` 时用于离线调试。默认记忆写入判断由 LLM 完成。敏感信息仍由 memory schema 拒绝，不能让 LLM 绕过。

工具调用回合默认不触发长期记忆写入，避免把“记一下买电池”这类一次性任务误写成长期事实。需要在工具回合也允许记忆抽取时，可以开启 `memory.extractor.write_on_tool_turn`。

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

当前 Executor 使用 LangGraph `ToolNode` 调用工具，并把 `ToolMessage` 转回 MOSS 的 `ToolResult`，用于日志、reward 和回复构建。

## 工具协议

每个工具继承 LangChain `BaseTool`，并应定义：

- 稳定名称。
- 描述。
- 输入 schema。
- 输出 schema。
- 超时时间。
- 是否有副作用。
- 是否需要用户确认。
- 是否允许策略探索。

高风险工具必须确认，例如发送、删除、支付、修改日程等。当前不建议实现高风险工具。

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

- 工具策略：planner、safe、fast、minimal、ask_first。
- 澄清策略：直接做、先追问、低置信度追问。
- 风格策略：简短、均衡、详细。
- 记忆策略：不用记忆、只用偏好、只用事实、全部使用。
- 视觉策略：沿用 planner、先问、跳过、倾向视觉。
- 模型策略：default、fast、strong。
- 主动性策略：low、medium、high。

当前这些策略已接入 `RLPolicyManager` 和 contextual Bandit。每轮只允许一个 policy 做探索，其它 policy 使用默认或当前最优 arm，并把选择写入 turn 日志。高风险任务不探索。

## LangGraph 和 LangChain 边界

- LangGraph 负责 turn 内部状态图编排。
- `langchain-core` 用于工具协议、prompt、runnable、chat model adapter 和 JSON parser。
- LangGraph `ToolNode` 负责工具调用；MOSS 仍负责确认 guard、日志、reward、记忆和最终回复构建。
- `react` runtime 复用现有 planner/tool/finalize 边界，只改变 turn 内部组织方式，不绕过安全和日志。
- `moss/main.py`、audio、vision、memory、logging、evolve 仍是 MOSS 自己的边界模块。
- 旧规则 `AgentPlanner` 保留为显式离线调试路径，不是默认行为/工具判断路径。

## 工业框架参考

当前工业界常见 Agent/ReAct 框架的可借鉴点：

| 框架/模式 | 借鉴点 | MOSS 取舍 |
| --- | --- | --- |
| ReAct | 将推理、行动、观察串起来，适合工具调用任务。 | 已提供受控 `react` runtime；不做无限循环。 |
| LangGraph | 用显式状态图组织 Agent 节点、条件路由和可测试流程。 | 默认 runtime，适合主链路稳定调试。 |
| LangChain Tools | 标准工具 schema、结构化输入输出。 | 当前工具继承 `BaseTool`，由 `ToolNode` 执行。 |
| LlamaIndex / Haystack | RAG 和文档检索管线成熟。 | 当前 MOSS 只有本地 JSONL 记忆，暂不引入大依赖。 |
| Semantic Kernel / AutoGen 类多 Agent | 适合企业流程编排和多角色协作。 | 当前不引入多 Agent 群聊，避免语音主链路不可控。 |

## 岗位技能映射

结合当前 Agent 工程岗位常见要求，MOSS 对应能力如下：

| 岗位要求 | MOSS 当前实现 | 边界 |
| --- | --- | --- |
| LangGraph / LangChain / ReAct | 默认 LangGraph runtime，可选受控 ReAct runtime，工具继承 LangChain `BaseTool`。 | 不引入完整 `langchain` 大包，先用 `langchain-core`。 |
| Tool use / function calling | `ToolRegistry`、`ToolExecutor`、结构化 `ToolResult`。 | 高风险工具仍必须确认。 |
| Guardrails / safety | `InputGuardrails` 做敏感关键词阻断和高风险确认升级。 | 不是完整安全模型，后续可接策略引擎。 |
| RAG / memory retrieval | JSONL 长期事实/偏好记忆，简单 lexical scoring 检索。 | 未接 embedding/vector DB。 |
| Evals / observability | `moss/eval/agent_eval.py` 和 `scripts/eval_agent.py` 支持本地 fixture eval；日志记录 policy/reward。 | 当前是轻量本地 eval，不替代线上评测平台。 |
| RLHF / DPO / bandit | 可解释 reward、contextual Bandit、DPO 偏好对导出。 | 训练只放离线/云端，不进主链路。 |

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
- LLMPlanner 使用 fake LLM 测试合法 JSON、解析错误、未知工具拒绝。
- LangGraph runtime 使用 fake LLM 和 fake/本地工具测试，不能依赖真实 API key；真实语音长链路另行验收。
