# MOSS 项目总图

本文档用于回答三个问题：

1. MOSS 到底要做成什么。
2. 当前仓库已经完成了什么，还缺什么。
3. 后续开发应该按什么顺序推进。

## 一句话定义

MOSS 是一个运行在 Orange Pi Zero 3 上的个人桌面型多模态 Agent 终端。它通过麦克风听用户说话，通过摄像头按需观察环境，通过云端模型完成复杂推理，通过小音箱反馈语音，并通过本地日志、Reward 和策略选择逐渐适应用户。

## 固定方案

硬件方案固定为：

```text
Orange Pi Zero 3
  + USB 麦克风
  + USB 摄像头
  + 小音箱
  + TF 卡
  + 稳定 5V 电源
```

这个方案的核心判断是：Orange Pi Zero 3 适合做边缘运行时，不适合做大模型训练主机。它应该运行轻量 Python 服务、音视频采集、缓存、日志、策略表和经过验收的小模型推理服务；真正昂贵的 STT、LLM、VLM、TTS 推理仍优先交给云端或局域网服务。

## 项目边界

当前范围包含：

- 语音唤醒；当前默认说 `moss`，Mac 端先用短录音 + STT 匹配实现，键盘模式仅保留为显式调试后备。
- VAD 自动录音。
- STT、LLM、TTS 对话链路。
- 按需视觉理解。
- 基础工具调用。
- 本地日志与策略级自我进化。
- Orange Pi Zero 3 常驻服务部署设计；实际 deploy 脚本和 systemd 当前未实现。

当前范围不包含：

- 移动底盘。
- 机械臂。
- 激光雷达。
- 全屋机器人能力。
- 未验收本地大模型作为主链路。
- 端侧 PPO、GRPO、全参微调或重型训练。
- 常开视频上传。

## 三层架构

| 层 | 位置 | 职责 | 是否实时 |
| --- | --- | --- | --- |
| Edge Runtime | Orange Pi Zero 3 | Wake Word、VAD、录音、抓拍、播放、缓存、日志、Bandit 策略选择、可选本地小模型推理服务、健康检查 | 是 |
| Cloud Brain | 云端 API 或服务 | STT、LLM、VLM、TTS、复杂工具编排、长期服务 | 是 |
| Cloud Learner | 云端离线任务 | 日志聚合、Reward 重算、偏好对构建、SFT/DPO/LoRA/QLoRA、策略表或 adapter 回传 | 否 |

## 当前工程事实

仓库现在不是“完整机器人系统”，而是“语音闭环 + 感知增强 + 视觉/Agent/记忆框架 + 日志/自我进化基础 + 端侧模型工程接口”。部署和 edge health 仍未实现。

### 已经实现

- `scripts/run_dev.py`：开发机启动入口。
- `moss/main.py`：同步式语音主流程。
- `moss/audio/recorder.py`：录音和 VAD 录音逻辑。
- `moss/audio/player.py`：播放和分块可打断播放。
- `moss/audio/stt.py`：manual 和 faster-whisper STT 后端选择。
- `moss/audio/tts.py`：manual、macos_say、pyttsx3_say、pyttsx3_file。
- `moss/audio/vad.py`：能量阈值 VAD 和打断监听。
- `moss/audio/wakeword.py`：语音说 moss 唤醒，当前基于短录音和 STT 匹配。
- `moss/llm/client_qwen.py`：Qwen OpenAI-compatible API 客户端。
- `moss/llm/client_openai.py`：OpenAI Responses API 客户端。
- `moss/llm/router.py`：支持 Qwen/OpenAI/本地 chat-completions 的惰性模型路由。
- `moss/llm/client_chat_completions.py`：支持 Ollama、llama.cpp server、vLLM 等 OpenAI-compatible 服务。
- `moss/llm/model_registry.py`：端侧 pre-trained 量化模型和 post-trained adapter artifact 元数据读取。
- `moss/vision/*`：按需视觉 fake/opencv 抓帧、图片预处理、VLM provider 和视觉触发。
- `moss/agent/*`：AgentController、Planner、Executor、策略和回复构建。
- `moss/agent/tools/*`：第一批低风险工具和未配置网络工具返回。
- `moss/memory/*`：JSONL 本地事实/偏好/短期记忆。
- `moss/core/context.py`：短期对话上下文。
- `moss/core/session.py`：session 和 turn 管理。
- `moss/core/fsm.py`：状态枚举和状态转移打印。
- `moss/logging/*`：turn/tool 级结构化日志和基础指标。
- `moss/storage/*`：SQLite migrations 和幂等初始化。
- `moss/evolve/*`：Reward Engine、contextual Bandit、多 policy 管理、显式反馈、DPO 偏好对和 post-training manifest。
- `moss/utils/config.py`、`moss/utils/env.py`：配置和环境变量加载。

### 已有代码但待验证

- VAD 自动判断说话开始和结束。
- faster-whisper 自动 STT。
- 可打断播放。
- interrupt_vad 播放期间监听。
- 状态机在完整主链路中的状态转移。
- 基于 STT 的 moss 语音唤醒对真实低功耗唤醒模型的临时替代。
- 真实摄像头和真实 VLM provider。
- `agent.enabled=true` 后的长轮次语音主链路。
- 记忆长期使用、删除和覆盖策略。
- 本地/端侧小模型的真实延迟、质量、内存占用和 fallback 策略。
- 离线 post-trained adapter 对 MOSS 任务效果是否有稳定提升。

这些能力不能直接标记为“已完成”，必须经过连续 10-20 轮本地实测，并记录 VAD 误触发、STT 延迟、TTS 失败、打断误触发等问题。

### 尚未实现

- Orange Pi Zero 3 systemd 服务、健康检查、部署脚本。
- Cloud Sync 和云端训练任务编排。

## 目标数据流

当前数据流：

```text
用户说 moss
  -> data/cache/audio/wake.wav
  -> STT 匹配唤醒词
  -> 麦克风音频
  -> data/cache/audio/input.wav
  -> STT 输出 user_text
  -> ConversationContext.messages
  -> Qwen API
  -> reply 文本
  -> TTS 输出 data/cache/tts/reply.wav
  -> 扬声器播放 / 用户语音或回车打断
```

目标数据流：

```text
Wake Word / VAD
  -> 音频片段
  -> 本地或云端 STT
  -> Agent Planner
  -> 可选工具 / 可选 VLM
  -> LLM 回复
  -> 流式或分句 TTS
  -> 播放 / 打断
  -> turn-level 日志
  -> Reward
  -> Contextual Bandit 多策略更新
  -> 云端偏好学习
```

## 自我进化边界

MOSS 的自我进化不是让 Orange Pi Zero 3 训练大模型。合理路径是：

端侧负责：

- 记录交互轨迹。
- 计算轻量 reward。
- 维护策略表。
- 运行 Contextual Bandit。
- 在安全范围内选择回答风格、记忆使用、视觉调用、模型 profile、工具策略、澄清策略和主动性。

云端负责：

- 聚合日志。
- 构建 chosen/rejected 偏好对。
- 执行 SFT、DPO、LoRA、QLoRA 或可验证任务优化。
- 回传策略表、prompt family、量化模型或 adapter。

当前已接入七类策略：

1. 回答长短。
2. 是否读取长期事实/偏好。
3. 是否沿用视觉调用、先问或跳过。
4. 模型 profile。
5. 工具执行前策略。
6. 是否追问澄清。
7. 主动性强弱。

不要在早期把人格风格、任务成功、安全性和成本混成一个不可解释的大 reward。

端侧模型工程当前只做：

- 本地 OpenAI-compatible 推理服务接入。
- pre-trained 量化模型 artifact registry。
- post-trained adapter 元数据记录。
- 根据偏好对导出 post-training manifest。

不做：

- 自动下载或提交模型权重。
- 在 Mac 主链路或 Orange Pi 上训练模型。
- 未验收 adapter 自动上线。

## 后续开发顺序

1. 先修复当前 review 发现的问题。
2. 补真实测试，继续覆盖 core、audio、llm router、storage init、agent eval、evolve。
3. 验证自动语音交互。
4. 在真实摄像头和真实 VLM 上验收视觉最小闭环。
5. 开启 Agent 长轮次语音验收。
6. 根据真实日志调 reward 权重和 Bandit arms。
7. 验证本地小模型 provider 的延迟、质量和 fallback。
8. 完成 Orange Pi systemd 部署。
9. 最后考虑云端偏好学习、adapter 训练和策略回传。

## 当前最关键风险

| 风险 | 表现 | 对策 |
| --- | --- | --- |
| VAD 阈值不稳定 | 噪声误触发或检测不到用户说话 | 保持阈值可配置，先用 `check_audio.py` 标定。 |
| faster-whisper 速度不足 | CPU 推理慢，交互延迟高 | 先用 tiny/int8，必要时增加云端 STT。 |
| TTS 文件生成失败 | pyttsx3_file 不生成 wav | 降级到 pyttsx3_say 或接云端 TTS。 |
| 打断误触发 | MOSS 播放自己的声音被当成用户插话 | 提高 interrupt_vad 阈值，必要时关闭打断。 |
| 模块过早复杂化 | 视觉、工具、记忆、RL 同时接入导致无法定位问题 | 严格按阶段推进。 |
| 板端差异 | 开发机能跑，Orange Pi 上音频或摄像头异常 | 先自检硬件，再部署主流程。 |
| 无测试 | 修改后不知道是否破坏主链路 | 先补单元测试和硬件 smoke test。 |

## 验收口径

一个阶段只有满足以下条件，才可以标记为完成：

- 主链路能连续运行。
- 失败类型可复现、可定位。
- 有测试或 smoke script。
- 配置项有说明。
- 文档已更新。
- 不依赖人工记忆才能运行。
