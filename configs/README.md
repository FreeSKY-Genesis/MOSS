# 配置目录

`configs/` 保存 MOSS 的运行配置。设计原则是：所有会随环境、硬件、模型、策略变化的参数，都应放在 YAML 或 `.env`，不要写死在代码里。

## 文件说明

| 文件 | 当前用途 | 状态 |
| --- | --- | --- |
| `dev.yaml` | 开发模式、缓存路径、上下文轮数、listen_mode、interrupt 开关 | 主链路使用中 |
| `audio.yaml` | 录音参数、VAD、wakeword_vad、interrupt_vad、语音唤醒词、STT、TTS | 主链路使用中 |
| `models.yaml` | LLM provider、模型名、API 地址、timeout、API key env 名、本地推理服务、端侧模型 artifact、post-training manifest 配置 | 主链路使用中 |
| `agent.yaml` | Agent 开关、LangGraph runtime、LangChain planner/记忆抽取、风格策略、工具配置 | 可用 |
| `vision.yaml` | 摄像头、图像预处理、VLM provider、触发词配置 | 可用 |
| `rewards.yaml` | reward 权重、contextual Bandit、多策略 RL policy 参数 | 可用 |
| `logging.yaml` | 日志路径、日志 schema、日志开关 | 可用 |
| `edge.yaml` | Orange Pi 板端配置预留 | 占位 |

## 当前主链路依赖

`moss/main.py` 当前会加载整个配置集合，但实际主链路主要依赖：

- `dev.paths.input_wav`
- `dev.paths.wake_wav`
- `dev.paths.tts_wav`
- `dev.runtime.max_turns`
- `dev.runtime.listen_mode`
- `dev.runtime.interrupt_enabled`
- `audio.recorder`
- `audio.vad`
- `audio.wakeword_vad`
- `audio.interrupt_vad`
- `audio.wakeword`
- `audio.stt`
- `audio.tts`
- `models.llm`
- `models.qwen`
- `models.local` / `models.ollama` / `models.llama_cpp`
- `models.edge_models`
- `models.post_training`

启用 Agent 时还会使用：

- `agent.agent.enabled`
- `agent.agent.runtime`
- `agent.react.max_tool_steps`
- `agent.guardrails`
- `agent.planner.provider`
- `agent.planner.fallback`
- `agent.style`
- `agent.memory`
- `agent.memory.extractor`
- `agent.tools`
- `rewards.rewards.weights`
- `rewards.explore_policy_order`
- `rewards.policies.*`

`agent.memory.extractor.write_on_tool_turn` 默认关闭，工具调用回合不会额外写长期记忆。
默认 `agent.planner.provider=llm` 且 `fallback=none`，行为和工具判断不回退旧关键词规则。

## RL 策略配置

`rewards.yaml` 当前包含这些策略：

| policy | 作用 | 默认 arm |
| --- | --- | --- |
| `style` | 回答长度 | `balanced` |
| `memory` | 是否读取长期事实/偏好 | `use_all` |
| `vision` | 是否沿用视觉调用、先问或跳过 | `planner_only` |
| `model` | 选择 `models.yaml` 中的 model profile | `default` |
| `tool` | 工具执行前的轻量策略 | `planner` |
| `clarify` | 不确定时是否追问 | `planner` |
| `proactive` | 主动性等级，当前主要记录和学习 | `low` |

每个 policy 都有 `enabled`、`contextual`、`policy_path`、`epsilon`、`min_count_before_explore`、`default_arm` 和 `arms`。`explore_policy_order` 控制单轮允许哪个 policy 探索；高风险任务不会探索。

`models.yaml` 的 `model_policies` 定义 `model` policy 的 profile。未配置字段继承 `llm` 默认值。

turn 日志会记录每个 policy decision 的 `algorithm` 和 `propensity`。这是参考工业 contextual bandit 的做法，便于后续做离线回放评估。

## 端侧模型配置

`models.yaml` 当前支持两类本地/端侧大模型配置：

| 配置 | 作用 | 说明 |
| --- | --- | --- |
| `local` / `ollama` / `llama_cpp` | 本地 OpenAI-compatible `chat/completions` 服务 | Python 进程不直接加载权重，只连接本地推理服务；`api_key_env` 可为空。 |
| `edge_models` | 端侧模型 artifact registry | 只记录 pre-trained 量化模型、post-trained adapter 的元数据和路径，不提交模型文件。 |
| `post_training` | 离线训练 manifest 导出配置 | 记录 SFT/DPO/LoRA/QLoRA 可用数据位置和输出策略，训练不在 Mac 主链路或 Orange Pi 端执行。 |

当前推荐边界：

- Mac 端可以用 Ollama 或 llama.cpp server 做本地模型 smoke。
- Orange Pi Zero 3 端只加载经过人工验收的小模型/量化模型，或继续使用云端 fallback。
- pre-trained 权重、GGUF、adapter 和真实训练数据都放在 `data/` 或外部模型目录，不提交到仓库。
- post-training 只导出 manifest 和偏好数据位置，真正训练放到云端或离线训练机器。

## 配置变更规则

- 新增 key 必须有默认值或明确错误信息。
- 硬件敏感参数必须写注释，例如 VAD threshold、chunk_ms、设备名。
- 密钥值不能放 YAML，只能放 `.env` 或系统环境变量。
- provider 的 API key 应配置为 env var 名称，而不是具体 key。
- 如果配置会影响脚本行为，应同步更新 `scripts/README.md`。

## 后续任务

1. 增加配置校验，避免运行时才 KeyError。
2. 区分 dev 和 edge 配置加载。
3. 为 tests 提供最小测试配置。
