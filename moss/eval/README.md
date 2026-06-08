# eval 评测模块

`moss/eval/` 负责本地 Agent 评测和轨迹回放基础能力。它面向 Agent 工程岗位常见的评测/可观测性要求，先提供无 API、无硬件依赖的最小闭环。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `agent_eval.py` | 读取评测用例，运行 `AgentController`，检查决策/工具/回复 | 可用 |

## 数据格式

评测用例使用 JSONL：

```json
{"name":"note_tool","user_text":"记一下明天买电池","expected_decision_type":"tool_call","expected_intent_type":"note","expected_tool_name":"note"}
```

## 运行方式

```bash
python3 scripts/eval_agent.py
```

默认读取：

- `tests/fixtures/agent_eval_cases.jsonl`

默认输出：

- `data/exports/eval/agent_eval_summary.json`

当前脚本使用 fake LLM 模拟结构化回复和 tool call，不依赖真实 API key。
