# 配置目录

`configs/` 保存 MOSS 的运行配置。设计原则是：所有会随环境、硬件、模型、策略变化的参数，都应放在 YAML 或 `.env`，不要写死在代码里。

## 文件说明

| 文件 | 当前用途 | 状态 |
| --- | --- | --- |
| `dev.yaml` | 开发模式、缓存路径、上下文轮数、listen_mode、interrupt 开关 | 主链路使用中 |
| `audio.yaml` | 录音参数、VAD、wakeword_vad、interrupt_vad、语音唤醒词、STT、TTS | 主链路使用中 |
| `models.yaml` | LLM provider、模型名、API 地址、timeout、API key env 名 | 主链路使用中 |
| `agent.yaml` | Agent 开关、风格策略、记忆路径、工具配置 | 可用 |
| `vision.yaml` | 摄像头、图像预处理、VLM provider、触发词配置 | 可用 |
| `rewards.yaml` | reward 权重、Bandit 参数 | 可用 |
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
