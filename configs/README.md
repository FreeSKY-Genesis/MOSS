# 配置目录

`configs/` 保存 MOSS 的运行配置。设计原则是：所有会随环境、硬件、模型、策略变化的参数，都应放在 YAML 或 `.env`，不要写死在代码里。

## 文件说明

| 文件 | 当前用途 | 状态 |
| --- | --- | --- |
| `dev.yaml` | 开发模式、缓存路径、上下文轮数、监听模式、打断开关 | 主链路使用中 |
| `audio.yaml` | 录音参数、VAD、wakeword_vad、interrupt_vad、语音唤醒词、STT、TTS | 主链路使用中 |
| `models.yaml` | LLM 服务提供方、模型名、API 地址、超时、API key 环境变量名、本地推理服务、端侧模型产物、训练后流程清单配置 | 主链路使用中 |
| `agent.yaml` | Agent 开关、LangGraph 运行时、LangChain 规划器/记忆抽取、风格策略、工具配置 | 可用 |
| `vision.yaml` | 摄像头、图像预处理、VLM 服务提供方、触发词配置 | 可用 |
| `rewards.yaml` | 奖励权重、上下文 Bandit、多策略 RL 参数 | 可用 |
| `logging.yaml` | 日志路径、日志结构、日志开关 | 可用 |
| `edge.yaml` | Orange Pi 板端配置预留 | 占位 |

## 当前主链路依赖

`moss/main.py` 当前会加载整个配置集合，但实际主链路主要依赖：

- `dev.paths.input_wav`
- `dev.paths.wake_wav`
- `dev.paths.tts_wav`
- `dev.runtime.max_turns`
- `dev.runtime.listen_mode`
- `dev.runtime.interrupt_enabled`
- `dev.runtime.summary`
- `audio.recorder`
- `audio.vad`
- `audio.wakeword_vad`
- `audio.interrupt_vad`
- `audio.wakeword`
- `audio.stt`
- `audio.tts`
- `models.llm`
- `models.qwen`
- `models.openai`
- `models.local` / `models.ollama` / `models.llama_cpp`
- `models.edge_models`
- `models.post_training`

启用 Agent 时还会使用：

- `agent.agent.enabled`
- `agent.agent.runtime`
- `agent.agent.confirmation_ttl_seconds`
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

## 音频唤醒和监听配置

`audio.yaml` 中的主 VAD、唤醒 VAD 和打断 VAD 分别控制不同阶段，不应混用：

| 字段 | 说明 | 默认 |
| --- | --- | --- |
| `audio.vad.max_record_seconds` | 用户正式说话时单次最长录音时间。 | `100` |
| `audio.vad.max_wait_seconds` | 未唤醒状态下等待用户开口的默认时间。 | `30` |
| `audio.wakeword.session_idle_timeout_seconds` | 唤醒后保持已唤醒状态的静默窗口；超过后重新要求唤醒。 | `300` |
| `audio.wakeword.keyword` | 默认唤醒词；STT 结果句子中包含该词即可唤醒。 | `moss` |

`wakeword_vad` 只用于录制唤醒词短音频；`interrupt_vad` 只用于播放期间打断检测。

## 会话摘要配置

`dev.runtime.summary` 控制当前 session 的滚动摘要。开启后，主链路或 Agent
会在对话超过阈值时，用 LLM 将早期对话和旧摘要合并成新的摘要，并只保留最近若干轮原文。

| 字段 | 说明 | 默认 |
| --- | --- | --- |
| `enabled` | 是否启用当前 session 摘要。 | `true` |
| `provider` | 摘要提供方；当前只支持 `llm`。 | `llm` |
| `trigger_turns` | 当前原文消息达到多少轮后触发摘要。 | `12` |
| `trigger_chars` | 当前原文消息字符数超过多少后触发摘要。 | `6000` |
| `keep_recent_turns` | 摘要后保留最近多少轮原文。 | `6` |
| `max_chars` | 滚动摘要最大字符数。 | `1200` |
| `temperature` | 摘要 LLM 温度，建议保持确定性。 | `0.0` |
| `max_tokens` | 摘要 LLM 最大输出 token。 | `512` |
| `fail_open` | 摘要失败时是否继续主链路并只保留最近窗口。 | `true` |

会话摘要不是长期记忆，不会写入 `data/memory/memory.jsonl`。长期事实和偏好仍由
`agent.memory` 的记忆抽取器决定是否写入。

## Agent 工具配置

`agent.yaml` 中的 `tools` 控制 Agent 可调用工具的路径、provider 和 timeout。

### 副作用工具确认

`note` 和 `reminder` 会写本地 JSONL，代码中默认要求确认。`agent.agent.confirmation_ttl_seconds` 控制待确认操作的过期时间：

```yaml
agent:
  confirmation_ttl_seconds: 120
```

第一轮工具会返回 `confirmation_required`，用户回复“确认”后才执行，回复“取消”则不执行。

### 外部查询工具

默认不请求网络：

```yaml
tools:
  weather:
    provider: "disabled"
  web_search:
    provider: "disabled"
```

天气工具 provider：

- `disabled`：不请求网络。
- `wttr_in`：使用 wttr.in JSON 接口。
- `http_json`：通用 HTTP JSON 服务。

搜索工具 provider：

- `disabled`：不请求网络。
- `brave`：使用 Brave Search API，默认读取 `BRAVE_SEARCH_API_KEY`。
- `http_json`：通用 HTTP JSON 服务。

服务提供方密钥只能写环境变量名，例如 `MOSS_WEATHER_API_KEY`、`MOSS_SEARCH_API_KEY`、`BRAVE_SEARCH_API_KEY`，不能把真实 key 写入 YAML。

## RL 策略配置

`rewards.yaml` 当前包含这些策略：

| 策略 | 作用 | 默认动作 |
| --- | --- | --- |
| `style` | 回答长度 | `balanced` |
| `memory` | 是否读取长期事实/偏好 | `use_all` |
| `vision` | 是否沿用视觉调用、先问或跳过 | `planner_only` |
| `model` | 选择 `models.yaml` 中的模型档位 | `default` |
| `tool` | 工具执行前的轻量策略 | `planner` |
| `clarify` | 不确定时是否追问 | `planner` |
| `proactive` | 主动性等级，当前主要记录和学习 | `low` |

每个策略都有 `enabled`、`contextual`、`policy_path`、`algorithm`、`epsilon`、`temperature`、`ucb_confidence`、`min_count_before_explore`、`default_arm` 和 `arms`。`algorithm` 支持 `epsilon_greedy`、`ucb1`、`softmax`、`thompson`。`explore_policy_order` 控制单轮允许哪个策略探索；高风险任务不会探索。

`models.yaml` 的 `model_policies` 定义 `model` 策略的模型档位。未配置字段继承当前 `llm.provider` 对应的 provider 配置。

`models.yaml` 的 `task_models` 定义 Agent 子任务模型 profile：`planner`、`memory_extractor`、`summarizer` 和 `responder`。未配置 provider 时继承当前 provider，可通过 `model_policy` 复用 `fast`、`strong` 等模型档位。

对话轮次日志会记录每个策略决策的 `algorithm` 和 `propensity`。这是参考工业上下文 Bandit 的做法，便于后续做离线回放评估。

## 端侧模型配置

`models.yaml` 当前支持两类本地/端侧大模型配置：

| 配置 | 作用 | 说明 |
| --- | --- | --- |
| `qwen` | Qwen OpenAI 兼容服务提供方 | 默认主链路 provider；模型名、采样参数、token 上限和超时都放在此块，不放在 `llm` 块。 |
| `openai` | OpenAI Responses API 服务提供方 | 当前默认 `base_url` 为用户提供的 OpenAI-compatible 代理地址；`disable_response_storage: true` 时请求体发送 `store: false`。 |
| `local` / `ollama` / `llama_cpp` | 本地 OpenAI-compatible `chat/completions` 服务 | Python 进程不直接加载权重，只连接本地推理服务；`api_key_env` 可为空。 |
| `edge_models` | 端侧模型产物登记表 | 只记录预训练量化模型、后训练 adapter 的元数据和路径，不提交模型文件。 |
| `post_training` | 离线训练流程清单导出配置 | 记录 SFT/DPO/LoRA/QLoRA 可用数据位置和输出策略，训练不在 Mac 主链路或 Orange Pi 端执行。 |

当前推荐边界：

- Mac 端可以用 Ollama 或 llama.cpp server 做本地模型冒烟检查。
- Orange Pi Zero 3 端只加载经过人工验收的小模型/量化模型，或继续使用云端降级路径。
- 预训练权重、GGUF、adapter 和真实训练数据都放在 `data/` 或外部模型目录，不提交到仓库。
- 训练后流程只导出清单和偏好数据位置，真正训练放到云端或离线训练机器。

## 配置变更规则

- 新增 key 必须有默认值或明确错误信息。
- 硬件敏感参数必须写注释，例如 VAD 阈值、chunk_ms、设备名。
- 密钥值不能放 YAML，只能放 `.env` 或系统环境变量。
- 服务提供方的 API key 应配置为环境变量名，而不是具体 key。
- 如果配置会影响脚本行为，应同步更新 `scripts/README.md`。

## 后续任务

1. 增加配置校验，避免运行时才 KeyError。
2. 区分 dev 和 edge 配置加载。
3. 为 tests 提供最小测试配置。
