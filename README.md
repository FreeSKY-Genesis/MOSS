# MOSS 多模态智能体项目

[![CI](https://github.com/FreeSKY-Genesis/personal-robot/actions/workflows/ci.yml/badge.svg)](https://github.com/FreeSKY-Genesis/personal-robot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Status: Prototype](https://img.shields.io/badge/status-prototype-orange.svg)](docs/project_status.md)

MOSS 是一个 Python 3.10+ 桌面/边缘多模态 Agent 原型，目标硬件路线是 Orange Pi Zero 3 + USB 麦克风 + USB 摄像头 + 小音箱。当前阶段先在 Mac 端跑顺完整链路，再迁移到 Orange Pi。

MOSS 不把大模型硬塞进小板子。边缘端负责唤醒、VAD、音视频采集、播放、本地缓存、日志和轻量策略选择；云端或局域网服务负责 STT、LLM、VLM、TTS 等高成本推理。

<p align="center">
  <img src="docs/assets/Figure.png" alt="MOSS 项目艺术图" width="100%">
</p>

<p align="center">
  <em>以边缘终端承载感知和交互，以模型服务完成高成本推理，逐步接入视觉、工具、记忆和策略级自我进化。</em>
</p>

## 项目定位

MOSS 是桌面型个人助理终端，不做移动底盘、机械臂、激光雷达、全屋机器人，也不把未验收的本地大模型推理作为主链路。

当前优先验证四件事：

1. 稳定听见用户说话。
2. 将语音转成文本并调用大模型。
3. 将回复通过语音输出。
4. 逐步接入视觉、工具、记忆和策略级自我进化。

项目采用“先主链路、后增强能力”的路线。文档中所有能力都按“已实现、待验证、未实现”区分，不把代码框架或占位目录写成稳定能力。

## 当前状态

一句话概括：语音主链路已实现并确认跑通；感知增强已由用户本地验证；视觉、Agent、工具、记忆、日志、RL 策略和端侧模型工程已有基础框架；真实 VLM、真实外部工具、长轮次 Agent 语音链路、长期策略收益和 Orange Pi 部署仍需验收或暂缓。

| 能力域 | 当前状态 | 关键说明 |
| --- | --- | --- |
| 语音主链路 | 已跑通 | `scripts/run_dev.py` -> `moss.main.run_dev()`；录音 -> STT -> LLM -> TTS/播放。默认 LLM provider 是 Qwen。 |
| 感知增强 | Mac 端已验证，板端待复验 | VAD、faster-whisper、状态机、可打断播放、基于 STT 的 `moss` 唤醒已有代码；VAD 录音边界已有回归测试。 |
| 视觉按需接入 | 框架已实现，真实链路待验收 | 支持 fake/opencv 抓帧、图片预处理、VLM fake/chat_completions provider、视觉触发和摄像头冒烟检查。 |
| Agent / 工具 | 框架已实现，长链路待验收 | 默认 `agent.enabled=true`、`runtime=langgraph`；LLM planner 优先 tool-calling，必要时走 LangChain runnable；note/reminder 默认确认后执行。 |
| 记忆和摘要 | 框架已实现，长期使用待验证 | JSONL 长期事实/偏好记忆、短期记忆、LLM 当前 session 滚动摘要、敏感信息过滤、覆盖和删除已具备基础能力。 |
| RL / 自我进化 | Mac 端基础已落地 | 结构化日志、SQLite 迁移、奖励引擎、上下文 Bandit、多策略管理、显式反馈奖励、DPO 偏好对和后训练清单导出已实现。 |
| 端侧模型工程 | 接口已实现，效果待验证 | 支持本地 OpenAI-compatible chat/completions 服务、Ollama/llama.cpp/vLLM 类配置、模型产物登记表和 adapter 元数据；不下载、训练或提交权重。 |
| 部署 / 边缘健康检查 | 暂不实现 | `scripts/run_edge.py` 显式禁用；`deploy/` 和 `moss/edge/` 只保留边界，不新增假脚本或空 service。 |
| 自动化测试 | 基础覆盖已有，仍不完整 | 当前有 32 个 `test_*.py` 文件；测试不依赖真实硬件、API key、模型下载或网络。 |

## 快速开始

安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

准备根目录 `.env`。默认模型 provider 是 Qwen：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
```

如果把 `configs/models.yaml` 改为 OpenAI provider，再提供：

```bash
OPENAI_API_KEY=替换为你的_openai_api_key
```

OpenAI provider 通过 OpenAI-compatible Responses API 代理调用；具体 `base_url`、模型名和超时等参数只在本地 `configs/models.yaml` 中配置，不在 README 暴露服务器地址。

常用验证和启动：

```bash
python3 -m pytest -q
python3 scripts/init_db.py
python3 scripts/check_audio.py
python3 scripts/check_tts.py
python3 scripts/check_camera.py
python3 scripts/run_dev.py
```

硬件自检脚本不应强制依赖 LLM API key。`LLMRouter` 使用惰性初始化，只有真正调用模型时才读取服务密钥。

## 主链路

开发入口是 `scripts/run_dev.py`，核心流程位于 `moss/main.py`。

```text
加载根目录 .env 和 configs/*.yaml
  -> 初始化 SessionManager / ConversationContext / StateMachine
  -> 按 dev.runtime.summary 初始化当前 session 滚动摘要
  -> 初始化 AudioRecorder / AudioPlayer
  -> 初始化 STTClient / TTSClient / LLMRouter
  -> agent.enabled=true 时初始化 AgentController
  -> 用户语音说 moss 唤醒，当前通过短录音 + STT 匹配实现
  -> 录音到 data/cache/audio/input.wav
  -> STT 得到用户文本 user_text
  -> 生成回复
     -> agent.enabled=true：LangGraph Agent -> LLM planner -> 策略选择 -> 记忆/工具/澄清/直接回答 -> 日志/奖励
     -> agent.enabled=false：直接调用 LLMRouter.chat()，并按需做会话摘要
  -> TTS 合成音频或直接朗读
  -> 播放回复，支持语音或回车打断
  -> 进入下一轮
```

主链路仍是同步式单进程循环，适合调试。视觉、工具、记忆和策略优化通过 `AgentController` 或工具边界接入，不让 `moss.main` 直接承担复杂业务。

## 能力地图

| 模块 | 职责 | 当前边界 |
| --- | --- | --- |
| `moss/audio/` | 录音、播放、VAD、STT、TTS、语音唤醒 | 硬件差异仍需 Mac/Orange Pi 分别验收。 |
| `moss/llm/` | Qwen/OpenAI/本地 chat-completions 路由、LangChain 适配器、模型登记表 | provider 只读环境变量；模型权重和 adapter 不进仓库。 |
| `moss/vision/` | 摄像头抓帧、图片预处理、VLM、视觉触发 | fake/opencv 框架已具备，真实摄像头/VLM 待验收。 |
| `moss/agent/` | LangGraph/ReAct 运行时、LLM planner、executor、回复构建、护栏 | 默认走 LangGraph；真实语音长链路仍需 10-20 轮验收。 |
| `moss/agent/tools/` | system_status、note、reminder、camera_describe、weather、web_search | 外部服务 provider 已实现但默认禁用；副作用工具走确认流。 |
| `moss/memory/` | 短期记忆、长期事实、偏好记忆、当前 session 摘要 | 摘要不等同长期记忆；长期记忆仍需真实使用验证。 |
| `moss/evolve/` | 奖励、上下文 Bandit、策略管理、显式反馈、偏好数据导出 | 只做轻量策略优化和离线训练数据准备。 |
| `moss/logging/` | turn 级事件日志、工具日志、指标、读写工具 | 默认不能让主循环崩溃。 |
| `moss/storage/` | SQLite 初始化和迁移 | 可重复执行；主运行数据仍以 JSONL 日志/记忆为主。 |
| `moss/edge/`、`deploy/` | 未来 Orange Pi 部署和边缘健康检查 | 当前暂缓，不实现假入口。 |

## RL / 自我进化

MOSS 的自我进化不是端侧训练大模型，而是“可解释奖励 + 上下文 Bandit + 离线偏好数据导出”。Mac/Orange Pi 端只做轻量策略选择和日志记录；SFT、DPO、LoRA、QLoRA 等训练流程只导出清单和数据位置，不在主链路或板端执行。

当前 7 类策略由 `moss/evolve/policy_manager.py` 和 `configs/rewards.yaml` 管理：

| 策略 | 作用 | 默认动作 | 动作集合 |
| --- | --- | --- | --- |
| `style` | 控制回答长度 | `balanced` | `brief`、`balanced`、`detailed` |
| `memory` | 控制长期事实/偏好读取范围 | `use_all` | `no_memory`、`use_preferences`、`use_facts`、`use_all` |
| `vision` | 控制视觉调用倾向 | `planner_only` | `planner_only`、`ask_before_vision`、`no_vision`、`prefer_vision` |
| `model` | 控制模型档位 | `default` | `default`、`fast`、`strong` |
| `tool` | 控制工具执行前策略 | `planner` | `planner`、`tool_safe`、`tool_fast`、`tool_minimal`、`ask_first` |
| `clarify` | 控制不确定时是否追问 | `planner` | `planner`、`ask_when_uncertain`、`direct_when_low_risk` |
| `proactive` | 控制主动性 | `low` | `low`、`medium`、`high` |

每轮只允许 `explore_policy_order` 中第一个启用策略探索，其它策略使用默认或当前最优动作，并用同一轮 reward 更新。这样可以让策略变化可归因，避免同时改变回答长度、工具策略、视觉策略和模型档位导致无法判断收益来源。

奖励由 `moss/evolve/reward_engine.py` 计算：

| 奖励组件 | 正向信号 | 负向信号 |
| --- | --- | --- |
| 任务成功 | turn 成功、工具成功、视觉成功、模型档位命中 | 工具失败、异常、该看图却跳过视觉 |
| 成本和延迟 | 快速模型完成任务、必要时使用强模型 | 响应过慢、不必要视觉调用 |
| 记忆使用 | 合理读取长期事实或偏好 | 把一次性任务误当长期偏好仍需继续防护 |
| 显式反馈 | 用户表达“对”“不错”“继续” | 用户表达“不对”“太长了”“说重点”“展开讲” |

策略表持久化在 `data/memory/policies/`，奖励日志写入 `data/logs/rewards/rewards.jsonl`。`scripts/export_logs.py` 输出 turn 指标和 DPO chosen/rejected 偏好对；`scripts/export_post_training.py` 生成后训练流程清单，只描述数据、目标方法和产物路径，不执行训练、不下载模型、不提交权重。

当前 RL 仍属于基础能力：策略选择、奖励计算、显式反馈、偏好对导出和多策略 Bandit 已实现，但长期收益、真实用户反馈质量、本地/端侧模型效果和离线训练产物是否提升 MOSS 任务表现仍需持续验收。

## 脚本速查

| 任务 | 命令 | 说明 |
| --- | --- | --- |
| 运行开发主链路 | `python3 scripts/run_dev.py` | 需要音频设备和当前模型 provider 的 API key。 |
| 音频自检 | `python3 scripts/check_audio.py` | 需要麦克风和扬声器权限。 |
| TTS 自检 | `python3 scripts/check_tts.py` | 需要本地 TTS/audio 支持。 |
| 摄像头自检 | `python3 scripts/check_camera.py` | 需要摄像头权限；VLM 可用 fake 或真实 provider。 |
| 初始化数据库 | `python3 scripts/init_db.py` | 执行 SQLite migrations，可重复运行。 |
| 导出日志和 DPO 数据 | `python3 scripts/export_logs.py` | 输出 turn 指标和偏好对。 |
| 导出训练后流程清单 | `python3 scripts/export_post_training.py` | 只导出 manifest，不执行训练。 |
| 查看本地策略 | `python3 scripts/sync_policy.py` | 当前只查看本地多策略 Bandit，不做云同步。 |
| Agent 本地评测 | `python3 scripts/eval_agent.py` | 使用本地 fixture，不依赖真实 API key。 |
| 板端入口 | `python3 scripts/run_edge.py` | 当前显式禁用，会提示改用 Mac 开发入口。 |
| 运行测试 | `python3 -m pytest -q` | 单元测试不得依赖真实硬件、API key、模型下载或网络。 |

## 配置入口

当前主链路会加载 `configs/*.yaml` 和根目录 `.env`。

| 配置 | 作用 | 默认状态 |
| --- | --- | --- |
| `configs/dev.yaml` | 缓存路径、上下文轮数、监听模式、打断开关、当前 session 滚动摘要 | `listen_mode=vad`、`interrupt_enabled=true`、`summary.enabled=true` |
| `configs/audio.yaml` | 录音参数、主 VAD、wakeword_vad、interrupt_vad、语音唤醒词、STT、TTS | 主链路使用中 |
| `configs/models.yaml` | LLM provider、模型名、API 地址、本地模型服务、端侧模型登记表、训练后流程清单 | 默认 `provider=qwen`、`model=qwen-plus` |
| `configs/agent.yaml` | Agent 开关、运行时、规划器、记忆抽取、工具配置、确认流 | 默认 `agent.enabled=true`、`runtime=langgraph`、planner/memory extractor 使用 LLM，`fallback=none` |
| `configs/vision.yaml` | 摄像头、图像预处理、VLM、视觉触发词 | 框架可用 |
| `configs/rewards.yaml` | 奖励权重、探索顺序、多策略 Bandit | 可用 |
| `configs/logging.yaml` | 事件日志路径和开关 | 可用 |
| `configs/edge.yaml` | 板端配置预留 | 占位 |

密钥只能放 `.env` 或系统环境变量，不能写进 YAML。服务 provider 模块只读取环境变量，不负责自行寻找 `.env`；入口脚本必须先加载根目录 `.env`。

## 路线和优先级

| 阶段 | 当前状态 | 下一步验收 |
| --- | --- | --- |
| 语音最小闭环 | 已实现并确认跑通 | 连续多轮不崩溃，错误可定位。 |
| 感知增强 | Mac 端已验证，Orange Pi 待复验 | 连续 10-20 轮自动语音交互稳定。 |
| 视觉按需接入 | 框架已实现，真实摄像头/VLM 待验收 | “看看这个”类指令可稳定回答。 |
| Agent 工具系统 | 框架已实现，真实语音长链路待验收 | 能可靠判断是否调用工具并返回结构化结果。 |
| 记忆系统 | 框架已实现，长期使用待验证 | 多轮任务上下文不丢失，偏好可查询、可覆盖、可删除。 |
| 自我进化 | Mac 端基础已实现，长期收益待验证 | 多类策略能根据日志和奖励产生可解释变化。 |
| 端侧模型工程 | 接口已实现，真实模型效果待验证 | 能解释模型产物、adapter 和偏好数据来源。 |
| Orange Pi 部署 | 未实现，当前暂缓 | Mac 端稳定后再补真正板端入口、部署脚本、systemd service 和边缘健康检查。 |

当前最高优先级：

1. 在真实摄像头和真实 VLM 上验收视觉链路。
2. 开启默认 Agent 主链路做 10-20 轮语音长链路验收。
3. 根据真实对话日志调奖励权重、上下文 key 和 Bandit 策略动作。
4. 为 weather/web_search 接入真实服务配置，并验证 API key、网络错误、超时和降级提示。
5. 补齐硬件路径、音频播放打断、真实服务 provider 和长链路测试覆盖。

## 文档入口

| 目标 | 文档 |
| --- | --- |
| 项目总图和近期工作 | [`docs/project_overview.md`](docs/project_overview.md) |
| 当前真实状态 | [`docs/project_status.md`](docs/project_status.md) |
| 系统架构 | [`docs/architecture.md`](docs/architecture.md) |
| 阶段路线 | [`docs/roadmap.md`](docs/roadmap.md) |
| 语音链路 | [`docs/audio_pipeline.md`](docs/audio_pipeline.md) |
| 视觉链路 | [`docs/vision_pipeline.md`](docs/vision_pipeline.md) |
| Agent 设计 | [`docs/agent_design.md`](docs/agent_design.md)、[`docs/agent_topology.md`](docs/agent_topology.md) |
| 自我进化 | [`docs/self_evolution_design.md`](docs/self_evolution_design.md) |
| 贡献和安全 | [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)、[`docs/SECURITY.md`](docs/SECURITY.md) |

各代码目录下的 `README.md` 和 `AGENT.md` 记录模块职责和开发规则。根目录只保留 `AGENTS.md` 作为仓库级 Agent 入口。

## 数据和安全

不要提交或打印以下内容：

- `.env`
- API key、token、密码、cookie、Authorization header、私钥
- 真实用户音频、图片、日志、SQLite 数据库
- `data/` 下的运行时数据和导出数据
- 压缩包、临时文件和本地缓存，例如 `docs.zip`

文档和示例中只能写环境变量名，例如 `DASHSCOPE_API_KEY`、`OPENAI_API_KEY`、`HF_TOKEN`、`VLM_API_KEY`、`BRAVE_SEARCH_API_KEY`。

## 致谢

感谢来自中国科学院大学、华中科技大学、深圳大学和南宁师范大学的小伙伴们对 MOSS 项目的支持。本项目由 5 位成员共同推进，感谢大家在系统设计、工程实现、硬件验证和文档完善中的投入。
