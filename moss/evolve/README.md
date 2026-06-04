# evolve 自我进化模块

`moss/evolve/` 负责 Mac 端可运行的轻量策略优化：reward 计算、策略表持久化、contextual epsilon-greedy Bandit、显式反馈识别、DPO 偏好对导出和 post-training manifest 导出。它不在本地训练大模型。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `reward_rules.py` | reward 权重 schema | 可用 |
| `reward_engine.py` | 根据 turn/tool/latency/memory 计算 reward | 可用 |
| `feedback.py` | 从用户文本识别 positive/negative/too_long/need_detail 显式反馈 | 可用 |
| `policy_store.py` | 本地 JSON 策略表持久化 | 可用 |
| `bandit.py` | 支持 context key 的 epsilon-greedy Bandit | 可用 |
| `policy_manager.py` | 多 policy 策略选择、单轮探索约束和统一更新 | 可用 |
| `preference_builder.py` | 从日志构建 DPO chosen/rejected 偏好对 | 可用 |
| `post_training.py` | 根据端侧模型 registry 和偏好对导出训练 manifest | 可用，不执行训练 |

## 当前策略边界

当前已接入的策略点：

| policy | arms | 当前接入点 |
| --- | --- | --- |
| `style` | `brief` / `balanced` / `detailed` | 生成 LLM 提示前设置回答长度。 |
| `memory` | `no_memory` / `use_preferences` / `use_facts` / `use_all` | 构造记忆上下文前决定读取哪些长期记忆。 |
| `vision` | `planner_only` / `ask_before_vision` / `no_vision` / `prefer_vision` | 对 planner 的视觉调用做低风险 guard。 |
| `model` | `default` / `fast` / `strong` | 调用 `LLMRouter.chat()` 时选择模型 profile。 |
| `tool` | `planner` / `tool_safe` / `tool_fast` / `tool_minimal` / `ask_first` | 工具执行前调整低风险确认策略；其它 arm 先记录和学习。 |
| `clarify` | `planner` / `ask_when_uncertain` / `direct_when_low_risk` | 对不确定直接回答做追问策略。 |
| `proactive` | `low` / `medium` / `high` | 当前记录和学习，后续接入回复构建。 |

每轮只允许 `explore_policy_order` 中第一个启用 policy 做探索，其它 policy 选择默认或当前最优 arm，并同样使用本轮 reward 更新。高风险动作不探索。Bandit 只更新策略表，不修改模型权重。

context key 当前由 `intent_type`、`risk_level`、是否视觉请求、历史轮数桶组成，例如：

```text
chat|low|text|history_few
vision|medium|vision|history_many
```

每个 policy decision 会记录：

- `arm`
- `reason`
- `context_key`
- `algorithm`
- `propensity`
- `values`

`propensity` 是工业 contextual bandit 常用字段，用于后续 IPS/DR 等离线评估；当前 MOSS 只记录字段，还没有实现离线评估脚本。

## DPO/PPO 边界

- DPO：当前只导出偏好对，后续应在云端或离线训练环境中人工复核后训练。
- SFT/LoRA/QLoRA：当前只通过 `scripts/export_post_training.py` 导出 manifest，描述 base artifact、preference pair 数量和输出策略；训练任务不在 MOSS 主链路执行。
- PPO：当前不实现。它需要大量 rollout、reward model、训练算力和防 reward hacking 机制，不适合 Mac 端主语音链路，也不适合未来 Orange Pi 端实时运行。

## 数据位置

- 策略表：`data/memory/policies/*_bandit.json`
- reward 日志：`data/logs/rewards/rewards.jsonl`
- DPO 偏好对导出：`data/exports/preference_pairs/dpo_pairs.json`
- post-training manifest：`data/exports/post_training/post_training_manifest.json`
