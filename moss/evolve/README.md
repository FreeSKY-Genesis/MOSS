# evolve 自我进化模块

`moss/evolve/` 负责 Mac 端可运行的轻量策略优化：reward 计算、策略表持久化、epsilon-greedy Bandit 和 DPO 偏好对导出。它不在本地训练大模型。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `reward_rules.py` | reward 权重 schema | 可用 |
| `reward_engine.py` | 根据 turn/tool/latency/memory 计算 reward | 可用 |
| `policy_store.py` | 本地 JSON 策略表持久化 | 可用 |
| `bandit.py` | 回答长度策略的 epsilon-greedy Bandit | 可用 |
| `preference_builder.py` | 从日志构建 DPO chosen/rejected 偏好对 | 可用 |

## 当前策略边界

第一版只探索低风险的回答长度：

- `brief`
- `balanced`
- `detailed`

高风险动作不探索。Bandit 只更新策略表，不修改模型权重。

## DPO/PPO 边界

- DPO：当前只导出偏好对，后续应在云端或离线训练环境中人工复核后训练。
- PPO：当前不实现。它需要大量 rollout、reward model、训练算力和防 reward hacking 机制，不适合 Mac 端主语音链路，也不适合未来 Orange Pi 端实时运行。

## 数据位置

- 策略表：`data/memory/policies/style_bandit.json`
- reward 日志：`data/logs/rewards/rewards.jsonl`
- DPO 偏好对导出：`data/exports/preference_pairs/dpo_pairs.json`
