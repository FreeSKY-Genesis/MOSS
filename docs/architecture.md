# 系统架构

MOSS 采用边云协同架构。Orange Pi Zero 3 作为边缘运行时，云端模型作为推理大脑，云端离线任务作为学习层。这样可以在低预算硬件上获得可用的多模态能力，同时避免端侧重型训练和高成本常开视频。

## 架构目标

- 端侧低延迟处理确定性任务。
- 云端处理高质量推理任务。
- 所有交互形成可追踪日志。
- 后续策略优化基于日志和 reward，而不是盲目微调模型。
- 每个模块都有清晰边界，便于小步验收。

## 三层结构

### Edge Runtime

位置：Orange Pi Zero 3。

职责：

- 语音说 `moss` 唤醒；当前 Mac 端用短录音 + STT 匹配实现，真实低功耗 Wake Word 模型仍待接入。
- VAD 检测用户说话起止。
- 音频录制和缓存。
- USB 摄像头按需抓帧。
- TTS 播放和用户打断。
- 本地 SQLite、JSONL、文件缓存。
- turn 级日志落盘。
- Reward 初步计算。
- Contextual Bandit 策略选择。
- 可选连接本地 OpenAI-compatible 推理服务，例如 Mac 端 Ollama/llama.cpp smoke；Orange Pi 端只加载经过验收的小模型或继续云端 fallback。
- 健康检查和进程监控。

不应承担：

- 大模型训练。
- 常开高帧率视频上传。
- 复杂云端任务编排。
- 不可控的重依赖服务。
- 端侧 pretrain、PPO、全参微调或 LoRA/QLoRA 训练。

### Cloud Brain

位置：云端 API 或自建服务。

职责：

- STT：语音转文本，必要时作为本地 STT 兜底。
- LLM：普通问答、规划、解释、工具调用决策。
- VLM：按需理解图像。
- TTS：当本地 TTS 质量不足时提供更自然语音。
- 本地推理 fallback：如果边缘设备内存不足，LLM 仍优先通过云端或局域网服务完成。
- 复杂工具服务：搜索、天气、日程等需要外部网络的能力。
- 长期记忆服务：未来可从本地存储迁移到云端。

### Cloud Learner

位置：离线任务、云端脚本或训练服务。

职责：

- 聚合日志。
- 清洗轨迹。
- 重算 reward。
- 构建 chosen/rejected 偏好对。
- 做 SFT、DPO、LoRA、QLoRA 或可验证任务优化。
- 回传策略表、prompt family、量化模型或 adapter。

当前不需要立刻实现 Cloud Learner，但本地日志 schema 要为它预留字段。

## 端侧模型与训练边界

MOSS 当前新增的是“端侧模型工程接口”，不是把大模型训练塞进主链路：

| 能力 | 当前实现 | 边界 |
| --- | --- | --- |
| 本地推理服务 | `LLMRouter` 支持 `local` / `ollama` / `llama_cpp` / `chat_completions` provider | 只调用 OpenAI-compatible HTTP 服务，不在 Python 进程内加载 GGUF 权重。 |
| Pre-trained artifact | `configs/models.yaml` 的 `edge_models` 记录 `pretrained_quantized` artifact | 只记录元数据和路径，不提交权重，不自动下载模型。 |
| Post-trained adapter | `edge_models` 可记录 `post_trained_adapter` | adapter 上线前需要人工验收；默认 disabled。 |
| Post-training manifest | `scripts/export_post_training.py` 导出训练 manifest | SFT/DPO/LoRA/QLoRA 在云端或离线训练机器执行，MOSS 只导出数据位置和输出策略。 |

## 当前运行链路

```text
scripts/run_dev.py
  -> moss.main.run_dev()
  -> load_env_file()
  -> load_project_config()
  -> AudioRecorder / AudioPlayer
  -> STTClient / TTSClient
  -> LLMRouter / QwenClient
  -> WakeWordGate
  -> record wake_wav and match moss
  -> record user audio
  -> transcribe
  -> chat
  -> synthesize
  -> interruptible play
```

当前链路是同步的。同步不是缺点，它让调试更直接。只有当同步链路稳定后，才应该拆出异步事件、流式 STT/LLM/TTS 或 Agent 编排。

## 目标运行链路

```text
Wake Word / moss
  -> wake VAD
  -> wake audio
  -> wake recognition
  -> conversation VAD
  -> 录音片段
  -> STT
  -> intent / planner
  -> 可选工具调用
  -> 可选视觉抓帧 + VLM
  -> LLM 生成回复
  -> TTS 分句播放
  -> 用户可打断
  -> 记录 turn 事件
  -> 计算 reward
  -> 更新多 policy Bandit 策略
```

## 模块边界

| 模块 | 上游 | 下游 | 边界要求 |
| --- | --- | --- | --- |
| core | main、agent | audio、llm、logging | 不依赖具体 provider 和硬件。 |
| audio | main、agent | STT/TTS provider、硬件 | 硬件访问可 mock。 |
| llm | main、agent | 外部模型 API | 不关心麦克风、摄像头和工具执行细节。 |
| vision | agent、tools | 摄像头、VLM | 默认按需，不常开上传。 |
| agent | main、llm | tools、memory、logging | 负责规划，不直接操作硬件。 |
| tools | agent | vision、edge、外部 API | 统一结构化输入输出。 |
| memory | agent、llm | storage | 区分事实、偏好和摘要。 |
| logging | main、agent、evolve | storage/file | 写失败不应默认打断主链路。 |
| evolve | logging | policy store | 只做策略层优化。 |
| edge | deploy、scripts | OS/hardware | 板端逻辑隔离。 |

## 数据存储设计方向

运行时数据统一放在 `data/`：

- `data/cache/audio/`：输入音频。
- `data/cache/tts/`：TTS 输出。
- `data/cache/image/`：视觉抓帧。
- `data/logs/`：事件、session、reward 日志。
- `data/db/`：SQLite 数据库。
- `data/memory/`：本地记忆。
- `data/exports/`：偏好对、轨迹、指标导出。

不要把用户数据、音频、图片、日志混入代码目录。

## 关键设计取舍

### 为什么不一开始引入复杂 Agent 框架

当前最需要的是稳定闭环和可定位错误。复杂框架会增加调试成本，尤其在硬件、音频和模型 API 同时参与时。Planner、Executor、Tool Registry 应按明确阶段接入。

### 为什么视觉按需触发

视觉上传成本高，也涉及隐私。MOSS 应默认不持续上传视频，只在用户明确要求或工具策略判断确有必要时抓帧。

### 为什么自我进化先做 Bandit

Bandit 的动作空间小、解释性强、端侧可运行，适合早期优化回答风格、记忆使用、视觉调用、模型 profile、工具确认、澄清和主动性。端侧重型 RL 不适合 Orange Pi Zero 3。

## 架构验收标准

架构不是画图完成，而是要能落到代码：

- 每个模块有清晰输入输出。
- 每个 provider 可替换。
- 每个硬件路径可 mock。
- 每个阶段能单独验收。
- 失败时有日志和降级路径。
