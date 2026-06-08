# evolve 自我进化模块

`moss/evolve/` 负责 Mac/服务器端可运行的轻量策略优化：奖励计算、策略表持久化、上下文 Bandit、显式反馈识别、DPO 偏好对导出和训练后流程清单导出。它不在主链路内训练大模型。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `reward_rules.py` | 奖励权重结构 | 可用 |
| `reward_engine.py` | 根据对话轮次、工具、延迟和记忆使用计算奖励 | 可用 |
| `feedback.py` | 从用户文本识别 positive/negative/too_long/need_detail 显式反馈 | 可用 |
| `policy_store.py` | 本地 JSON 策略表持久化 | 可用 |
| `bandit.py` | 支持上下文 key 的 Bandit：epsilon-greedy、UCB1、softmax、Thompson sampling | 可用 |
| `policy_manager.py` | 多策略选择、单轮探索约束和统一更新 | 可用 |
| `preference_builder.py` | 从日志构建 DPO chosen/rejected 偏好对 | 可用 |
| `post_training.py` | 根据端侧模型登记表和偏好对导出训练后流程清单 | 可用，不执行训练 |

## 当前策略边界

当前已接入的策略点：

| 策略 | 动作 | 当前接入点 |
| --- | --- | --- |
| `style` | `brief` / `balanced` / `detailed` | 生成 LLM 提示前设置回答长度。 |
| `memory` | `no_memory` / `use_preferences` / `use_facts` / `use_all` | 构造记忆上下文前决定读取哪些长期记忆。 |
| `vision` | `planner_only` / `ask_before_vision` / `no_vision` / `prefer_vision` | 对视觉调用做低风险护栏；可追问、跳过或把视觉意图提升为摄像头工具。 |
| `model` | `default` / `fast` / `strong` | 调用 `LLMRouter.chat()` 时选择模型档位。 |
| `tool` | `planner` / `tool_safe` / `tool_fast` / `tool_minimal` / `ask_first` | 工具执行前调整确认和最小工具调用策略。 |
| `clarify` | `planner` / `ask_when_uncertain` / `direct_when_low_risk` | 对不确定请求决定追问或直接回答。 |
| `proactive` | `low` / `medium` / `high` | 写入回复提示词，控制是否主动补充下一步建议。 |

每轮只允许 `explore_policy_order` 中第一个启用策略做探索，其它策略选择默认或当前最优动作，并同样使用本轮奖励更新。高风险动作不探索。Bandit 只更新策略表，不修改模型权重。

策略已经接入真实运行路径，不只是写日志：

- `style` 和 `proactive` 会重建 `StylePolicy`，进入 LLM 提示词。
- `memory` 会决定本轮读取 facts、preferences、全部或不读。
- `vision` 会在执行前决定追问、跳过或提升视觉意图。
- `model` 会作为 `policy_arm` 传入 `LLMRouter.chat()`。
- `tool` 会让外部/感知工具先追问，或让副作用/低风险工具进入确认。
- `clarify` 会在低风险澄清和未知直接回答之间切换。

副作用工具的确认请求不再计为工具失败 reward；真正执行发生在用户确认后的下一轮，再用真实 `ToolResult` 写日志和奖励。

上下文 key 当前由 `intent_type`、`risk_level`、是否视觉请求、历史轮数桶组成，例如：

```text
chat|low|text|history_few
vision|medium|vision|history_many
```

每个策略决策会记录：

- `arm`
- `reason`
- `context_key`
- `algorithm`
- `propensity`
- `values`

`propensity` 是工业上下文 Bandit 常用字段，用于后续 IPS/DR 等离线评估；当前 MOSS 只记录字段，还没有实现离线评估脚本。

## 离线 RL / 后训练边界

- DPO：当前只导出偏好对，后续应在云端或离线训练环境中人工复核后训练。
- SFT/LoRA/QLoRA：当前只通过 `scripts/export_post_training.py` 导出流程清单，描述基础模型产物、偏好对数量和输出策略；训练任务不在 MOSS 主链路执行。
- PPO/GRPO/RLOO 等模型级 RL：可放到 GPU 服务器离线或准在线训练。主链路负责记录 trajectory、reward、feedback 和偏好对；训练后的 planner/memory/responder 模型再通过 `models.yaml` 的 `task_models` 接回。

## 数据位置

- 策略表：`data/memory/policies/*_bandit.json`
- 奖励日志：`data/logs/rewards/rewards.jsonl`
- DPO 偏好对导出：`data/exports/preference_pairs/dpo_pairs.json`
- 训练后流程清单：`data/exports/post_training/post_training_manifest.json`
