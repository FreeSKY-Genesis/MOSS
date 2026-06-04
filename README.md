# MOSS 个人机器人项目

MOSS 是一个低预算桌面型多模态 Agent 原型，固定硬件路线为 Orange Pi Zero 3 + USB 麦克风 + USB 摄像头 + 小音箱。项目目标不是把大模型硬塞进小板子，而是把 Orange Pi Zero 3 做成稳定的边缘运行时：端侧负责唤醒、VAD、音视频采集、播放、本地缓存、日志、轻量策略选择，以及可选连接经过验收的小模型推理服务；云端负责 STT、LLM、VLM、TTS 等高成本推理，以及后续离线偏好学习。

## 项目定位

MOSS 是一个桌面型个人助理终端，不做移动底盘、机械臂、激光雷达、全屋机器人，也不把本地大模型推理作为主链路。它优先验证四件事：

1. 能稳定听见用户说话。
2. 能把语音转成文本并调用大模型。
3. 能把回复通过语音输出。
4. 能逐步接入视觉、工具、记忆和策略级自我进化。

项目采用“先主链路、后增强能力”的路线。当前最重要的工程原则是不要同时推进太多复杂模块；每个阶段都要有明确验收标准。

## 当前真实状态

| 能力域 | 当前状态 | 说明 |
| --- | --- | --- |
| 语音主链路 | 已实现并确认跑通 | 录音 -> STT -> Qwen LLM -> TTS/播放。 |
| 感知增强 | 已本地验证，语音唤醒需本机实测 | VAD 自动录音、faster-whisper、状态机、可打断播放、语音说 `moss` 唤醒。 |
| 视觉能力 | 框架已实现，待真实硬件/API 验收 | fake/opencv 抓帧、图片预处理、VLM provider、视觉触发、camera smoke。 |
| Agent 工具系统 | LangGraph/ReAct/LLM Planner 框架已实现，待真实长链路验收 | AgentController 保持入口，默认走 LangGraph；可选受控 ReAct runtime；LLM structured planner 判断行为/工具/视觉，LangChain 工具执行。 |
| 记忆系统 | 框架已实现，待长期使用验证 | JSONL 本地事实/偏好记忆、短期记忆、摘要器、敏感信息过滤、轻量 lexical 检索。 |
| 评测和安全 | 基础已实现 | 本地 Agent eval fixture、输入 guardrails、结构化日志。 |
| 自我进化 | Mac 端多策略基础已实现，长期收益待验证 | 日志、可解释 reward、contextual Bandit、style/memory/vision/model/tool/clarify/proactive 策略表、显式反馈 reward、DPO 偏好对导出、post-training manifest 导出。 |
| 端侧模型工程 | 基础接口已实现，真实模型效果待验证 | 本地 chat/completions client、Ollama/llama.cpp 配置、端侧模型 artifact registry、pre-trained 量化模型和 post-trained adapter 元数据。 |
| 板端部署 | 未实现 | deploy 脚本和 systemd service 尚未创建，需要真机验证。 |
| 自动化测试 | 部分实现 | 视觉、Agent、记忆和 TTS 已有基础单元测试，其它模块仍需补。 |

## 已实现主链路

当前主流程位于 `moss/main.py`，开发入口为 `scripts/run_dev.py`。

```text
加载 .env 和 configs/*.yaml
  -> 初始化 SessionManager / ConversationContext
  -> 初始化 AudioRecorder / AudioPlayer
  -> 初始化 STTClient / TTSClient / LLMRouter
  -> 可选初始化 AgentController
  -> 语音说 moss 唤醒
  -> 录音到 data/cache/audio/input.wav
  -> STT 得到 user_text
  -> 直接 LLM 或 Agent 生成 reply
     -> Agent 可走 LangGraph: LLM planner -> RL policy -> memory/tool/clarify/direct -> logging/reward
  -> TTS 合成音频或直接输出
  -> 播放回复，支持语音或回车打断
  -> 进入下一轮
```

当前主链路是同步式单进程循环，适合调试。默认仍保留直接 LLM 路径；开启 `agent.enabled=true` 后才接入 Agent planner、工具、记忆、日志和 reward。后续扩展时应保持基础语音链路可单独运行，避免视觉、工具或自我进化模块破坏基础语音能力。

## 快速开始

安装 Python 依赖：

```bash
python -m pip install -r requirements.txt
```

准备 `.env`：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
# 使用 OpenAI provider 时：
OPENAI_API_KEY=替换为你的_openai_api_key
```

运行单项检查：

```bash
python scripts/check_audio.py
python scripts/check_tts.py
python scripts/check_camera.py
```

启动开发机主链路：

```bash
python scripts/run_dev.py
```

如果只想验证音频或摄像头硬件，自检脚本不应强制依赖 LLM API key。`LLMRouter` 已改为惰性初始化，只有真正调用模型时才读取 provider key。

## 目录结构

| 目录 | 职责 | 当前成熟度 |
| --- | --- | --- |
| `configs/` | 运行配置、模型配置、音频配置、未来视觉/Agent/reward/logging/edge 配置 | 部分可用 |
| `scripts/` | 开发启动、自检、初始化、导出、同步脚本 | 部分可用 |
| `moss/core/` | 会话、上下文、状态机、未来运行时基础设施 | 部分可用 |
| `moss/audio/` | 录音、播放、VAD、STT、TTS、唤醒 | 部分可用 |
| `moss/llm/` | Qwen/OpenAI/本地 chat-completions 模型路由、模型客户端和端侧模型 registry | 部分可用 |
| `moss/vision/` | 摄像头、图像预处理、VLM、视觉触发 | 框架可用 |
| `moss/agent/` | LangGraph 编排、LLM Planner、工具策略、风格策略、回复构建 | 框架可用，长链路待验收 |
| `moss/memory/` | 短期/长期/偏好记忆 | 框架可用 |
| `moss/evolve/` | Reward、contextual Bandit、策略管理、显式反馈、偏好构建、post-training manifest | 部分可用 |
| `moss/logging/` | turn 级事件日志、指标、读写工具 | 部分可用 |
| `moss/storage/` | SQLite 初始化和迁移 | 部分可用 |
| `moss/edge/` | Orange Pi 健康检查、设备信息、进程/网络监控 | 未实现 |
| `deploy/` | systemd 和板端部署脚本 | 未实现 |
| `docs/` | 架构、路线图、模块设计和交付说明 | 已补齐基础文档 |
| `tests/` | 自动化测试 | 部分实现 |
| `data/` | 本地数据库、缓存、日志、记忆、导出数据 | 运行时数据目录 |

## 推荐阅读顺序

1. `PROJECT.md`：项目总图、边界、当前事实和近期工作队列。
2. `docs/project_status.md`：已实现、待验证、未实现模块清单。
3. `docs/architecture.md`：边缘运行时、云端大脑、云端学习层架构。
4. `docs/roadmap.md`：阶段路线和验收标准。
5. `docs/audio_pipeline.md`：当前最核心的语音链路。
6. `docs/vision_pipeline.md`：下一阶段视觉能力设计。
7. `docs/agent_design.md`：Agent planner、executor 和工具协议。
8. `docs/agent_topology.md`：多个 Agent 节点之间的调用关系和 LangGraph 图。
9. `docs/self_evolution_design.md`：策略级自我进化设计。
10. 各目录下的 `README.md` 和 `AGENT.md`：具体模块职责和开发规则。

## 阶段路线

| 阶段 | 目标 | 主要交付物 | 验收标准 |
| --- | --- | --- | --- |
| 语音最小闭环 | 语音最小闭环 | 录音、STT、LLM、TTS/播放 | 连续 20 轮不崩溃，错误可定位。 |
| 感知增强 | 感知增强 | VAD、faster-whisper、FSM、可打断播放 | 连续 10-20 轮自动语音交互稳定。 |
| 视觉按需接入 | 视觉按需接入 | 摄像头抓帧、图像压缩、VLM、视觉触发 | “看看这个”类指令可稳定回答。 |
| Agent 工具系统 | Agent 工具系统 | LangGraph runtime、LLM Planner、Tool Registry、基础工具 | 能可靠判断是否调用工具并返回结构化结果。 |
| 记忆系统 | 记忆系统 | 短期上下文、摘要、长期记忆、偏好记忆 | 多轮任务上下文不丢失，偏好可查询。 |
| 自我进化 | 自我进化 | Event Logger、Reward Engine、RLPolicyManager、Contextual Bandit、DPO 偏好对导出 | 多类策略能根据日志和 reward 产生可解释变化。 |
| 端侧模型工程 | 本地/端侧模型工程 | 本地推理服务接入、模型 artifact registry、post-training manifest | 不训练模型、不提交权重；能解释 base artifact、adapter 和偏好数据来源。 |
| Orange Pi 部署 | Orange Pi 部署 | systemd、健康检查、日志轮转、启动脚本 | 开机后稳定自启动，故障可恢复。 |

## 当前最高优先级问题

1. 测试体系仍不完整：视觉、Agent、记忆、自我进化关键纯逻辑已有基础单测，但硬件和长链路覆盖不足。
2. 部署入口尚未创建：`deploy/*.sh` 和 `deploy/systemd/moss.service` 未实现。
3. VAD 开始录音时会重复记录触发 chunk，可能影响音频质量。
4. weather/web_search 还没有真实 provider。
5. SQLite 表已能初始化，但主运行数据目前仍以 JSONL 日志和 JSONL 记忆为主。

## 工程原则

- 不把占位目录描述成已实现能力。
- 每个阶段先定义验收标准，再写代码。
- 硬件相关代码必须可 mock，不能让单元测试依赖真实麦克风、音箱、摄像头或 API key。
- 配置项应放在 YAML 或 `.env`，不要散落在代码里。
- 自我进化先做策略层在线优化，不做端侧重型训练。
- 本地小模型可以作为可选推理服务接入，但模型下载、量化、adapter 上线和效果验收必须显式记录。
- 风格奖励永远不能盖过任务奖励；MOSS 可以稍微不够优雅，但不能不可靠。
