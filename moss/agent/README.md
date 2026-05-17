# agent Agent 编排模块

`moss/agent/` 负责意图识别、规划、工具执行、策略选择、记忆接入和回复构建。当前已经实现第一版轻量 Agent 框架，可通过 `configs/agent.yaml` 的 `agent.enabled` 接入主链路。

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
| `controller.py` | Agent 总控入口，串联 planner/tools/memory/LLM | 可用 |
| `planner.py` | 规划 direct/clarify/tool/vision | 可用 |
| `executor.py` | 工具执行统一入口 | 可用 |
| `intent.py` | 规则意图识别 | 可用 |
| `tool_policy.py` | 工具策略结构 | 简单实现 |
| `style_policy.py` | 回复长度、主动性策略 | 简单实现 |
| `response_builder.py` | 组合工具上下文和澄清回复 | 可用 |
| `tools/` | 工具集合 | 第一批工具可用 |

## 推荐接入顺序

1. 增加 turn 级日志记录。
2. 增加工具超时控制。
3. 为 weather/web_search 配置真实 provider。
4. 根据真实使用反馈调整 intent 规则。

## 设计注意

Agent 不应该直接操作麦克风、摄像头、音箱。它应该调用 audio/vision/tool 接口。

高风险动作必须确认，且不允许 Bandit 探索。
