# Agent 调用关系

本文档说明 MOSS 当前 Agent 系统的真实调用关系。当前默认路径不再使用关键词规则判断行为或工具，而是使用 LangChain runnable 做结构化 LLM 判断，并用 LangGraph 编排多个 Agent 节点。

## 默认配置

`configs/agent.yaml` 当前默认：

```yaml
agent:
  enabled: true
  runtime: "langgraph"

react:
  max_tool_steps: 1

planner:
  provider: "llm"
  fallback: "none"

memory:
  enabled: true
  extractor:
    provider: "llm"
    fallback: "none"
    write_on_tool_turn: false
```

可选 `runtime: "react"` 会使用受控 ReAct 形态：Reason -> Act -> Observe -> Final，最多一次工具调用。旧的 `AgentPlanner` / `IntentClassifier` 仍保留在代码中，只用于显式配置 `provider: "rule"` 的离线调试和兼容测试；默认主链路不使用它们判断行为或工具。

## Agent 划分

当前不是单个 Agent，而是多个职责清晰的 Agent 节点：

| Agent 节点 | 实现位置 | 职责 | 是否调用 LLM | 框架边界 |
| --- | --- | --- | --- | --- |
| Runtime Agent | `moss/agent/graph_runtime.py` | 使用 LangGraph 编排 turn 状态和节点跳转 | 否 | LangGraph `StateGraph` |
| ReAct Runtime Agent | `moss/agent/react_runtime.py` | 受控 Reason -> Act -> Observe -> Final runtime | 否 | MOSS runtime + LangChain tools |
| Planner Agent | `moss/agent/llm_planner.py` + `moss/agent/chains.py` | 判断 direct/clarify/tool/vision，提取工具参数 | 是 | LangChain prompt/runnable/parser |
| Tool Execution Agent | `moss/agent/executor.py` | 通过 LangGraph `ToolNode` 执行 LangChain `BaseTool` 并转成 `ToolResult` | 否 | LangGraph + LangChain Core |
| Response Agent | `moss/agent/graph_runtime.py` + `moss/llm/router.py` | 合并记忆、工具结果和用户输入生成最终回复 | 是 | 现有 LLMRouter |
| Memory Extractor Agent | `moss/agent/memory_extractor.py` + `moss/agent/chains.py` | 判断是否写入长期事实/偏好记忆 | 是 | LangChain prompt/runnable/parser |
| Policy/Reward Agent | `moss/evolve/*` | 选择并更新 style、memory、vision、model、tool、clarify、proactive 策略 | 否 | 本地 reward/contextual bandit |

工具本身不是 Agent。`note`、`reminder`、`camera_describe`、`weather`、`web_search`、`system_status` 是领域工具，继承 LangChain `BaseTool` 后由 LangGraph `ToolNode` 执行。

## 调用图

```mermaid
flowchart TD
    A["moss.main\n语音主循环"] --> B["AgentController.handle_turn"]
    B --> C["Runtime Agent\nLangGraph StateGraph"]

    C --> E["Planner Agent\nLLMPlanner"]
    E --> P["RLPolicyManager\n选择策略 arms"]
    P --> D["load_memory\n按 memory arm 读取记忆"]
    D --> F{"route"}

    F -->|"clarify"| G["Clarify Node\n澄清回复"]
    F -->|"direct_answer"| H["Response Agent\nLLMRouter.chat"]
    F -->|"tool_call"| I["Tool Execution Agent\nLangGraph ToolNode"]
    F -->|"vision_call + vision disabled"| J["Vision Guard\n拒绝摄像头调用"]
    F -->|"vision_call + vision enabled"| I

    I --> K["ToolResult\n结构化成功/失败"]
    K --> H

    G --> L["finalize"]
    H --> L
    J --> L

    L --> M["Memory Extractor Agent\nLLM 判断是否写长期记忆"]
    M --> N["EventLogger / RewardEngine / RLPolicyManager.update"]
    N --> O["AgentTurnResult"]
    O --> A
```

## 默认 turn 流程

1. `moss.main` 负责唤醒、录音、STT、TTS、播放和打断。
2. `AgentController` 只暴露一个入口：`handle_turn()`。
3. `AgentGraphRuntime` 用 LangGraph 运行 turn 状态图。
4. `LLMPlanner` 调用 LLM 输出结构化 JSON：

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

5. `RLPolicyManager` 按 intent/risk/vision/history context 选择多个 policy arm，并保证单轮最多一个 policy 探索。
6. Runtime 按 memory arm 读取长期事实/偏好，再根据 `decision_type` 路由到澄清、直接回答、工具调用或视觉 guard。
7. 工具调用通过 LangGraph `ToolNode` 执行 LangChain `BaseTool`。
8. 工具输出被转换为 MOSS 的 `ToolResult`，用于日志、回复和 reward。
9. Response Agent 调 LLM 生成最终中文回复；model arm 会传给 `LLMRouter.chat()`。
10. Memory Extractor Agent 对非工具回合判断是否写入长期事实/偏好。
11. EventLogger、RewardEngine、RLPolicyManager 完成日志、reward 和策略更新。

## 安全边界

LLM 可以判断语义和工具参数，但不能绕过以下代码 guard：

- 工具必须存在于 `ToolRegistry`，否则转为澄清，不执行。
- `vision.enabled=false` 时不能调用摄像头。
- `risk_level: high` 一律要求确认。
- `requires_confirmation=true` 的工具一律要求确认。
- provider/API key 配置由工具和 provider client 自己校验。
- 敏感信息由 memory schema 拒绝写入。
- 工具失败必须返回结构化 `ToolResult`，不能让主语音链路崩溃。

## 与旧规则的关系

旧规则类仍在仓库中：

- `moss/agent/planner.py`
- `moss/agent/intent.py`
- `moss/vision/vision_trigger.py`

它们当前不是默认 Agent 行为/工具判断路径。保留原因：

- 离线无 LLM 时可手动切换 `planner.provider: "rule"` 做调试。
- 兼容已有测试。
- 视觉模块独立 smoke 仍可单测关键词触发，但主 Agent 视觉调用由 LLM Planner 决定。

如果后续确认不再需要离线规则调试，可以删除这些 legacy 文件和对应测试。
