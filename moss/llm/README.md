# llm 模型模块

`moss/llm/` 负责大模型服务封装、模型路由、端侧模型产物元数据和提示词。当前实现了 Qwen OpenAI 兼容 chat 调用、OpenAI Responses API 调用，以及本地 OpenAI 兼容 chat/completions 服务接入。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `client_base.py` | LLM 客户端基础接口 | 简单实现 |
| `client_chat_completions.py` | 通用 OpenAI 兼容 chat/completions 客户端，用于 Ollama/llama.cpp/vLLM 等 | 可用 |
| `client_qwen.py` | Qwen API 客户端 | 可用 |
| `client_openai.py` | OpenAI Responses API 客户端 | 可用，真实调用需 `OPENAI_API_KEY` |
| `model_registry.py` | 端侧模型产物登记表，记录预训练、量化和 adapter 元数据 | 可用 |
| `router.py` | 根据配置选择服务提供方并构造消息 | 可用，惰性初始化服务客户端 |
| `langchain_adapter.py` | 把 `LLMRouter` 适配为 LangChain `BaseChatModel` | 可用 |
| `prompts.py` | MOSS 系统提示词 | 可用 |

## OpenAI / ChatGPT 配置

在 `configs/models.yaml` 中切换：

```yaml
llm:
  provider: "openai"

openai:
  base_url: "http://38.165.40.237:8080/v1"
  model: "gpt-5.5"
  temperature: 0.3
  max_tokens: 1024
  timeout_sec: 60
  reasoning_effort: "xhigh"
  disable_response_storage: true
```

`.env` 中配置：

```bash
OPENAI_API_KEY=替换为你的_openai_api_key
```

OpenAI 服务提供方使用 Responses API，当前默认走 `http://38.165.40.237:8080/v1` 这个 OpenAI-compatible 代理地址，不直接访问官方 `api.openai.com`。`LLMRouter` 现在是惰性初始化，只有真正调用 `chat()` 或 `chat_messages()` 时才读取 API key。

OpenAI 服务提供方默认发送：

```yaml
openai:
  model: "gpt-5.5"
  reasoning_effort: "xhigh"
  text_verbosity: "low"
  disable_response_storage: true
```

`reasoning_effort: "xhigh"` 传给代理侧的 Responses API 推理强度；如果实际模型接口返回不支持该枚举，需要按代理支持范围调整。`text_verbosity: "low"` 用于减少输出长度，适合语音对话。`disable_response_storage: true` 会在请求体里发送 `store: false`，避免服务端存储请求/响应内容。

## Qwen 配置

默认服务提供方已切回 Qwen：

```yaml
llm:
  provider: "qwen"

qwen:
  model: "qwen-plus"
  temperature: 0.3
  max_tokens: 1024
  timeout_sec: 60
```

`.env` 中需要配置：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
```

## 本地模型配置

本地服务提供方走 OpenAI 兼容 `chat/completions` 协议，适配 Ollama、llama.cpp server、vLLM 等服务：

```yaml
llm:
  provider: "local"

local:
  base_url: "http://127.0.0.1:11434"
  api_key_env: ""
  chat_endpoint: "/v1/chat/completions"
  model: "llama3.2:3b"
  temperature: 0.2
  max_tokens: 512
  timeout_sec: 60
```

Ollama 和 llama.cpp 也有独立配置块：

```yaml
llm:
  provider: "ollama"     # 或 llama_cpp
```

当前不在 Python 进程里加载 GGUF 权重，而是连接本地推理服务。这样 Mac 端可测试，未来 Orange Pi 端可根据内存选择更小模型或继续使用云端降级路径。

## 预训练 / 后训练边界

`configs/models.yaml` 的 `edge_models` 是端侧模型产物登记表，只记录模型来源、阶段、格式、量化和路径，不提交模型文件。

支持记录的阶段：

- `pretrained_quantized`：预训练模型的量化部署版本，例如 GGUF/Q4。
- `post_trained_adapter`：LoRA/QLoRA/DPO 后的 adapter 元数据。

`post_training` 配置只用于导出训练后流程清单。SFT、DPO、LoRA、QLoRA 训练应在云端或离线训练机器执行，不进入 Mac 主语音链路，也不在 Orange Pi 上训练。

导出命令：

```bash
python3 scripts/export_post_training.py
```

输出：

```text
data/exports/post_training/post_training_manifest.json
```

## 配置来源

`configs/models.yaml`：

- `llm.provider`
- `qwen.base_url`
- `qwen.api_key_env`
- `qwen.chat_endpoint`
- `qwen.model`
- `qwen.temperature`
- `qwen.max_tokens`
- `qwen.timeout_sec`
- `openai.base_url`
- `openai.api_key_env`
- `openai.responses_endpoint`
- `openai.model`
- `openai.temperature`
- `openai.max_tokens`
- `openai.timeout_sec`
- `openai.reasoning_effort`
- `openai.text_verbosity`
- `openai.disable_response_storage`
- `local.*`
- `ollama.*`
- `llama_cpp.*`
- `edge_models.*`
- `post_training.*`

## Agent 规划器调用

`moss.agent.llm_planner.LLMPlanner` 通过 `moss.llm.langchain_adapter.RouterChatModel` 把 `LLMRouter.chat_messages()` 接到 LangChain runnable 链，单独传入规划器系统提示词、`planner.temperature` 和 `planner.max_tokens`。这和普通聊天回复共用模型服务客户端，但提示词和采样参数独立，便于让规划输出稳定 JSON。

## 近期任务

1. 增加服务提供方错误归一化。
2. 增加 retry/timeout 策略。
3. 等同步链路稳定后再实现 streaming。
