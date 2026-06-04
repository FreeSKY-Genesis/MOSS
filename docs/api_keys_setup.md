# API Key 管理

MOSS 使用云端模型 API，因此必须有清晰的密钥管理规则。密钥只能放在 `.env` 或系统环境变量中，不应写入 YAML、代码、日志或文档示例的真实值。

## 当前必需密钥

默认 LLM provider 是 Qwen，通过 DashScope OpenAI-compatible API 调用。

在仓库根目录创建 `.env`：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
```

`configs/models.yaml` 中通过 env var 名称引用：

```yaml
qwen:
  api_key_env: "DASHSCOPE_API_KEY"
```

## 当前代码行为

仓库入口会先加载根目录 `.env`，再读取 YAML 配置并创建 provider client。

当前已覆盖的入口：

- `scripts/run_dev.py`
- `scripts/run_edge.py`
- `moss.app`
- `scripts/check_audio.py`
- `scripts/check_tts.py`
- `scripts/check_camera.py`

`LLMRouter` 是惰性初始化：创建 router 本身不需要 API key，只有真正调用 `chat()` 时才会初始化当前 provider。`QwenClient`、`OpenAIResponsesClient` 和 `VLMClient` 在创建真实请求 client 或发起 VLM 请求时读取环境变量。如果缺少对应环境变量，会抛出清晰错误。

设计规则：

- provider 模块只从 `os.environ` 读取 key，不负责寻找 `.env`。
- 入口脚本如果会直接或间接调用 provider/API key，必须先调用 `load_env_file(ROOT / ".env")`。
- 自检脚本可以加载 `.env`，但音频自检不应强制依赖 LLM key；摄像头自检只在 `vision.vlm.backend=chat_completions` 时需要 VLM key。

## 未来可能的密钥

| 能力 | 可能变量名 | 用途 |
| --- | --- | --- |
| DeepSeek | `DEEPSEEK_API_KEY` | 备用 LLM provider。 |
| 云端 STT | `STT_API_KEY` | 本地 STT 慢或失败时兜底。 |
| 云端 VLM | `VLM_API_KEY` | 图片理解。 |
| 云端 TTS | `TTS_API_KEY` | 更自然语音。 |
| 天气 | `WEATHER_API_KEY` | 天气工具。 |
| 搜索 | `SEARCH_API_KEY` | web_search 工具。 |

每个 provider 都应在配置文件中声明 env var 名称。

## 安全规则

- 不提交 `.env`。
- 不在日志中打印 key。
- 不把 key 写进 systemd service 文件正文。
- 不在测试中使用真实 key。
- 不在异常信息里输出完整请求 header。
- 不把用户私密数据和 API key 一起导出。

## 测试建议

- 单元测试使用 fake env var。
- API client 测试使用 mock HTTP response。
- 集成测试需要真实 key 时，必须显式跳过或用环境变量开关控制。

## 部署建议

板端可使用两种方式：

1. 仓库根目录 `.env`，由 MOSS 读取。
2. systemd `EnvironmentFile`，由服务注入。

无论哪种方式，都要限制文件权限，避免普通用户读取。
