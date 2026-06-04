# llm 模型模块

`moss/llm/` 负责大模型 provider 封装、模型路由、端侧模型 artifact 元数据和 prompt。当前实现了 Qwen OpenAI-compatible chat 调用、OpenAI Responses API 调用，以及本地 OpenAI-compatible chat/completions 服务接入。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `client_base.py` | LLM client 基础接口 | 简单实现 |
| `client_chat_completions.py` | 通用 OpenAI-compatible chat/completions 客户端，用于 Ollama/llama.cpp/vLLM 等 | 可用 |
| `client_qwen.py` | Qwen API 客户端 | 可用 |
| `client_openai.py` | OpenAI Responses API 客户端 | 可用，真实调用需 `OPENAI_API_KEY` |
| `model_registry.py` | 端侧模型 artifact registry，记录 pre-trained/quantized/adapter 元数据 | 可用 |
| `router.py` | 根据配置选择 provider 并构造消息 | 可用，惰性初始化 provider |
| `langchain_adapter.py` | 把 `LLMRouter` 适配为 LangChain `BaseChatModel` | 可用 |
| `prompts.py` | MOSS 系统提示词 | 可用 |

## OpenAI / ChatGPT 配置

在 `configs/models.yaml` 中切换：

```yaml
llm:
  provider: "openai"
  model: "gpt-5.5"
```

`.env` 中配置：

```bash
OPENAI_API_KEY=替换为你的_openai_api_key
```

OpenAI provider 使用 Responses API。`LLMRouter` 现在是惰性初始化，只有真正调用 `chat()` 或 `chat_messages()` 时才读取 provider API key。

为了降低交互延迟，OpenAI provider 默认发送：

```yaml
openai:
  reasoning_effort: "none"
  text_verbosity: "low"
```

`reasoning_effort: "none"` 是 GPT-5.1 及之后模型的低延迟档，用于减少推理 token；如果实际模型接口返回不支持 `none`，可改成 `minimal`。`text_verbosity: "low"` 用于减少输出长度，适合语音对话。

## Qwen 配置

默认 provider 已切回 Qwen：

```yaml
llm:
  provider: "qwen"
  model: "qwen-plus"
```

`.env` 中需要配置：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
```

## 本地模型配置

本地 provider 走 OpenAI-compatible `chat/completions` 协议，适配 Ollama、llama.cpp server、vLLM 等服务：

```yaml
llm:
  provider: "local"
  model: "llama3.2:3b"

local:
  base_url: "http://127.0.0.1:11434"
  api_key_env: ""
  chat_endpoint: "/v1/chat/completions"
```

Ollama 和 llama.cpp 也有独立配置块：

```yaml
llm:
  provider: "ollama"     # 或 llama_cpp
```

当前不在 Python 进程里加载 GGUF 权重，而是连接本地推理服务。这样 Mac 端可测试，未来 Orange Pi 端可根据内存选择更小模型或继续云端 fallback。

## Pre-trained / Post-trained 边界

`configs/models.yaml` 的 `edge_models` 是 artifact registry，只记录模型来源、阶段、格式、量化和路径，不提交模型文件。

支持记录的阶段：

- `pretrained_quantized`：预训练模型的量化部署版本，例如 GGUF/Q4。
- `post_trained_adapter`：LoRA/QLoRA/DPO 后的 adapter 元数据。

`post_training` 配置只用于导出 manifest。SFT、DPO、LoRA、QLoRA 训练应在云端或离线训练机器执行，不进入 Mac 主语音链路，也不在 Orange Pi 上训练。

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
- `llm.model`
- `llm.temperature`
- `llm.max_tokens`
- `llm.timeout_sec`
- `qwen.base_url`
- `qwen.api_key_env`
- `qwen.chat_endpoint`
- `openai.base_url`
- `openai.api_key_env`
- `openai.responses_endpoint`
- `openai.reasoning_effort`
- `openai.text_verbosity`
- `local.*`
- `ollama.*`
- `llama_cpp.*`
- `edge_models.*`
- `post_training.*`

## Agent Planner 调用

`moss.agent.llm_planner.LLMPlanner` 通过 `moss.llm.langchain_adapter.RouterChatModel` 把 `LLMRouter.chat_messages()` 接到 LangChain runnable 链，单独传入 planner system prompt、`planner.temperature` 和 `planner.max_tokens`。这和普通聊天回复共用 provider client，但 prompt 和采样参数独立，便于让规划输出稳定 JSON。

## 近期任务

1. 增加 provider 错误归一化。
2. 增加 retry/timeout 策略。
3. 等同步链路稳定后再实现 streaming。
