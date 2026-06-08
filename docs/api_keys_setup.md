# API Key 管理

MOSS 使用云端模型 API，因此必须有清晰的密钥管理规则。密钥只能放在 `.env` 或系统环境变量中，不应写入 YAML、代码、日志或文档示例的真实值。

## 当前必需密钥

默认 LLM 服务提供方是 Qwen，通过 DashScope OpenAI 兼容 API 调用。

在仓库根目录创建 `.env`：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
```

`configs/models.yaml` 中通过环境变量名引用：

```yaml
qwen:
  api_key_env: "DASHSCOPE_API_KEY"
```

如果切换到 OpenAI provider，仍只在 `.env` 写环境变量值：

```bash
OPENAI_API_KEY=替换为你的_openai_api_key
```

当前 OpenAI provider 默认走用户提供的 OpenAI-compatible 代理地址：

```yaml
openai:
  base_url: "http://38.165.40.237:8080/v1"
  api_key_env: "OPENAI_API_KEY"
```

## 当前代码行为

仓库入口会先加载根目录 `.env`，再读取 YAML 配置并创建服务提供方客户端。

当前已覆盖的入口：

- `scripts/run_dev.py`
- `scripts/run_edge.py`
- `moss.app`
- `scripts/check_audio.py`
- `scripts/check_tts.py`
- `scripts/check_camera.py`

`LLMRouter` 是惰性初始化：创建路由本身不需要 API key，只有真正调用 `chat()` 时才会初始化当前服务提供方。`QwenClient`、`OpenAIResponsesClient` 和 `VLMClient` 在创建真实请求客户端或发起 VLM 请求时读取环境变量。如果缺少对应环境变量，会抛出清晰错误。

设计规则：

- 服务提供方模块只从 `os.environ` 读取 key，不负责寻找 `.env`。
- 入口脚本如果会直接或间接调用服务提供方/API key，必须先调用 `load_env_file(ROOT / ".env")`。
- 自检脚本可以加载 `.env`，但音频自检不应强制依赖 LLM key；摄像头自检只在 `vision.vlm.backend=chat_completions` 时需要 VLM key。

## 未来可能的密钥

| 能力 | 可能变量名 | 用途 |
| --- | --- | --- |
| DeepSeek | `DEEPSEEK_API_KEY` | 备用 LLM 服务提供方。 |
| 云端 STT | `STT_API_KEY` | 本地 STT 慢或失败时兜底。 |
| 云端 VLM | `VLM_API_KEY` | 图片理解。 |
| 云端 TTS | `TTS_API_KEY` | 更自然语音。 |
| 天气 | `WEATHER_API_KEY` | 天气工具。 |
| 搜索 | `SEARCH_API_KEY` | web_search 工具。 |

每个服务提供方都应在配置文件中声明环境变量名。

## 安全规则

- 不提交 `.env`。
- 不在日志中打印 key。
- 不把 key 写进 systemd service 文件正文。
- 不在测试中使用真实 key。
- 不在异常信息里输出完整请求 header。
- 不把用户私密数据和 API key 一起导出。

## 测试建议

- 单元测试使用 fake env var。
- API 客户端测试使用模拟 HTTP 响应。
- 集成测试需要真实 key 时，必须显式跳过或用环境变量开关控制。

## 部署建议

板端可使用两种方式：

1. 仓库根目录 `.env`，由 MOSS 读取。
2. systemd `EnvironmentFile`，由服务注入。

无论哪种方式，都要限制文件权限，避免普通用户读取。
