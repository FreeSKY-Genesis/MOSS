# llm 模型模块

`moss/llm/` 负责大模型 provider 封装、模型路由和 prompt。当前实现了 Qwen OpenAI-compatible chat 调用，以及 OpenAI Responses API 调用。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `client_base.py` | LLM client 基础接口 | 简单实现 |
| `client_qwen.py` | Qwen API 客户端 | 可用 |
| `client_openai.py` | OpenAI Responses API 客户端 | 可用，真实调用需 `OPENAI_API_KEY` |
| `router.py` | 根据配置选择 provider 并构造消息 | 可用，惰性初始化 provider |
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
OPENAI_API_KEY=your_api_key
```

OpenAI provider 使用 Responses API。`LLMRouter` 现在是惰性初始化，只有真正调用 `chat()` 时才读取 provider API key。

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
DASHSCOPE_API_KEY=your_api_key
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

## 近期任务

1. 增加 provider 错误归一化。
2. 增加 retry/timeout 策略。
3. 等同步链路稳定后再实现 streaming。
