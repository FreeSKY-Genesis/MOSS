# 项目当前状态

本文档记录 MOSS 仓库当前真实工程状态。它的目的不是描述理想系统，而是明确哪些能力已经实现、哪些只是代码方案、哪些仍是空目录或占位文件。

## 总体结论

当前项目已经完成第一阶段语音主链路验证：录音 -> STT -> LLM -> TTS/播放。这证明最小 I/O 闭环成立。用户已在本地机器验证 v0.2 感知增强。v0.3 视觉、v0.4 Agent 工具系统、v0.5 记忆系统已经有第一版框架实现。Mac 端日志、SQLite 初始化、reward、Bandit 策略和 DPO 偏好对导出已落地。真实 VLM、外部网络工具和长期运行仍需验收。板端部署和 edge health 暂不实现。

## 已实现能力

| 能力 | 文件 | 当前说明 |
| --- | --- | --- |
| 开发启动入口 | `scripts/run_dev.py` | 设置项目根目录，调用 `moss.main.run_dev()`。 |
| 应用入口 | `moss/app.py` | 包装 `run_dev()`，可作为包入口。 |
| 主循环编排 | `moss/main.py` | 同步式语音对话循环，串联录音、STT、LLM、TTS、播放。 |
| 固定录音 | `moss/audio/recorder.py` | `record_to_file()` 使用 sounddevice 录制 WAV。 |
| VAD 录音 | `moss/audio/recorder.py` | `record_until_silence()` 已实现，但需要修复触发 chunk 重复问题并实测。 |
| 音频播放 | `moss/audio/player.py` | 支持完整播放 WAV。 |
| 可打断播放 | `moss/audio/player.py` | 支持分块播放并检测 stop_event，仍需实测。 |
| 手动播报打断 | `moss/audio/interrupt.py` | 播放期间可按回车设置 stop_event，终端表现仍需实测。 |
| 能量 VAD | `moss/audio/vad.py` | 根据 RMS 阈值判断语音段。 |
| 打断监听 | `moss/audio/vad.py` | 播放期间后台监听用户插话。 |
| STT 客户端 | `moss/audio/stt.py` | 支持 manual 和 faster_whisper 后端。 |
| TTS 客户端 | `moss/audio/tts.py` | 支持 manual、pyttsx3_say、pyttsx3_file、macOS say 生成 WAV；直接朗读后端不支持分块打断。 |
| 语音唤醒 | `moss/audio/wakeword.py` | 当前通过短录音 + STT 匹配 `moss`，真实低功耗 wake word 模型未接入。 |
| Qwen 客户端 | `moss/llm/client_qwen.py` | OpenAI-compatible chat API 封装。 |
| OpenAI 客户端 | `moss/llm/client_openai.py` | OpenAI Responses API 封装，默认模型可配置为 `gpt-5.5`。 |
| 模型路由 | `moss/llm/router.py` | 支持 qwen/openai/chatgpt provider，惰性初始化。 |
| 系统提示词 | `moss/llm/prompts.py` | 定义 MOSS 中文回答风格和能力边界。 |
| 视觉触发 | `moss/vision/vision_trigger.py` | 关键词判断是否需要按需视觉。 |
| 摄像头抓帧 | `moss/vision/camera.py` | 支持 fake 和 opencv backend。 |
| 图片预处理 | `moss/vision/image_preprocess.py` | 支持 copy 和 pillow backend，限制图片大小。 |
| VLM 客户端 | `moss/vision/vlm.py` | 支持 fake 和 chat_completions VLM；后者表示协议，不限定模型厂商。 |
| Agent Planner | `moss/agent/planner.py` | 输出结构化 direct/tool/vision/clarify 决策。 |
| Agent Executor | `moss/agent/executor.py` | 工具执行返回结构化 `ToolResult`。 |
| Agent Controller | `moss/agent/controller.py` | 串联 planner、tools、memory、LLM。 |
| 第一批工具 | `moss/agent/tools/*.py` | system_status、note、reminder、camera_describe、weather/web_search 未配置返回。 |
| 记忆系统 | `moss/memory/` | JSONL store、长期事实、偏好记忆、短期记忆、敏感信息过滤。 |
| 日志系统 | `moss/logging/` | turn/tool JSONL 日志、脱敏写入、基础指标。 |
| SQLite 初始化 | `moss/storage/` | 可重复 migrations，初始化 sessions/turns/tool_events/rewards/policy_arms 表。 |
| Reward Engine | `moss/evolve/reward_engine.py` | 基于成功、工具结果、延迟、记忆使用计算可解释 reward。 |
| Bandit 策略 | `moss/evolve/bandit.py` | 低风险回答长度策略的 epsilon-greedy 选择和更新。 |
| 偏好对导出 | `moss/evolve/preference_builder.py` | 从日志构建 DPO chosen/rejected 数据。 |
| 短期上下文 | `moss/core/context.py` | 保留最近若干轮 user/assistant 消息。 |
| 会话管理 | `moss/core/session.py` | 生成 session_id、turn_id、created_at。 |
| 状态机 | `moss/core/fsm.py` | 定义 IDLE、LISTENING、THINKING、SPEAKING 等状态。 |
| 配置加载 | `moss/utils/config.py` | 加载 YAML、解析项目路径、创建目录。 |
| 环境变量加载 | `moss/utils/env.py` | 简单 `.env` 加载器。 |
| 音频自检 | `scripts/check_audio.py` | 调用 VAD 录音并回放。 |
| TTS 自检 | `scripts/check_tts.py` | 合成或朗读测试文本。 |

## 待验证能力

这些能力有代码，但不能算已完成，因为还没有稳定运行验收记录。

| 能力 | 验证内容 | 风险 |
| --- | --- | --- |
| OpenCV 摄像头 | 目标开发机和 Orange Pi 能否稳定抓帧 | 摄像头设备号和驱动差异。 |
| 语音唤醒 | 说 `moss` 后是否稳定进入主录音 | 当前依赖 STT，受延迟、口音和噪声影响。 |
| 手动播报打断 | 播放期间按回车是否稳定停止播报 | 不同终端 stdin 行为可能不同。 |
| 真实 VLM | 图片能否被真实 provider 正确理解 | API key、模型名、图片大小和接口格式需实测。 |
| Agent 主链路 | `agent.enabled=true` 后连续语音对话是否稳定 | Planner 规则还比较简单。 |
| 记忆写入 | 显式事实/偏好是否按预期保存和检索 | 敏感信息过滤仍需增强。 |
| weather/web_search | 接入真实 provider 后是否稳定 | 当前只返回 `not_configured`。 |

## 未实现能力

| 能力域 | 目录 | 当前状态 |
| --- | --- | --- |
| 边缘监控 | `moss/edge/` | 计划模块，具体代码文件尚未创建。 |
| 部署脚本 | `deploy/` | shell 脚本和 service 尚未创建。 |
| 自动化测试 | `tests/` | v0.3-v0.6 关键纯逻辑已有第一批测试，其它硬件和长链路仍需补。 |

## 当前 review 发现的问题

1. 测试体系仍不完整，但 v0.3-v0.6 关键纯逻辑已有第一批单元测试。
2. deploy 和 systemd 入口尚未创建，无法板端部署。
3. `record_until_silence()` 在开始录音时重复保存触发 chunk。
4. weather/web_search 尚未接真实 provider。
5. SQLite 表已初始化，但主运行数据目前仍以 JSONL 日志和 JSONL 记忆为主。

## 近期建议

第一优先级不是继续加新功能，而是让已有主链路可验证、可维护：

1. 在真实摄像头和真实 VLM 上验收 v0.3。
2. 开启 `agent.enabled=true` 做 10-20 轮语音主链路验收。
3. 根据真实 turn 日志调 reward 权重和 Bandit arms。
4. 接入真实 weather/web_search provider。
5. Mac 端稳定后再补齐部署脚本和 edge health。

## 完成定义

一个模块只有同时满足以下条件，才能从“待验证/未实现”移动到“已实现”：

- 有实际代码。
- 有配置说明。
- 有测试或 smoke script。
- 有错误兜底。
- 有验收记录。
- 文档已更新。
