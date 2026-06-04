# 自我进化设计

MOSS 的自我进化不是在 Orange Pi Zero 3 上训练大模型，而是让系统基于用户交互信号逐渐优化策略。当前应做“策略层在线优化 + 云端离线偏好学习预留”，不要做端侧重型 RL。

## 核心原则

- 先优化任务成功，再优化表达风格。
- 先做可解释策略，不做黑盒 reward。
- 先记录日志，再计算 reward。
- 先实现 reward，再实现 Bandit。
- 高风险动作不探索。
- 风格 reward 不能盖过任务 reward。
- 参考工业 contextual bandit 做法，记录 policy、arm、context、reward、propensity，便于离线回放评估。

## 工业实现参考边界

MOSS 借鉴工业界的 RL 工程形态，但不照搬大规模训练系统：

- 像 Vowpal Wabbit/Azure Personalizer 一样把策略选择抽象成 `context -> action -> reward`。
- 像推荐/广告系统一样记录 action probability，也就是 `propensity`，为后续 IPS/DR 离线评估预留数据。
- 像 RLHF/DPO 工作流一样导出 chosen/rejected 偏好对，但训练只放在云端或离线环境，不进入 Mac/Orange Pi 主链路。
- 像 ReAgent/RecSim 一样重视离线回放和安全 guard；MOSS 当前只实现最小数据基础，不做复杂平台。
- 高风险动作永远规则优先，不能靠 reward 扣分事后修正。

## 两条优化线

| 线 | 目标 | 典型信号 |
| --- | --- | --- |
| 任务线 | 越来越会办事 | 工具成功率、任务完成、用户纠正、重试次数、延迟、成本。 |
| 风格线 | 越来越像用户喜欢的助手 | 用户打断、要求简短/展开、点赞/点踩、继续/不错等反馈。 |

任务线优先级更高。一个会说漂亮话但不会办事的系统不是合格 Agent。

## 自我进化范围

Mac 端当前实现：

- Event Logger。
- Reward Engine。
- Policy Store。
- Contextual epsilon-greedy Bandit。
- RLPolicyManager 多策略选择。
- 本地策略表持久化。
- 显式反馈 reward 识别。
- DPO 偏好对导出。

后续云端预留：

- 日志导出。
- 轨迹构建。
- 偏好对人工复核。
- DPO/LoRA 训练。
- 策略表回传。

不实现：

- 端侧大模型训练。
- PPO/GRPO 主流程。
- 自动修改系统 prompt 后立即上线。
- 没有解释的综合 reward。

## 状态特征

Bandit 可使用的上下文特征：

- `intent_type`
- `risk_level`
- `vision_needed`
- `history_len`
- 最近纠正率
- 最近打断率
- 最近工具失败率
- 时间段
- 用户偏好得分
- 当前网络状态
- 当前设备健康状态

当前实现使用简单离散 context key：

```text
{intent_type}|{risk_level}|{vision/text}|{history_few/history_many}
```

它不是复杂状态模型，目的是先让策略变化可解释、可回放。

## 动作空间

### 工具策略 arms

- `planner`
- `tool_fast`
- `tool_safe`
- `tool_minimal`
- `ask_first`

### 风格策略 arms

回答长度：

- `brief`
- `balanced`
- `detailed`

语气：

- `cool_direct`
- `warm_assistant`
- `geek_minimal`

主动性：

- `low`
- `medium`
- `high`

记忆策略：

- `no_memory`
- `use_preferences`
- `use_facts`
- `use_all`

视觉策略：

- `planner_only`
- `ask_before_vision`
- `no_vision`
- `prefer_vision`

模型策略：

- `default`
- `fast`
- `strong`

每轮只探索一个变量，不要同时改工具策略、回答长度、语气和主动性，否则无法归因。
当前由 `configs/rewards.yaml` 的 `explore_policy_order` 控制：第一个启用 policy 可探索，其它 policy 只用默认或当前最优 arm。

## Reward 设计

建议总 reward：

```text
R = R_task + 0.5 * R_style + 0.3 * R_cost + R_explicit
```

### 任务 reward

| 事件 | 分数 |
| --- | --- |
| 工具调用成功且任务完成 | +2.0 |
| 不调用工具也正确完成任务 | +1.5 |
| 用户一次确认后任务完成 | +1.2 |
| 调错工具或参数错误 | -1.5 |
| 本该调用工具但没调导致答错 | -2.0 |
| 多余工具调用一次 | -0.6 |
| 同一任务第二次被纠正 | -1.0 |
| 三步以上仍未完成 | 每多一步 -0.3 |

### 风格 reward

| 事件 | 分数 |
| --- | --- |
| 用户无打断听完整段 TTS | +0.3 |
| 用户说“对/不错/继续” | +0.5 |
| 用户要求“展开讲”且当前策略为详细型 | +0.5 |
| 用户打断 TTS | -0.6 |
| 用户说“太长了/简短点” | -0.8 |
| 用户说“说重点” | -0.8 |
| 用户说“你先别执行” | -0.6 |

### 成本 reward

| 事件 | 分数 |
| --- | --- |
| 首响应超过 1.5 秒 | -0.2 |
| 首响应超过 3 秒 | -0.5 |
| 无必要上传图像 | -0.5 |
| 用户明确要看但策略跳过视觉 | -0.4 |
| 用户明确要看且视觉策略成功执行 | +0.1 |
| 无意义长回复 | -0.3 |

### 显式反馈

| 事件 | 分数 |
| --- | --- |
| 点赞 | +2.0 |
| 点踩 | -2.0 |

当前代码识别的显式反馈：

| feedback | 典型文本 | 默认分数 |
| --- | --- | --- |
| `positive` | “对”“不错”“继续” | +1.5 |
| `negative` | “不对”“理解错了” | -1.5 |
| `too_long` | “太长了”“说重点” | -0.7 |
| `need_detail` | “展开讲”“详细点” | -0.4 |

## 日志字段要求

自我进化依赖日志。至少需要：

- `session_id`
- `turn_id`
- `timestamp`
- `asr_text`
- `intent_type`
- `risk_level`
- `vision_needed`
- `history_len`
- `tool_policy_arm`
- `style_policy_arm`
- `memory_policy_arm`
- `vision_policy_arm`
- `model_policy_arm`
- `clarify_policy_arm`
- `proactive_policy_arm`
- `policy_decisions`
- `policy_decisions.*.algorithm`
- `policy_decisions.*.propensity`
- `tools_called`
- `tool_success`
- `latency_ms`
- `tokens_in`
- `tokens_out`
- `tts_chars`
- `user_interrupted_tts`
- `user_corrected`
- `explicit_feedback`
- `reward_task`
- `reward_style`
- `reward_cost`
- `reward_total`

## 实现顺序

1. 定义日志 schema。
2. 实现 JSONL log writer。
3. 在主链路记录基础 turn 事件。
4. 实现 reward rules。
5. 实现 Bandit 策略表。
6. 导出 DPO 偏好对。
7. 实现 reward engine。
8. 实现 policy store。
9. 实现 contextual epsilon-greedy Bandit。
10. 将 style、memory、vision、model、tool、clarify、proactive 接入 policy manager。
11. 增加导出轨迹和偏好对。
12. 最后再考虑 cloud sync。

## 验收标准

- 任意一个策略变化都能通过日志解释。
- reward component 可单独测试。
- 高风险 intent 不探索。
- 没有日志时不会更新策略。
- 策略更新失败不影响主语音链路。
