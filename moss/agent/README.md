# agent 智能体编排模块

`moss/agent/` 负责语义规划、工具执行、策略选择、记忆接入和回复构建。当前已从纯关键词规则升级为 LangChain/LangGraph 优先的 Agent 编排：`AgentController` 仍是主链路入口，内部可通过 `configs/agent.yaml` 选择 `langgraph` 或 `react` 运行时。

默认配置使用 `planner.provider: llm` 且 `fallback: none`：行为、工具和视觉调用判断由 LLM 输出结构化 `PlanDecision`。旧关键词规则规划器已经移出主链路。安全边界仍由代码强约束，不交给 LLM。

## 目标职责

- 判断用户意图。
- 判断是否直接回答。
- 判断是否需要追问。
- 判断是否需要工具。
- 判断是否需要视觉。
- 选择工具策略。
- 选择回复风格。
- 合并工具结果和 LLM 回复。

## 文件说明

| 文件 | 目标职责 | 当前状态 |
| --- | --- | --- |
| `controller.py` | Agent 总控入口，保持 `handle_turn()` 公共接口 | 可用 |
| `graph_runtime.py` | LangGraph 状态图，编排记忆、规划、工具、LLM、日志和奖励 | 已实现，单元和冒烟检查已跑通，长语音链路待验收 |
| `langgraph_react_runtime.py` | 基于 LangGraph prebuilt ReAct agent 的工具调用选择，执行仍走 MOSS 确认/日志边界 | 可用，长语音链路待验收 |
| `react_runtime.py` | 旧 ReAct 兼容入口 | 已禁用，勿再引用 |
| `graph_state.py` | LangGraph 对话轮次状态结构 | 可用 |
| `chains.py` | LangChain 提示词 / runnable / JSON 解析链 | 可用 |
| `llm_planner.py` | 基于 LangChain runnable 的 LLM 结构化规划器，输出 `PlanDecision` | 可用 |
| `memory_extractor.py` | 基于 LangChain runnable 的结构化记忆写入判断 | 可用 |
| `langchain_tools.py` | 旧 LangChain 工具包装入口 | 已禁用，使用 `ToolRegistry.as_langchain_tools()` |
| `planner.py` | `PlanDecision` 决策数据结构 | 可用 |
| `executor.py` | 基于 LangGraph `ToolNode` 的工具执行统一入口，保留结构化错误和超时处理 | 可用 |
| `tool_policy.py` | 旧工具策略数据壳 | 已禁用，实际策略在 `evolve.policy_manager` |
| `style_policy.py` | 回复长度、主动性策略 | 简单实现 |
| `response_builder.py` | 组合工具上下文和澄清回复 | 可用 |
| `tools/` | 工具集合 | 第一批工具可用 |

## 当前 LangGraph 流程

```text
START
  -> plan              # LangChain runnable 结构化规划器
  -> apply_style       # 选择 RL 策略动作并应用风格/视觉/澄清护栏
  -> load_memory       # 按记忆策略动作读取长期事实/偏好
  -> route
      -> clarify
      -> vision_disabled
      -> execute_tool      # 工具策略可能重新路由到 clarify；副作用工具会先进入 pending confirmation
      -> direct_answer
  -> finalize          # 写记忆、写轮次日志、计算奖励、更新策略
  -> END
```

LLM 负责语义判断、工具参数提取和记忆写入判断，例如是否需要搜索、记录、提醒、视觉描述，以及是否应保存长期事实或偏好。规划器和记忆抽取使用 LangChain `ChatPromptTemplate`、`Runnable` 和 `JsonOutputParser`；`react` runtime 使用 LangGraph prebuilt ReAct agent 读取工具 schema 并产出 tool call。工具类继承 LangChain `BaseTool`，真实执行仍进入 MOSS `ToolExecutor` / LangGraph `ToolNode`，代码负责确定性护栏，例如工具是否存在、视觉是否启用、是否需要确认、日志和奖励写入。

## 配置项

```yaml
agent:
  enabled: true
  mode: "planner"
  runtime: "langgraph"   # langgraph / react

react:
  max_tool_steps: 1       # ReAct 工具调用选择最多执行一个 MOSS 工具

planner:
  provider: "llm"
  fallback: "none"
  temperature: 0.0
  max_tokens: 512

memory:
  enabled: true
  extractor:
    provider: "llm"
    fallback: "none"
    temperature: 0.0
    max_tokens: 256
    write_on_tool_turn: false
```

## 后续任务

1. 做 10-20 轮真实语音主链路验收。
2. 增加 LangGraph 检查点和人工确认中断，用于高风险确认。
3. 为 weather/web_search 配置真实服务提供方。
4. 增加工具超时和并行工具调用。

## 设计注意

Agent 不应该直接操作麦克风、摄像头、音箱。它应该调用 audio/vision/tool 接口。

高风险动作必须确认，且不允许 Bandit 探索。即使工具类没有显式设置 `requires_confirmation`，只要 LLM 规划器输出 `risk_level: high`，执行层也会拒绝自动执行。LLM 不能绕过确认、服务提供方配置、视觉开关和工具注册表。

工具调用回合默认不额外写长期记忆，避免把一次性任务误写成事实或偏好；如确实需要，可把 `memory.extractor.write_on_tool_turn` 改为 `true`。

## 副作用工具确认

`note` 和 `reminder` 会写入本地 JSONL，因此默认标记为 `has_side_effects` 和 `requires_confirmation`。执行流程是：

1. Planner 选择工具并提取参数。
2. `ToolExecutor` 返回 `confirmation_required`，不会写文件。
3. `AgentController` 在当前 session 保存 pending confirmation，并给出确定性确认文案。
4. 用户回复“确认”后，Controller 用同一个 `PlanDecision` 和 `confirmed=True` 执行工具。
5. 用户回复“取消”或超过 `agent.confirmation_ttl_seconds` 后，待确认操作失效。

这个确认流适用于 `langgraph` 和 `react` 两种运行时。确认等待轮只写日志，不写 reward、不更新 RL policy；确认后的真实执行轮才参与奖励和策略更新。当前 pending 状态只在进程内存中保存，重启后不会恢复。

## 工具策略和超时

`tool_minimal` 会把 `weather`、`web_search`、`camera_describe` 这类外部或感知工具改写为澄清请求。改写后运行时会重新路由到 `clarify`，本轮不会执行工具，也不会写工具日志；用户回复“确认”后会用原始 `PlanDecision` 和参数继续执行。

非副作用工具通过 executor 的主线程等待超时保护主链路；结果中 `metadata.timeout_scope=main_thread_wait` 表示这是等待超时而不是强杀底层执行。副作用工具确认后以前台方式执行，工具自身必须保持快速或内置 timeout，避免后台继续写入造成语义歧义。
