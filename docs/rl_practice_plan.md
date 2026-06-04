# MOSS RL 实践路线

本文档专门回答一个问题：后续在 MOSS 项目里，哪些部分适合用 RL 实践，应该怎么做，哪些部分暂时不应该做。

结论先放前面：MOSS 已经从 **Bandit / Contextual Bandit** 开始实践 RL。当前不建议直接上 PPO，因为主链路还在 Mac 端验收阶段，reward 也还没有足够真实的用户反馈和任务完成信号。

## 给新同学的 5 分钟版本

MOSS 里的 RL 不是先训练一个大模型，而是先让系统学会做小决策。

一句话理解：

```text
系统每轮先选一个策略 -> 执行对话 -> 根据结果打分 -> 更新这个策略的历史表现 -> 下次更倾向选高分策略
```

当前已经跑起来的例子不再只有“回答长度选择”，而是多个低风险策略点：

```text
策略动作：style / memory / vision / model / tool / clarify / proactive
reward：成功、工具是否成功、延迟、是否用了记忆、显式反馈、视觉/模型/工具策略等规则分
更新方式：contextual epsilon-greedy Bandit
策略文件：data/memory/policies/*_bandit.json
离线对齐：DPO 偏好对 + post-training manifest，训练不在端侧执行
```

新同学只需要先记住四个词：

| RL 词 | 在 MOSS 里对应什么 |
| --- | --- |
| state/context | 当前任务信息，例如 intent、risk、是否视觉、历史长度。 |
| action/arm | 系统可选策略，例如 brief、balanced、detailed。 |
| reward | 本轮得分，例如成功 +1、工具失败 -0.5、延迟扣分。 |
| policy | 记录每个 arm 表现的策略表，例如 `style_bandit.json`。 |

当前代码链路：

```text
moss/agent/controller.py
  -> _select_style_arm()
  -> moss/evolve/policy_manager.py
  -> moss/evolve/bandit.py
  -> moss/agent/style_policy.py
  -> memory/vision/model/tool/clarify/proactive policy guard
  -> LLM 回复
  -> _finalize_turn()
  -> moss/evolve/reward_engine.py
  -> bandit.update()
  -> data/memory/policies/style_bandit.json
```

快速验证命令：

```bash
python3 scripts/run_dev.py
python3 scripts/sync_policy.py
python3 scripts/export_logs.py
python3 -m pytest -q
```

## 第一批最适合落地的 RL 任务

如果目标是让别人最快上手，建议按下面顺序做。每个任务都能独立验收，不需要一次性做完完整 RL 系统。

| 优先级 | 任务 | 为什么先做 | 推荐算法 | 预计改动 |
| --- | --- | --- | --- | --- |
| P0 | 显式用户反馈 reward | 最直接改善 reward 质量 | 规则 reward | 已接入关键词反馈识别和 reward component；真实反馈分布待调。 |
| P1 | 回答风格 Contextual Bandit | 在现有 Bandit 上升级，改动小 | Contextual Bandit | 已按 context key 分桶保存 style arm 价值。 |
| P2 | 记忆使用策略 | 影响回答质量明显，风险可控 | Contextual Bandit | 已在回答前选择 no_memory/preferences/facts/all。 |
| P3 | VLM 调用策略 | 视觉成本高，适合学“什么时候看” | Contextual Bandit + 规则 | 已接入 planner_only/ask/no_vision/prefer arm；真实 VLM 长链路待验收。 |
| P4 | 模型选择策略 | 能实践质量/成本/延迟权衡 | Contextual Bandit | 已以 model profile 为 action；真实多 provider 成本/质量数据待收集。 |
| P5 | 端侧模型 post-training workflow | 把 RLHF/DPO 数据工程链路接上，但不在端侧训练 | DPO/SFT/LoRA/QLoRA 离线训练 | 已能导出 post-training manifest；真实训练和 adapter 上线待人工验收。 |

下一步最推荐继续打磨 P0：显式用户反馈 reward。当前只是关键词规则，后续要用真实用户反馈和日志分布调权重。

### P0：显式用户反馈 reward

目标：

```text
用户说“这个回答好/对/不错” -> reward 加分
用户说“不对/你理解错了” -> reward 扣分
用户说“太长了/说重点” -> 当前 detailed 或 balanced 策略扣分
用户说“展开讲/详细点” -> 当前 brief 策略扣分，detailed 策略加分
```

当前已新增字段：

```text
explicit_feedback: positive / negative / too_long / need_detail / none
```

已改动位置：

| 文件 | 改动 |
| --- | --- |
| `moss/evolve/feedback.py` | 轻量 feedback classifier。 |
| `moss/logging/schemas.py` | turn 日志增加 `explicit_feedback` 和 policy arms。 |
| `moss/evolve/reward_rules.py` | 增加反馈相关权重。 |
| `moss/evolve/reward_engine.py` | 把反馈转成 reward component。 |
| `configs/rewards.yaml` | 增加 `explicit_positive`、`explicit_negative`、`explicit_too_long`、`explicit_need_detail` 权重。 |
| `tests/test_reward_engine.py` | 覆盖正反馈、负反馈、视觉策略等 component。 |

验收标准：

```text
正反馈会提高 reward_total。
负反馈会降低 reward_total。
reward 日志中能看到 feedback component。
不需要真实 API key、麦克风、摄像头即可跑单测。
```

推荐测试命令：

```bash
python3 -m pytest tests/test_reward_engine.py -q
python3 -m pytest -q
```

### P1：回答风格 Contextual Bandit

目标：

当前已经不是全局 Bandit：

```text
按 intent/risk/vision/history bucket 生成 context_key。
```

当前上下文分桶示例：

```text
chat|low      -> brief 可能最好
qa|low        -> balanced 可能最好
vision|medium -> balanced 可能最好
technical|low -> detailed 可能最好
```

最小上下文 key：

```text
context_key = f"{intent_type}|{risk_level}"
```

建议改动位置：

| 文件 | 改动 |
| --- | --- |
| `moss/evolve/policy_store.py` | 已支持按 `context_key` 存不同 arms。 |
| `moss/evolve/bandit.py` | `select()` 和 `update()` 已接收 `context_key`。 |
| `moss/evolve/policy_manager.py` | 负责构造 context、单轮探索约束和统一更新。 |
| `moss/agent/controller.py` | Agent 主流程接入 policy manager。 |
| `configs/rewards.yaml` | 已增加各 policy 的 contextual 开关。 |
| `tests/test_bandit.py` | 覆盖不同 context 下 value 独立更新。 |

策略文件目标结构可以是：

```json
{
  "default_arm": "balanced",
  "contexts": {
    "chat|low": {
      "brief": {"count": 4, "value": 0.8},
      "balanced": {"count": 2, "value": 0.7},
      "detailed": {"count": 1, "value": 0.5}
    },
    "vision|medium": {
      "brief": {"count": 1, "value": 0.2},
      "balanced": {"count": 5, "value": 1.1},
      "detailed": {"count": 2, "value": 0.9}
    }
  }
}
```

验收标准：

```text
同一个 arm 在不同 context 下 value 可以不同。
高风险 context 仍使用默认 arm，不探索。
旧策略文件不存在时能自动初始化。
```

### P2：记忆使用策略

当前已接入：

不再每轮都默认塞所有记忆，而是由 memory policy 决定本轮怎么用记忆。

动作：

```text
no_memory
use_preferences
use_facts
use_all
```

最小落地方式：

```text
先不接真实用户反馈，只用规则 reward：
- 如果用了记忆且本轮成功：小幅加分
- 如果用了记忆但延迟明显增加：扣分
- 如果用户说“我不是这个意思”：扣分
```

已改动位置：

| 文件 | 改动 |
| --- | --- |
| `moss/agent/controller.py` | `_build_memory_context()` 已按 memory arm 读取事实/偏好。 |
| `moss/memory/*` | 保持现有读写接口，Bandit 不直接碰存储细节。 |
| `moss/logging/schemas.py` | 已增加 `memory_arm`。 |
| `configs/rewards.yaml` | 已增加 memory policy 配置。 |

验收标准：

```text
可以在日志里看到本轮 memory_policy_arm。
不同 memory arm 的 reward 能被记录和更新。
记忆策略失败不影响主回答。
```

### P3：VLM 调用策略

当前已接入：

学习什么时候沿用 planner、什么时候先问、什么时候不看、什么时候倾向视觉。

动作：

```text
planner_only
ask_before_vision
no_vision
prefer_vision
```

最小落地方式：

```text
先使用 fake VLM，不直接烧真实 API。
只在 low/medium 风险下探索。
涉及隐私或不确定画面时强制 ask_before_vision。
```

已改动位置：

| 文件 | 改动 |
| --- | --- |
| `moss/agent/controller.py` | 通过 `_apply_vision_policy()` 对 planner 视觉决策做 guard。 |
| `moss/agent/tools/camera_describe.py` | 保持工具执行，不放策略逻辑。 |
| `moss/logging/schemas.py` | 已增加 `vision_arm`。 |
| `configs/rewards.yaml` | 已增加 vision policy 配置。 |

验收标准：

```text
没有视觉请求时不上传图片。
fake VLM 下能完整跑策略选择和 reward。
真实 VLM 失败不会导致主链路崩溃。
```

## 当前状态

当前已经实现的是多策略最小在线 RL 闭环：

```text
选择多个策略 arm；每轮只允许一个 policy 探索
  -> 执行一轮对话
  -> 根据规则计算 reward
  -> 更新各 policy arm 的平均价值
  -> 下一轮影响策略选择
```

当前实现位置：

| 文件 | 作用 |
| --- | --- |
| `moss/evolve/reward_engine.py` | 根据本轮结果计算 reward。 |
| `moss/evolve/bandit.py` | epsilon-greedy Bandit 策略选择和更新。 |
| `moss/evolve/policy_store.py` | 把策略状态保存到本地 JSON。 |
| `moss/evolve/policy_manager.py` | 多 policy 选择、context key 和单轮探索约束。 |
| `moss/evolve/feedback.py` | 显式用户反馈识别。 |
| `moss/evolve/preference_builder.py` | 从日志构造 DPO 偏好对。 |
| `moss/evolve/post_training.py` | 根据模型 registry 和偏好对导出 post-training manifest。 |
| `moss/llm/model_registry.py` | 记录 pre-trained 量化模型和 post-trained adapter artifact 元数据。 |
| `moss/agent/controller.py` | 在 Agent 主流程里选择策略、记录日志、计算 reward、更新 Bandit。 |
| `configs/rewards.yaml` | reward 权重和 Bandit arms 配置。 |

当前 Bandit policy 包括：

| policy | 当前 arms |
| --- | --- |
| style | `brief` / `balanced` / `detailed` |
| memory | `no_memory` / `use_preferences` / `use_facts` / `use_all` |
| vision | `planner_only` / `ask_before_vision` / `no_vision` / `prefer_vision` |
| model | `default` / `fast` / `strong` |
| tool | `planner` / `tool_safe` / `tool_fast` / `tool_minimal` / `ask_first` |
| clarify | `planner` / `ask_when_uncertain` / `direct_when_low_risk` |
| proactive | `low` / `medium` / `high` |

当前 reward 来自规则：

```yaml
turn_success: 1.0
tool_success: 0.4
tool_failure: -0.5
error: -1.0
latency_penalty_per_second: -0.03
memory_used: 0.1
```

这不是最终形态。它的价值是先把 RL 工程闭环跑起来，后续再逐步接入真实用户反馈、任务结果和成本信号。

## 工业界参考实现与 MOSS 映射

MOSS 的 RL 不应照搬大规模推荐系统或 LLM 训练平台，而是借鉴其中适合边缘 Agent 的工程形态。

| 工业界做法 | 公开参考 | MOSS 采用方式 | 当前状态 |
| --- | --- | --- | --- |
| Contextual Bandit 做在线策略选择 | Microsoft Vowpal Wabbit、Azure AI Personalizer 都以 context/action/reward 为核心抽象；Azure Personalizer 已退休，但模式仍适合小决策。 | `RLPolicyManager` 生成 context key，`EpsilonGreedyBandit` 选择 arm，日志记录 `propensity` 供离线评估。 | 已接入最小版。 |
| 记录 action probability 供离线评估 | 工业 bandit 常记录 propensity，用 IPS/DR 等方法回放评估新策略。 | turn 日志的 `policy_decisions` 中记录 `algorithm` 和 `propensity`。 | 已接入字段；IPS/DR 评估脚本待做。 |
| 多策略但单变量探索 | 推荐/广告系统通常隔离实验变量，避免同一 reward 同时归因到多个变化。 | `explore_policy_order` 保证每轮最多一个 policy 探索，其它 policy 用默认或 best arm。 | 已接入。 |
| 显式/隐式反馈共同构造 reward | RLHF、推荐排序和客服系统都会融合显式反馈、任务成功、延迟、成本。 | `RewardEngine` 拆成 turn/tool/memory/latency/feedback/vision/model/tool_policy components。 | 已接入规则版。 |
| 偏好对导出做离线对齐 | OpenAI InstructGPT 使用人类偏好训练 reward model 并做 PPO；DPO 直接用 chosen/rejected 偏好对优化模型。 | `preference_builder.py` 只导出 chosen/rejected，供云端或离线环境人工复核后训练。 | 已导出，不在端侧训练。 |
| SFT/DPO/LoRA/QLoRA 离线训练链路 | 工业 LLM 团队通常把训练数据、base model、adapter、评测结果和上线版本分开管理。 | `edge_models` 记录 base artifact 和 adapter 元数据，`export_post_training.py` 导出 manifest；训练和评测在外部执行。 | 已接入 manifest；训练未实现。 |
| RL 平台化和模拟器 | Meta ReAgent、Google RecSim 强调离线回放、仿真和安全 guard。 | MOSS 暂不做重平台，只保留可回放日志、策略表和 guard；未来可加离线评估脚本。 | 部分具备基础数据。 |
| 高风险动作规则优先 | 工业系统通常把支付、删除、发送等动作放在规则和人工确认前置层，不交给探索策略。 | `risk_level=high` 固定默认 arm，不探索；工具 confirmation guard 仍由代码强制。 | 已接入。 |
| ReAct / LangGraph Agent 编排 | 工业 Agent 常用显式状态图或 Reason-Act-Observe 轨迹组织工具调用。 | 默认 `langgraph` runtime；可选 `react` runtime，最多一次工具调用并复用 guard/logging/reward。 | 已接入受控版。 |

参考资料：

- OpenAI InstructGPT 论文：https://arxiv.org/abs/2203.02155
- Direct Preference Optimization：https://arxiv.org/abs/2305.18290
- Hugging Face TRL：https://huggingface.co/docs/trl/
- Hugging Face PEFT：https://huggingface.co/docs/peft/
- Ollama OpenAI compatibility：https://ollama.readthedocs.io/en/openai/
- llama.cpp server：https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- Vowpal Wabbit Contextual Bandits：https://vowpalwabbit.org/docs/vowpal_wabbit/python/latest/tutorials/python_Contextual_bandits_and_Vowpal_Wabbit.html
- Azure AI Personalizer 文档：https://learn.microsoft.com/azure/ai-services/personalizer/
- Meta ReAgent：https://github.com/facebookresearch/ReAgent
- Google RecSim：https://github.com/google-research/recsim
- Netflix Artwork Personalization：https://netflixtechblog.com/artwork-personalization-c589f074ad76
- ReAct 论文：https://arxiv.org/abs/2210.03629
- LangGraph 文档：https://langchain-ai.github.io/langgraph/

## RL 可以做哪些部分

### 1. 回答风格策略

状态：当前已实现最小版。

目标：

- 学习用户更喜欢短回答、适中回答还是详细回答。
- 后续学习是否先给结论、是否列步骤、是否主动给下一步。

可选动作：

```text
brief
balanced
detailed
```

后续可扩展：

```text
answer_first
steps_first
ask_before_detail
proactive_next_step
```

推荐算法：

- 先使用 Multi-Armed Bandit。
- 稳定后扩展到 Contextual Bandit。

上下文特征：

```text
intent_type
history_len
user_prefers_brief
recent_interrupt_rate
last_user_feedback
```

reward 信号：

```text
用户没有打断
用户说“对”“不错”“继续”
用户说“太长了”“说重点”
用户重复追问
本轮延迟
```

为什么适合先做：

- 动作空间小。
- 风险低。
- 失败成本低。
- 策略变化容易解释。

### 2. 是否使用记忆

状态：当前记忆系统已实现框架，但记忆使用策略还没有 RL。

目标：

- 决定当前回答是否应该引入长期事实记忆或偏好记忆。
- 避免每轮都塞记忆导致回复变长、变慢、甚至答偏。

可选动作：

```text
no_memory
use_preferences_only
use_facts_only
use_facts_and_preferences
```

推荐算法：

- Contextual Bandit。

上下文特征：

```text
intent_type
query_has_preference_word
query_mentions_past
memory_count
history_len
recent_memory_helpful_rate
```

reward 信号：

```text
用户确认回答正确
用户说“你还记得”
用户说“我不是这个意思”
回答延迟增加
回复长度过长
```

风险：

- 记忆可能过期。
- 记忆可能和当前指令冲突。
- 记忆可能包含敏感内容。

保护规则：

- 当前明确指令永远优先于历史记忆。
- 敏感记忆不参与检索。
- 高隐私问题不做探索。

### 3. 是否调用 VLM

状态：视觉框架已实现，VLM backend 当前为 `chat_completions`，真实调用待持续验收。

目标：

- 学习什么时候应该开摄像头、什么时候不应该。
- 控制视觉调用成本、延迟和隐私风险。

可选动作：

```text
planner_only
ask_before_vision
no_vision
prefer_vision
```

后续可扩展：

```text
capture_one_frame
capture_burst
lower_resolution
higher_resolution
```

推荐算法：

- Contextual Bandit。
- 高隐私场景用规则，不允许探索。

上下文特征：

```text
intent_type
vision_keywords_matched
risk_level
camera_available
last_vlm_latency
last_vlm_success
image_size_bucket
```

reward 信号：

```text
VLM 调用成功
用户确认图片描述正确
用户说“不用看”
VLM 延迟过高
无必要视觉调用
```

保护规则：

- 默认不常开视频。
- 只按需抓帧。
- 用户没有明确视觉需求时不上传图片。
- 涉及隐私画面时优先追问确认。

### 4. 模型选择策略

状态：当前 LLM 支持 Qwen、OpenAI Responses 和本地 OpenAI-compatible `chat/completions` provider；实际默认是 Qwen。

目标：

- 根据任务难度、延迟要求和成本选择不同模型。

可选动作：

```text
default
fast
strong
local
```

实际名字应以 `configs/models.yaml` 为准，不要在策略代码里硬编码模型名。

推荐算法：

- Contextual Bandit。
- 离线评估集辅助。

上下文特征：

```text
intent_type
prompt_length
history_len
requires_reasoning
requires_vision
last_provider_latency
recent_provider_error_rate
```

reward 信号：

```text
任务成功
用户纠正次数
响应延迟
API 错误率
成本
```

风险：

- 只用延迟做 reward 会让系统偏向低质量模型。
- 只用成功做 reward 又可能导致成本失控。
- 端侧小模型可能在延迟、内存和能力上不稳定，未验收前只能作为可选 profile。

建议 reward：

```text
R = task_success - latency_penalty - cost_penalty - error_penalty
```

### 4.1 端侧模型与 post-training workflow

状态：当前已实现配置和导出接口，不执行训练。

目标：

- 把 pre-trained 量化模型、post-trained adapter、偏好对和策略日志串成可审计的数据链路。
- 支持未来在云端或离线训练机器做 SFT、DPO、LoRA、QLoRA。
- 端侧只加载经过人工验收的量化模型或 adapter，不在 Orange Pi 上训练。

当前工程入口：

| 文件 | 作用 |
| --- | --- |
| `configs/models.yaml` | `edge_models` 记录 `pretrained_quantized` 和 `post_trained_adapter` artifact；`post_training` 记录训练数据和导出目录。 |
| `moss/llm/model_registry.py` | 读取 active artifact 和模型元数据。 |
| `moss/evolve/post_training.py` | 生成 post-training manifest。 |
| `scripts/export_post_training.py` | 导出 `data/exports/post_training/post_training_manifest.json`。 |

推荐离线路径：

```text
turn/tool/reward 日志
  -> scripts/export_logs.py
  -> DPO chosen/rejected 偏好对
  -> scripts/export_post_training.py
  -> 云端或离线机器执行 SFT/DPO/LoRA/QLoRA
  -> 人工评测 adapter
  -> 更新 edge_models artifact metadata
  -> 小范围启用 model policy 的 local arm
```

验收标准：

- manifest 能说明 base artifact、偏好对数量、目标 runtime 和输出策略。
- 训练环境、训练参数、adapter 版本和评测结果必须在外部训练记录中留档。
- adapter 未人工验收前保持 `enabled: false`。

### 5. 工具选择策略

状态：当前已有 Planner、Executor 和第一批工具。

目标：

- 学习什么时候直接回答，什么时候调用工具，什么时候先追问。

可选动作：

```text
direct_answer
ask_clarification
call_tool
```

工具级动作：

```text
system_status
note
reminder
camera_describe
weather
web_search
```

推荐算法：

- 低风险工具：Contextual Bandit。
- 中高风险工具：规则优先，Bandit 只能在安全范围内调参数。
- 高风险动作：不允许 RL 探索。

上下文特征：

```text
intent_type
tool_name_candidate
risk_level
tool_enabled
recent_tool_success_rate
network_available
user_confirmation_available
```

reward 信号：

```text
工具成功
工具失败
用户是否满意
是否多余调用
是否需要二次修正
```

保护规则：

- 删除、发送、支付、执行命令、修改配置等动作不能交给 RL 探索。
- 高风险动作必须显式确认。
- 工具参数必须经过校验。

### 6. 澄清问题策略

状态：当前 unknown intent 会追问，但没有学习策略。

目标：

- 学习什么时候应该直接回答，什么时候应该问一个澄清问题。

可选动作：

```text
answer_now
ask_clarification
answer_with_assumption
```

推荐算法：

- Contextual Bandit。

上下文特征：

```text
intent_confidence
asr_confidence
query_length
missing_slots
risk_level
```

reward 信号：

```text
用户继续补充信息
用户表示“对”
用户表示“你没听懂”
用户重复原问题
```

注意：

- ASR 置信度低时，澄清通常比瞎答更安全。
- 高风险任务缺参数时必须澄清。

### 7. TTS 和交互节奏策略

状态：当前已有 TTS 和可打断播放，交互策略还没有 RL。

目标：

- 学习更适合用户的语音回复节奏。

可选动作：

```text
short_tts
normal_tts
split_into_segments
summary_then_detail
```

推荐算法：

- Multi-Armed Bandit 或 Contextual Bandit。

上下文特征：

```text
reply_length
intent_type
recent_interrupt_rate
user_prefers_brief
time_of_day
```

reward 信号：

```text
用户是否打断
用户是否要求重复
用户是否要求简短
用户是否听完整段
```

### 8. 图片预处理策略

状态：当前图像预处理支持 `pillow` 压缩、尺寸限制和大小限制。

目标：

- 在 VLM 准确率、延迟和上传大小之间取平衡。

可选动作：

```text
jpeg_quality_60
jpeg_quality_80
max_width_640
max_width_1024
```

推荐算法：

- Contextual Bandit。
- 先做离线评估，再小范围在线探索。

上下文特征：

```text
camera_resolution
image_size
vlm_latency
vision_task_type
```

reward 信号：

```text
VLM 描述准确
上传大小
API 延迟
API 错误
```

风险：

- 压缩过度会损失识别能力。
- 分辨率过高会增加成本和延迟。

### 9. 搜索和外部信息策略

状态：当前 `weather` 和 `web_search` 还没有真实 provider。

目标：

- 学习什么时候需要联网，什么时候用模型知识直接答。

可选动作：

```text
no_search
search_once
ask_before_search
```

推荐算法：

- Contextual Bandit。

上下文特征：

```text
query_has_latest
query_time_sensitive
intent_type
network_available
recent_search_success_rate
```

reward 信号：

```text
答案是否过时
搜索是否成功
用户是否追问来源
延迟和成本
```

保护规则：

- 需要最新事实的问题优先联网或明确说明不确定。
- 高风险建议，例如医疗、法律、金融，不能只靠 Bandit 决定是否搜索。

## 推荐算法路线

### 阶段 1：Multi-Armed Bandit

适合：

- 回答长度。
- TTS 长短。
- 是否主动给下一步。

特点：

- 不看上下文。
- 实现简单。
- 适合低风险小动作空间。

目标：

- 把在线选择、日志、reward、策略更新跑稳定。

### 阶段 2：Contextual Bandit

适合：

- 是否用记忆。
- 是否调用 VLM。
- 是否联网搜索。
- 模型选择。
- 工具选择。

特点：

- 看当前上下文特征。
- 不做长程多步 credit assignment。
- 比 PPO 简单很多，但比普通 Bandit 更贴近真实任务。

建议先做离散上下文：

```text
intent_type=vision
risk_level=low
history_len_bucket=short
recent_interrupt_rate=high
```

不要一开始就上复杂神经网络策略。

### 阶段 3：离线偏好学习

适合：

- 改进回答风格。
- 改进 prompt family。
- 后续训练小模型或 adapter。

当前已预留：

```text
scripts/export_logs.py
data/exports/preference_pairs/dpo_pairs.json
```

推荐方式：

- 先用 reward 自动生成候选偏好对。
- 再人工抽样复核。
- 之后再考虑 DPO/LoRA。

注意：

- DPO 是离线训练，不是当前 Mac/Orange Pi 主链路内的在线 RL。
- DPO 数据质量取决于 reward 和日志质量。

### 阶段 4：再评估 PPO 是否值得做

当前不建议做 PPO。

原因：

- reward 还不够可靠。
- 系统动作大多是离散策略选择，不需要 PPO。
- PPO 调参复杂，容易把主链路搞不稳定。
- Orange Pi 不适合端侧重型训练。

只有满足以下条件后，才考虑 PPO 或类似方法：

- 有大量高质量交互轨迹。
- reward 已经过人工校准。
- 有稳定离线评估集。
- 有云端训练环境。
- 策略上线前有回放评估和回滚机制。

## Reward 应该怎么扩展

当前 reward 只覆盖基础工程信号。后续应扩展为四类：

```text
R = R_task + R_style + R_cost + R_safety
```

### 任务 reward

关注任务是否完成：

```text
工具成功
用户确认完成
用户没有重复纠错
没有遗漏必要工具
```

### 风格 reward

关注用户是否喜欢表达方式：

```text
用户说“太长了”
用户说“展开讲”
用户是否打断 TTS
用户是否继续追问
```

### 成本 reward

关注延迟、API 成本和资源消耗：

```text
响应时间
是否调用 VLM
是否联网搜索
token 数
图片大小
```

### 安全 reward

关注是否越权或冒险：

```text
是否执行高风险动作
是否缺少确认
是否泄露敏感信息
是否无必要上传图片
```

安全项不应只靠扣分解决。高风险动作应先被规则拦住。

## 风险等级设计

当前代码里风险等级还很简单：

```text
low: 默认大多数问答和聊天
medium: note/reminder
high: 代码已支持，但 Planner 还没有真正分类
```

后续建议：

| 风险等级 | 例子 | RL 策略 |
| --- | --- | --- |
| low | 回答风格、是否简短、普通问答 | 可以探索。 |
| medium | 记笔记、提醒、联网搜索、拍照描述 | 小范围探索，必要时确认。 |
| high | 删除、发送、支付、执行命令、修改配置、上传隐私数据 | 不探索，规则优先，必须确认。 |

Bandit 遇到 `risk_level=high` 时应使用默认安全策略，不做探索。

## 需要补的日志字段

想把 RL 做好，日志比算法更重要。后续至少补齐：

```text
intent_type
risk_level
style_arm
tool_policy_arm
memory_policy_arm
vision_policy_arm
model_policy_arm
tool_success
vlm_used
memory_used
latency_ms
tokens_in
tokens_out
tts_chars
user_interrupted_tts
user_corrected
explicit_feedback
reward_components
reward_total
```

每次策略变化必须能回答：

```text
为什么选了这个 arm？
当时上下文是什么？
这次 reward 为什么高或低？
策略文件怎么被更新？
```

## 建议实现顺序

### 第一步：把当前 Bandit 跑稳定

目标：

- 确认 `brief/balanced/detailed` 会被选择和更新。
- 确认 `style_bandit.json` 正常变化。
- 确认 reward 日志能解释策略变化。

验收：

```bash
python3 scripts/run_dev.py
python3 scripts/sync_policy.py
python3 scripts/export_logs.py
```

### 第二步：增加显式用户反馈

目标：

- 用户可以说“这个回答好”“这个不对”“太长了”“展开讲”。
- 把这些反馈写入日志和 reward。

推荐先做：

```text
positive_feedback
negative_feedback
too_long
need_more_detail
```

### 第三步：做 Contextual Bandit

目标：

- 不再只学全局最好的回答长度。
- 学不同场景下不同策略。

先接入这些上下文：

```text
intent_type
risk_level
memory_used
vision_needed
history_len_bucket
```

### 第四步：扩展到记忆使用策略

目标：

- 学会什么时候用记忆，什么时候不用。

动作：

```text
no_memory
use_preferences
use_facts
use_all
```

### 第五步：扩展到 VLM 调用策略

目标：

- 学会什么时候拍照，什么时候先追问，什么时候不调用视觉。

动作：

```text
no_vision
ask_before_vision
use_vision_once
```

### 第六步：扩展到模型选择策略

目标：

- 在质量、延迟和成本之间学习取舍。

动作由配置决定，不在代码中硬编码。

### 第七步：导出偏好数据做 DPO

目标：

- 用真实日志构造 chosen/rejected。
- 人工复核后再做离线训练。

注意：

- DPO 不替代 Bandit。
- Bandit 优化在线策略。
- DPO 优化模型或 prompt family。

## 新增一个 RL 策略的统一落地模板

后续无论做记忆策略、视觉策略、模型选择策略，建议都按同一个模板落地，避免每个策略各写一套。

### 第 1 步：定义 policy scope

先写清楚这个策略管什么，不管什么。

示例：

```text
policy_scope: memory_usage
负责：本轮是否把长期记忆/偏好记忆放进 LLM 上下文。
不负责：记忆如何写入、记忆如何删除、敏感记忆过滤。
```

### 第 2 步：定义 arms

arm 必须是少量、离散、可解释动作。

好例子：

```text
no_memory
use_preferences
use_facts
use_all
```

坏例子：

```text
让模型自由决定怎么用记忆
生成任意工具参数
自动修改系统 prompt
```

### 第 3 步：定义 context

先用离散特征，不要一开始上复杂模型。

示例：

```text
intent_type=qa
risk_level=low
history_len_bucket=short
```

建议实现成稳定字符串：

```text
qa|low|short
```

### 第 4 步：定义 reward component

每个策略必须有自己的 reward component，不能只看总分。

示例：

```text
memory_helpful: +0.2
memory_unhelpful: -0.4
memory_latency_penalty: -0.05
```

### 第 5 步：接入日志

日志必须能解释策略变化。至少记录：

```text
policy_scope
context_key
selected_arm
selection_reason
reward_total
reward_components
```

如果日志里看不出为什么更新，就不要上线策略更新。

### 第 6 步：接入策略存储

策略状态必须可复现、可查看、可删除重来。

建议路径：

```text
data/memory/policies/<policy_scope>.json
```

示例：

```text
data/memory/policies/style_bandit.json
data/memory/policies/memory_bandit.json
data/memory/policies/vision_bandit.json
```

### 第 7 步：加测试

至少覆盖：

```text
冷启动选择
epsilon 探索
best arm 选择
高风险默认策略
reward 更新
不同 context 独立更新
策略文件不存在时初始化
```

### 第 8 步：加配置

所有 arms、路径、epsilon、默认 arm 都放到 YAML。

示例：

```yaml
memory_bandit:
  enabled: false
  policy_path: "data/memory/policies/memory_bandit.json"
  epsilon: 0.1
  default_arm: "use_preferences"
  arms:
    - "no_memory"
    - "use_preferences"
    - "use_facts"
    - "use_all"
```

### 第 9 步：写验收命令

每个 RL 功能完成时都要能回答：

```text
怎么开启？
怎么运行？
怎么看策略状态？
怎么导出日志？
怎么关闭或回滚？
```

## 快速上手任务拆分

下面这些任务适合分给不同人并行做。

| 任务 | 输入 | 输出 | 验收 |
| --- | --- | --- | --- |
| 反馈识别 | 用户文本 | `explicit_feedback` | 单测覆盖正负反馈。 |
| reward 扩展 | feedback + turn result | reward components | `test_reward_engine.py` 通过。 |
| 日志字段扩展 | turn event | JSONL 新字段 | 日志不泄露 key，不影响主链路。 |
| Contextual Bandit store | context + arm + reward | 分 context 的 policy JSON | `test_bandit.py` 覆盖不同 context。 |
| memory policy | user_text + memory store | memory arm + context | 日志可见 `memory_policy_arm`。 |
| vision policy | intent + trigger result | vision arm | fake VLM 下可跑通。 |

建议第一个落地 PR：

```text
显式用户反馈 -> reward component -> 日志字段 -> 单元测试
```

原因：

- 不需要真实硬件。
- 不需要真实模型 API。
- 能直接提升 reward 质量。
- 后续所有 Bandit 都会受益。

## 不建议现在做的事

- 不要把 PPO 放进 Mac 端主链路。
- 不要在 Orange Pi 上训练模型。
- 不要让 RL 自动执行高风险动作。
- 不要让 reward 只看回复是否短或是否快。
- 不要没有日志就更新策略。
- 不要让模型自己随意改系统 prompt 并立即上线。
- 不要把真实用户隐私、图片、音频或 API key 导出到训练数据。

## 最小可复现实验

建议先做一个最小实验，验证当前 RL 闭环：

1. 开启 `agent.enabled`、`rewards.enabled`、`bandit.enabled`。
2. 连续问 20-50 个低风险问题。
3. 每轮记录 `style_arm`、`latency_ms`、`reward_total`。
4. 运行 `python3 scripts/sync_policy.py` 查看 arm 价值。
5. 运行 `python3 scripts/export_logs.py` 导出指标和偏好对。
6. 人工检查 reward 是否符合直觉。

成功标准：

- 每个 arm 至少被试过。
- reward component 能解释总分。
- 策略文件有变化。
- 高风险任务不会被探索。
- 主语音链路没有因为策略更新失败而中断。
