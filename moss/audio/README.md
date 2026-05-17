# audio 音频模块

`moss/audio/` 负责 MOSS 的听觉输入和语音输出，是当前最重要的业务模块。它包含录音、播放、VAD、STT、TTS、唤醒和未来流式音频能力。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `recorder.py` | 固定时长录音、VAD 自动录音、写 WAV | 部分可用 |
| `player.py` | 播放 WAV、分块可打断播放 | 部分可用 |
| `interrupt.py` | 播放期间手动回车打断和 stop_event 组合 | 部分可用 |
| `vad.py` | 能量阈值 VAD、SpeechInterruptMonitor | 待调参 |
| `stt.py` | STT backend 封装，manual/faster_whisper | 部分可用 |
| `tts.py` | TTS backend 封装，manual/pyttsx3 | 部分可用 |
| `wakeword.py` | 语音说 `moss` 的唤醒 gate，真实低功耗 wake word 模型占位 | 部分可用 |
| `streaming_stt.py` | 流式 STT | 未实现 |
| `streaming_tts.py` | 流式 TTS | 未实现 |
| `audio_utils.py` | 音频工具函数空间 | 很少实现 |
| `__init__.py` | 包标记 | 空 |

## 当前已知问题

- `record_until_silence()` 开始录音时会重复保存触发 chunk。
- VAD 阈值需要按麦克风和房间调参。
- `pyttsx3_file` 不保证在所有系统生成 wav。
- `pyttsx3_say` 在 macOS 上可能无法稳定切到中文 voice。
- `macos_say` 依赖 macOS `say` 命令，不适用于 Orange Pi；当前会先生成 WAV 再交给播放器，便于打断。
- faster-whisper 在 Orange Pi 上性能未验证。
- 如果 `faster_whisper/feature_extractor.py` 在 mel 特征计算时报
  `divide by zero`、`overflow`、`invalid value encountered in matmul`，
  优先检查传入 STT 的 WAV 是否包含 `NaN/Inf`、异常幅值、空音频或声道格式异常。
  当前录音和 STT 入口会清洗非有限值并限制幅值，但仍应排查麦克风驱动、采样率和 Python 环境。
- 项目要求 Python 3.10+。如果 warning 路径来自 `Python/3.9/site-packages`，
  说明当前没有使用项目要求的运行环境，应切到 3.10+ 虚拟环境后重新安装依赖。
- 播放打断可能被音箱声音误触发。
- 当前语音唤醒通过短录音 + STT 匹配实现，能用现有链路验证唤醒词，但不是低功耗常开 wake word 模型。

## 配置来源

主要读取 `configs/audio.yaml`：

- `recorder`
- `player`
- `vad`
- `wakeword_vad`
- `interrupt_vad`
- `wakeword`
- `stt`
- `tts`

`wakeword.keyword` 当前默认是 `moss`。主链路会先用 `wakeword_vad` 录制短音频，再用当前 STT 后端转写并匹配 `moss`、`莫斯`、`摩斯` 等别名；真实低功耗 wake word 模型仍未接入。
`tts.voice_name` 可指定 macOS `say` 使用的系统语音，例如 `Tingting`。
`tts.voice_id` 可指定 pyttsx3 使用的系统语音。macOS 上如果默认 voice 是英文，
中文会被拼读或读不出来；当前开发机优先用 `macos_say` 生成 WAV，绕开 pyttsx3 的 voice 切换问题，并让主链路能统一走可打断播放器。
如果需要更自然的声音，应新增云端 TTS provider，而不是继续依赖系统离线 voice。

所有硬件参数和阈值应优先配置化。

## 音频输入清洗

录音写入 WAV 前会通过 `sanitize_audio_array()` 清理音频数组：

- 浮点音频中的 `NaN` 会替换为 `0.0`。
- 正负无穷会替换为 `1.0` / `-1.0`。
- 浮点幅值会裁剪到 `[-1.0, 1.0]`。
- 空音频和非法维度会直接报中文错误。

`STTClient` 调用 faster-whisper 前也会读取 WAV 做一次预检。发现异常值或多声道输入时，会写入一个临时的 mono PCM_16 WAV，再交给 faster-whisper 转写，避免坏音频直接进入 mel 特征计算。

## STT 简体中文

`configs/audio.yaml` 中的 faster-whisper 默认使用 `small` 模型，比 `tiny` 更准但延迟更高。当前还配置了：

```yaml
initial_prompt: "请使用简体中文转写。"
normalize_simplified: true
```

这样会提示模型输出简体，并在 STT 后处理阶段把常见繁体字归一化为简体。若 Mac 端延迟过高，可把 `model_size` 改回 `base` 或 `tiny`。

## 近期任务

1. 修复 VAD chunk 重复问题。
2. 补 VAD 单元测试。
3. 补 recorder/player mock 测试。
4. 补 STT/TTS backend 分支测试。
5. 增加真实 wake word 前，先完成 v0.2 验收。
6. 增加云端 STT/TTS fallback 前，先明确 provider 接口。
