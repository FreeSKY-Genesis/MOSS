# 音频链路设计

音频链路是当前 MOSS 最核心、最成熟的部分。它承担用户输入和系统输出，是后续视觉、Agent、记忆、自我进化的基础。

## 当前状态

已实现：

- 固定录音。
- VAD 自动录音代码。
- WAV 播放。
- 分块可打断播放代码。
- manual STT。
- faster-whisper STT 后端选择。
- manual TTS。
- macOS say TTS。
- pyttsx3_say。
- pyttsx3_file。
- 语音说 `moss` 唤醒：短录音 + STT 转写 + 句内包含式文本匹配。
- 唤醒后保持 5 分钟静默窗口，窗口内可直接继续说话；超时无语音后重新要求唤醒。
- 播放期间按回车手动打断。

待验证：

- VAD 自动录音稳定性。
- 语音唤醒在噪声环境和不同麦克风上的误触发/漏触发。
- faster-whisper 在开发机和 Orange Pi 上的速度。
- 可打断播放是否误触发。
- 手动回车打断在不同终端里的表现。
- pyttsx3_file 是否在目标系统生成 WAV。
- macOS say 只适合开发机，不适合 Orange Pi。

未实现：

- 真实低功耗 Wake Word 模型。
- 流式 STT；当前不保留空占位文件。
- 流式 TTS；当前不保留空占位文件。
- 云端 STT/TTS 降级路径。

## 当前流程

```text
WakeWordGate.wait()
  -> 录制 wake_wav 并用 STT 判断整句话是否包含 moss 或别名
  -> AudioRecorder.record_to_file() 或 record_until_silence()
  -> STTClient.transcribe()
  -> LLMRouter.chat()
  -> TTSClient.synthesize_to_file()
  -> AudioPlayer.play_file() 或 play_file_interruptible()
```

## 文件职责

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `recorder.py` | 麦克风录音，保存 WAV，支持固定时长和 VAD 截断 | 部分可用 |
| `player.py` | 播放 WAV，支持分块播放和 stop_event 打断 | 部分可用 |
| `interrupt.py` | 播放期间按回车打断，组合多个 stop_event | 部分可用 |
| `vad.py` | 能量阈值 VAD、播放打断监听 | 待调参 |
| `stt.py` | STT 后端封装 | 部分可用 |
| `tts.py` | TTS 后端封装 | 部分可用 |
| `wakeword.py` | 语音说 `moss` 的 gate，占位真实低功耗唤醒模型 | 部分可用 |
| `audio_utils.py` | 音频工具函数空间 | 很少实现 |

## 关键配置

来自 `configs/audio.yaml`：

- `recorder.sample_rate`
- `recorder.channels`
- `recorder.dtype`
- `vad.threshold`
- `vad.chunk_ms`
- `vad.min_speech_ms`
- `vad.silence_ms`
- `vad.pre_roll_ms`
- `vad.max_record_seconds`
- `vad.max_wait_seconds`
- `wakeword_vad.threshold`
- `wakeword_vad.max_record_seconds`
- `interrupt_vad.threshold`
- `wakeword.keyword`
- `wakeword.session_idle_timeout_seconds`
- `stt.backend`
- `tts.backend`

调试 VAD 时，不应直接改代码阈值，应改配置。

## 音频输入清洗

录音边界和 STT 边界都会清理音频数组，避免坏音频进入 VAD 或 faster-whisper：

- 浮点音频中的 `NaN`、`Inf` 会被替换成有限值。
- 浮点幅值会裁剪到 `[-1.0, 1.0]`。
- 空音频和非法维度会报中文错误。
- STT 调用 faster-whisper 前会预检 WAV。遇到异常值或多声道输入时，会写入临时 mono PCM_16 WAV 再转写。

## 已知问题

### VAD 触发 chunk 重复

已修复。`record_until_silence()` 检测到开始说话时只写入 pre-roll buffer 中的 chunk，不再额外 append 当前触发 chunk；`vad.pre_roll_ms=0` 时会把当前触发 chunk 作为起始音频写入，不会丢失开头。`tests/test_audio_recorder.py` 使用 fake `InputStream` 覆盖这些边界，不依赖真实麦克风。

### TTS 后端不稳定

`pyttsx3_file` 在不同系统上表现不一致，可能无法生成 WAV。`pyttsx3_say` 在 macOS 上也可能无法稳定切换到中文语音。开发机可用 `macos_say` 配合 `tts.voice_name` 使用系统中文语音；当前 `macos_say` 会先生成 WAV 再交给播放器，从而支持语音或回车打断。板端需要后续接入云端或本地 TTS 服务提供方。

### 打断误触发

播放时扬声器声音可能被麦克风采到，触发 interrupt_vad。当前通过更高阈值缓解，但仍需实测。
如果只想人为停止播报，当前开发机主链路也支持播放期间按回车打断，这不会依赖麦克风 VAD。

### 语音唤醒限制

当前语音唤醒不是常开低功耗模型，而是复用 VAD 录制短音频，再调用当前 STT 后端转写并判断整句话里是否包含 `moss` 及别名。这能先验证“说 moss 后进入主录音”的行为，但会受 STT 延迟、模型加载时间、口音和噪声影响。唤醒后默认 5 分钟内不重复要求唤醒；如果这段静默窗口内没有检测到语音，下次再重新要求唤醒。后续上 Orange Pi 时仍需要接入 openWakeWord 或同类轻量模型。

### STT 性能风险

Mac 开发阶段默认使用 faster-whisper `small/int8`，比 `tiny` 更准但更慢。Orange Pi Zero 3 上如果延迟过高，可临时改回 `base` 或 `tiny`，未来需要云端 STT 降级路径。

### STT mel 特征 warning

如果看到 `faster_whisper/feature_extractor.py` 中 `mel_filters @ magnitudes` 报 `divide by zero`、`overflow` 或 `invalid value encountered in matmul`，通常说明传入 STT 的音频包含非有限值、异常幅值、空音频、设备驱动异常或格式不符合预期。当前代码会在录音和 STT 入口做清洗，但仍需要排查：

- 运行时 Python 是否符合项目要求的 3.10+。
- warning 路径是否落在旧的 `Python/3.9/site-packages`。
- 麦克风采样率、声道数和 `configs/audio.yaml` 是否一致。
- 录音文件是否能被正常播放，且不是纯静音或爆音。

### STT 繁简转换

faster-whisper 可能输出繁体中文。当前配置通过 `initial_prompt: "请使用简体中文转写。"` 提示模型，并通过 `normalize_simplified: true` 做常见繁体字到简体字的后处理。

## 验收步骤

1. 运行 `python scripts/check_audio.py`。
2. 测试安静环境下 VAD 开始和结束。
3. 测试有环境噪声时是否误触发。
4. 运行 `python scripts/check_tts.py`。
5. 切换 `tts.backend`，确认至少一种后端可用。
6. 运行 `python scripts/run_dev.py`。
7. 对着麦克风说 `moss`，确认进入主录音。
8. 连续 10-20 轮对话，记录失败类型。
9. 开启可打断播放，测试插话停止效果。
10. 播放期间按回车，确认能停止当前播报。
11. 关闭打断播放，确认普通播放稳定。

## 测试建议

单元测试不应依赖真实硬件。建议：

- mock `sounddevice.rec`
- mock `sounddevice.InputStream`
- mock `sounddevice.OutputStream`
- 构造 numpy 音频数组测试 `EnergyVAD.rms()` 和 `is_speech()`
- 测试 STT/TTS 后端分支选择
- 测试缺依赖时错误信息是否清晰

## 后续演进

完成当前音频链路验收后再考虑：

- 接入 openWakeWord 或其他轻量唤醒模型。
- 增加云端 STT 降级路径。
- 增加流式 STT partial。
- 增加分句流式 TTS。
- 把打断事件写入日志系统。
