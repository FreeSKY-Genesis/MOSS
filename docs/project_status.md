# 项目当前状态

本文档记录 MOSS 仓库当前真实工程状态。它的目的不是描述理想系统，而是明确哪些能力已经实现、哪些只是代码方案、哪些仍是空目录或占位文件。

## 总体结论

当前项目已经完成语音主链路验证：录音 -> STT -> LLM -> TTS/播放。这证明最小 I/O 闭环成立。用户已在本地机器验证感知增强。视觉、Agent 工具系统、记忆系统已经有基础框架实现。Agent 层已新增 LangGraph 运行时、LangChain runnable 规划器、LangChain 记忆抽取器、LangChain BaseTool 工具协议和 LangGraph ToolNode 执行器；默认行为/工具/视觉判断不再使用关键词规则。LangGraph 单元测试和 fake LLM 冒烟检查已跑通，真实语音长链路仍需验收。Mac 端日志、SQLite 初始化、可解释奖励、上下文 Bandit 多策略、显式反馈奖励、DPO 偏好对导出、端侧模型产物登记表和训练后流程清单导出已落地。副作用工具确认、外部查询 provider、记忆覆盖/删除和 VAD chunk 回归测试已补齐。真实 VLM、本地/端侧大模型效果、外部网络服务、长期运行和策略收益仍需验收。板端部署和边缘健康检查暂不实现。

## 已实现能力

| 能力 | 文件 | 当前说明 |
| --- | --- | --- |
| 开发启动入口 | `scripts/run_dev.py` | 设置项目根目录，调用 `moss.main.run_dev()`。 |
| 应用入口 | `moss/app.py` | 包装 `run_dev()`，可作为包入口。 |
| 主循环编排 | `moss/main.py` | 同步式语音对话循环，串联录音、STT、LLM、TTS、播放。 |
| 固定录音 | `moss/audio/recorder.py` | `record_to_file()` 使用 sounddevice 录制 WAV。 |
| VAD 录音 | `moss/audio/recorder.py` | `record_until_silence()` 已实现，触发 chunk 重复和 `pre_roll_ms=0` 丢首帧问题已修复并有 fake InputStream 回归测试；仍需真机实测。 |
| 音频播放 | `moss/audio/player.py` | 支持完整播放 WAV。 |
| 可打断播放 | `moss/audio/player.py` | 支持分块播放并检测 stop_event，仍需实测。 |
| 手动播报打断 | `moss/audio/interrupt.py` | 播放期间可按回车设置 stop_event，终端表现仍需实测。 |
| 能量 VAD | `moss/audio/vad.py` | 根据 RMS 阈值判断语音段。 |
| 打断监听 | `moss/audio/vad.py` | 播放期间后台监听用户插话。 |
| STT 客户端 | `moss/audio/stt.py` | 支持 manual 和 faster_whisper 后端。 |
| TTS 客户端 | `moss/audio/tts.py` | 支持 manual、pyttsx3_say、pyttsx3_file、macOS say 生成 WAV；直接朗读后端不支持分块打断。 |
| 语音唤醒 | `moss/audio/wakeword.py` | 当前通过短录音 + STT 匹配 `moss`，真实低功耗 wake word 模型未接入。 |
| Qwen 客户端 | `moss/llm/client_qwen.py` | OpenAI 兼容 chat API 封装。 |
| OpenAI 客户端 | `moss/llm/client_openai.py` | OpenAI Responses API 封装，默认模型可配置为 `gpt-5.5`。 |
| 通用 chat/completions 客户端 | `moss/llm/client_chat_completions.py` | 支持本地 OpenAI 兼容服务，例如 Ollama、llama.cpp server、vLLM；无 API key 时不发送 Authorization。 |
| 模型路由 | `moss/llm/router.py` | 支持 qwen/openai/chatgpt/local/ollama/llama_cpp/chat_completions 等服务提供方，惰性初始化。 |
| 端侧模型登记表 | `moss/llm/model_registry.py` | 从 `configs/models.yaml` 读取预训练量化模型和后训练 adapter 元数据，不提交模型文件。 |
| 系统提示词 | `moss/llm/prompts.py` | 定义 MOSS 中文回答风格和能力边界。 |
| 视觉触发 | `moss/vision/vision_trigger.py` | 关键词判断是否需要按需视觉。 |
| 摄像头抓帧 | `moss/vision/camera.py` | 支持 fake 和 opencv 后端。 |
| 图片预处理 | `moss/vision/image_preprocess.py` | 支持 copy 和 pillow 后端，限制图片大小。 |
| VLM 客户端 | `moss/vision/vlm.py` | 支持 fake 和 chat_completions VLM；后者表示协议，不限定模型厂商。 |
| LangGraph Agent 运行时 | `moss/agent/graph_runtime.py` | 编排记忆、LLM 规划器、工具/直接回答/澄清、日志和奖励；单元测试和 fake LLM 冒烟检查已跑通，真实语音长链路待验收。 |
| ReAct Agent 运行时 | `moss/agent/react_runtime.py` | 可选受控 ReAct 运行时：Reason -> Act -> Observe -> Final，最多一次工具调用；单元测试已覆盖，真实语音长链路待验收。 |
| Agent 输入护栏 | `moss/agent/guardrails.py` | 输入侧敏感关键词阻断和高风险确认升级，轻量规则版。 |
| LangChain Agent 链 | `moss/agent/chains.py` | 使用 LangChain 提示词、runnable、聊天模型适配器和 JSON 解析器组织规划/记忆抽取链。 |
| LLM 规划器 | `moss/agent/llm_planner.py` | 通过 LangChain runnable 输出结构化 `PlanDecision`。 |
| LLM 记忆抽取器 | `moss/agent/memory_extractor.py` | 通过 LangChain runnable 判断是否写入长期事实/偏好。 |
| Agent 旧规划器 | `moss/agent/planner.py` | 旧关键词规则规划器，仅手动离线调试。 |
| Agent 执行器 | `moss/agent/executor.py` | 通过 LangGraph `ToolNode` 执行 LangChain `BaseTool`，返回结构化 `ToolResult`，支持确认和超时。 |
| Agent 控制器 | `moss/agent/controller.py` | 保持 `handle_turn()` 入口，内部可选择 LangGraph 或旧运行时。 |
| 基础工具 | `moss/agent/tools/*.py` | system_status、note、reminder、camera_describe 可用；weather 支持 wttr_in/http_json，web_search 支持 brave/http_json，默认 disabled。 |
| 工具确认流 | `moss/agent/controller.py` | note/reminder 等副作用工具默认 pending confirmation，用户确认后执行，取消或超时则失效。 |
| 记忆系统 | `moss/memory/` | JSONL 存储、长期事实、偏好记忆、短期记忆、敏感信息过滤、覆盖和删除。 |
| Agent 评测 | `moss/eval/` + `scripts/eval_agent.py` | 本地评测用例，可检查规划决策、工具和回复，不依赖真实 API key。 |
| 日志系统 | `moss/logging/` | 对话轮次/工具 JSONL 日志、脱敏写入、基础指标。 |
| SQLite 初始化 | `moss/storage/` | 可重复执行迁移，初始化 sessions/turns/tool_events/rewards/policy_arms 表。 |
| 奖励引擎 | `moss/evolve/reward_engine.py` | 基于成功、工具结果、延迟、记忆使用、显式反馈、视觉/模型/工具策略计算可解释奖励。 |
| RL 策略管理 | `moss/evolve/policy_manager.py` | 统一选择风格、记忆、视觉、模型、工具、澄清和主动性策略，保证单轮只探索一个变量。 |
| Bandit 策略 | `moss/evolve/bandit.py` | 支持上下文 key 的 epsilon-greedy 选择和更新。 |
| 显式反馈识别 | `moss/evolve/feedback.py` | 识别 positive/negative/too_long/need_detail，用作奖励组件。 |
| 偏好对导出 | `moss/evolve/preference_builder.py` | 从日志构建 DPO chosen/rejected 数据。 |
| 训练后流程清单 | `moss/evolve/post_training.py` + `scripts/export_post_training.py` | 根据模型登记表和偏好对导出 SFT/DPO/LoRA/QLoRA 流程清单，不执行训练。 |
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
| 真实 VLM | 图片能否被真实服务提供方正确理解 | API key、模型名、图片大小和接口格式需实测。 |
| Agent 主链路 | `agent.enabled=true` 后连续语音对话是否稳定 | 真实 LLM JSON 稳定性和长语音链路仍需验收。 |
| 记忆写入 | 显式事实/偏好是否按预期保存和检索 | 敏感信息过滤仍需增强。 |
| 本地/端侧模型推理 | Ollama、llama.cpp server 或小模型在目标设备上的延迟、质量和内存占用 | 当前只有通用 HTTP 客户端、配置和登记表；真实模型选择、量化、提示词适配需实测。 |
| 后训练 adapter | 离线 SFT/DPO/LoRA/QLoRA 产物是否提升 MOSS 任务效果 | 当前只导出流程清单，不训练也不上线 adapter。 |
| weather/web_search | 接入真实服务提供方后是否稳定 | provider 已实现并有 fake response 测试；真实网络和 API key 仍需验收。 |

## 未实现能力

| 能力域 | 目录 | 当前状态 |
| --- | --- | --- |
| 边缘监控 | `moss/edge/` | 计划模块，具体代码文件尚未创建。 |
| 部署脚本 | `deploy/` | shell 脚本和 service 尚未创建。 |
| 自动化测试 | `tests/` | 视觉、Agent、记忆、自我进化关键纯逻辑已有基础测试，其它硬件和长链路仍需补。 |

## 当前 review 发现的问题

1. 测试体系仍不完整，但视觉、Agent、记忆、自我进化关键纯逻辑、外部工具 fake provider 和 VAD 录音边界已有基础单元测试。
2. deploy 和 systemd 入口尚未创建，无法板端部署。
3. weather/web_search 已有 provider 适配，但真实服务配置和网络稳定性仍需验收。
4. SQLite 表已初始化，但主运行数据目前仍以 JSONL 日志和 JSONL 记忆为主。

## 近期建议

第一优先级不是继续加新功能，而是让已有主链路可验证、可维护：

1. 在真实摄像头和真实 VLM 上验收视觉链路。
2. 开启 `agent.enabled=true` 做 10-20 轮语音主链路验收。
3. 根据真实对话轮次日志调奖励权重和 Bandit 动作。
4. 接入真实 weather/web_search 服务提供方。
5. Mac 端稳定后再补齐部署脚本和边缘健康检查。

## 完成定义

一个模块只有同时满足以下条件，才能从“待验证/未实现”移动到“已实现”：

- 有实际代码。
- 有配置说明。
- 有测试或冒烟检查脚本。
- 有错误兜底。
- 有验收记录。
- 文档已更新。
