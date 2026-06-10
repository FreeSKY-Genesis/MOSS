# MOSS 多模态智能体项目

[![CI](https://github.com/FreeSKY-Genesis/personal-robot/actions/workflows/ci.yml/badge.svg)](https://github.com/FreeSKY-Genesis/personal-robot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Status: Prototype](https://img.shields.io/badge/status-prototype-orange.svg)](docs/project_status.md)

MOSS 是一个 Python 3.10+ 桌面/边缘多模态 Agent（智能体）原型，目标硬件路线是 Orange Pi Zero 3 + USB 麦克风 + USB 摄像头 + 小音箱。当前阶段先在 Mac 端把完整链路跑顺，再迁移到 Orange Pi。

MOSS 的目标不是把大模型硬塞进小板子，而是把 Orange Pi Zero 3 做成稳定的边缘运行时：端侧负责唤醒、VAD、音视频采集、播放、本地缓存、日志和轻量策略选择；云端或局域网服务负责 STT、LLM、VLM、TTS 等高成本推理。

<p align="center">
  <img src="docs/assets/Figure.png" alt="MOSS 项目艺术图" width="100%">
</p>

<p align="center">
  <em>MOSS：以边缘终端承载感知和交互，以云端模型完成高成本推理，逐步接入视觉、工具、记忆和策略级自我进化。</em>
</p>

## 项目定位

MOSS 是一个桌面型个人助理终端，不做移动底盘、机械臂、激光雷达、全屋机器人，也不把未验收的本地大模型推理作为主链路。它优先验证四件事：

1. 能稳定听见用户说话。
2. 能把语音转成文本并调用大模型。
3. 能把回复通过语音输出。
4. 能逐步接入视觉、工具、记忆和策略级自我进化。

项目采用“先主链路、后增强能力”的路线。当前最重要的工程原则是不要同时推进太多复杂模块；每个阶段都要有明确验收标准，文档不能把待验证能力写成已稳定。

## 当前真实状态

| 能力域 | 当前状态 | 说明 |
| --- | --- | --- |
| 语音主链路 | 已实现并确认跑通 | `scripts/run_dev.py` -> `moss.main.run_dev()`，录音 -> STT -> LLM -> TTS/播放。默认 LLM provider 是 Qwen。 |
| 感知增强 | 用户本地已验证，Orange Pi 仍需复验 | VAD、faster-whisper、状态机、可打断播放、基于 STT 的 `moss` 语音唤醒已有代码；真机噪声、延迟和音频设备差异仍需验收。 |
| 视觉按需接入 | 框架已实现，待真实 VLM/硬件验收 | fake/opencv 抓帧、图片预处理、VLM 服务提供方、视觉触发、摄像头冒烟检查已具备。 |
| Agent 工具系统 | LangGraph/LangChain 框架已实现，待真实长链路验收 | `AgentController` 保持入口；默认 `agent.enabled=true`、`runtime=langgraph`；LLM 结构化规划器判断直接回答、澄清、工具和视觉调用；可选受控 ReAct 运行时。 |
| 工具系统 | 基础工具可用，外部服务默认禁用 | system_status、note、reminder、camera_describe 可用；note/reminder 等副作用工具需要确认；weather/web_search 已有 provider 适配，但默认 `disabled`，真实网络/API key 仍需验收。 |
| 记忆系统 | 框架已实现，待长期使用验证 | JSONL 长期事实/偏好记忆、短期记忆、摘要器、敏感信息过滤、覆盖和删除已具备基础能力。 |
| 评测和安全 | 基础已实现 | 本地 Agent 评测、输入护栏、结构化日志、外部工具 fake provider 测试已具备。 |
| 自我进化 | Mac 端多策略基础已实现，长期收益待验证 | 结构化日志、SQLite 迁移、奖励引擎、上下文 Bandit、多策略管理、显式反馈奖励、DPO 偏好对导出、训练后流程清单导出已落地。 |
| 端侧模型工程 | 接口已实现，真实模型效果待验证 | 本地 OpenAI-compatible chat/completions 客户端、Ollama/llama.cpp 配置、端侧模型产物登记表、后训练 adapter 元数据。MOSS 不自动下载或训练模型。 |
| 部署 / 边缘健康检查 | 暂不实现 | `deploy/` 和 `moss/edge/` 当前只保留文档/边界，不新增假脚本或空 service。 |
| 自动化测试 | 已有基础测试，覆盖仍不完整 | 当前有 31 个 `test_*.py` 文件，覆盖 Agent、视觉、记忆、日志、storage、evolve、TTS、VAD 录音边界、外部工具等纯逻辑；不依赖真实硬件、API key、模型下载或网络。 |

## 已实现主链路

当前主流程位于 `moss/main.py`，开发入口为 `scripts/run_dev.py`。

```text
加载根目录 .env 和 configs/*.yaml
  -> 初始化 SessionManager / ConversationContext / StateMachine
  -> 初始化 AudioRecorder / AudioPlayer
  -> 初始化 STTClient / TTSClient / LLMRouter
  -> 按配置初始化 AgentController
  -> 用户语音说 moss 唤醒
  -> 录音到 data/cache/audio/input.wav
  -> STT 得到用户文本 user_text
  -> 生成回复
     -> agent.enabled=true：LangGraph Agent -> LLM 规划器 -> 策略选择 -> 记忆/工具/澄清/直接回答 -> 日志/奖励
     -> agent.enabled=false：直接调用 LLMRouter.chat()
  -> TTS 合成音频或直接朗读
  -> 播放回复，支持语音或回车打断
  -> 进入下一轮
```

主链路仍是同步式单进程循环，适合调试。视觉、工具、记忆和策略优化通过 `AgentController` 或工具边界接入，不应让 `moss.main` 直接承担复杂业务。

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

当前 OpenAI provider 的 `base_url` 默认是 `http://38.165.40.237:8080/v1`，通过 OpenAI-compatible Responses API 代理调用，不直接访问官方 OpenAI 地址。

运行自动化测试：

```bash
python3 -m pytest -q
```

初始化数据库：

```bash
python3 scripts/init_db.py
```

运行单项硬件检查：

```bash
python3 scripts/check_audio.py
python3 scripts/check_tts.py
python3 scripts/check_camera.py
```

启动开发机主链路：

```bash
python3 scripts/run_dev.py
```

如果只想验证音频或摄像头硬件，自检脚本不应强制依赖 LLM API key。`LLMRouter` 使用惰性初始化，只有真正调用模型时才读取服务密钥。

## 常用脚本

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
| 运行测试 | `python3 -m pytest -q` | 单元测试不得依赖真实硬件、API key、模型下载或网络。 |

## 目录结构

| 目录 | 职责 | 当前成熟度 |
| --- | --- | --- |
| `configs/` | 运行配置、模型配置、音频配置、视觉/Agent/奖励/日志/边缘配置 | 部分可用 |
| `scripts/` | 开发启动、自检、初始化、导出、策略查看、Agent 评测脚本 | 部分可用 |
| `moss/core/` | 会话、上下文、状态机、运行时基础结构 | 部分可用 |
| `moss/audio/` | 录音、播放、VAD、STT、TTS、唤醒 | 部分可用 |
| `moss/llm/` | Qwen/OpenAI/本地 chat-completions 模型路由、模型客户端和端侧模型登记表 | 部分可用 |
| `moss/vision/` | 摄像头、图像预处理、VLM、视觉触发 | 框架可用，真实 VLM 待验收 |
| `moss/agent/` | LangGraph/ReAct 运行时、LLM Planner、Executor、工具策略、风格策略、回复构建、护栏 | 框架可用，长链路待验收 |
| `moss/agent/tools/` | system_status、note、reminder、camera_describe、weather、web_search | 基础可用；外部服务默认禁用 |
| `moss/eval/` | 本地 Agent 评测用例和摘要导出 | 部分可用 |
| `moss/memory/` | 短期/长期/偏好记忆、摘要、敏感信息过滤 | 框架可用 |
| `moss/evolve/` | 奖励、上下文 Bandit、策略管理、显式反馈、偏好构建、训练后流程清单 | 部分可用 |
| `moss/logging/` | turn 级事件日志、工具日志、指标、读写工具 | 部分可用 |
| `moss/storage/` | SQLite 初始化和迁移 | 部分可用 |
| `moss/edge/` | Orange Pi 边缘健康检查和设备信息边界 | 未实现 |
| `deploy/` | Orange Pi 部署和 systemd 边界 | 未实现 |
| `docs/` | 架构、路线图、模块设计、状态和交付说明 | 基础文档已建立 |
| `tests/` | 自动化测试 | 部分实现 |
| `data/` | 本地数据库、缓存、日志、记忆、导出数据 | 运行时敏感数据目录，不提交真实数据 |

## 推荐阅读顺序

1. `PROJECT.md`：项目总图、边界、当前事实和近期工作队列。
2. `docs/project_status.md`：已实现、待验证、未实现模块清单。
3. `docs/architecture.md`：边缘运行时、云端大脑、云端学习层架构。
4. `docs/roadmap.md`：阶段路线和验收标准。
5. `docs/audio_pipeline.md`：当前最核心的语音链路。
6. `docs/vision_pipeline.md`：视觉能力设计。
7. `docs/agent_design.md`：Agent 规划器、执行器和工具协议。
8. `docs/agent_topology.md`：多个 Agent 节点之间的调用关系和 LangGraph 图。
9. `docs/self_evolution_design.md`：策略级自我进化设计。
10. 各目录下的 `README.md` 和 `AGENT.md`：具体模块职责和开发规则。

## GitHub 项目治理

仓库已包含 GitHub 协作所需的基础文件和模板：

| 项目 | 文件 | 说明 |
| --- | --- | --- |
| 许可证 | [`LICENSE`](LICENSE) | MIT License。 |
| CI | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Pull request 和 `main`/`master` push 时运行 Python 3.10/3.11 测试。 |
| 贡献指南 | [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) | 开发原则、验证命令和 PR 要求。 |
| 安全策略 | [`docs/SECURITY.md`](docs/SECURITY.md) | 密钥、运行时数据、音视频和模型服务安全边界。 |
| 行为准则 | [`docs/CODE_OF_CONDUCT.md`](docs/CODE_OF_CONDUCT.md) | 协作行为和处理方式。 |
| 支持说明 | [`docs/SUPPORT.md`](docs/SUPPORT.md) | 支持范围和问题反馈路径。 |
| PR 模板 | [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) | PR 检查清单。 |
| Issue 模板 | [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) | bug、功能、文档和配置问题模板。 |
| 代码所有者 | [`.github/CODEOWNERS`](.github/CODEOWNERS) | GitHub review ownership 配置。 |
| 依赖更新 | [`.github/dependabot.yml`](.github/dependabot.yml) | GitHub Actions 和 pip 依赖更新配置。 |

## 配置要点

当前主链路会加载 `configs/*.yaml` 和根目录 `.env`。

| 配置 | 作用 | 默认状态 |
| --- | --- | --- |
| `configs/dev.yaml` | 缓存路径、上下文轮数、监听模式、打断开关 | `listen_mode=vad`、`interrupt_enabled=true` |
| `configs/audio.yaml` | 录音参数、VAD、wakeword、STT、TTS | 主链路使用中 |
| `configs/models.yaml` | LLM provider、模型名、API 地址、本地模型服务、端侧模型登记表 | 默认 `provider=qwen`、`model=qwen-plus` |
| `configs/agent.yaml` | Agent 开关、运行时、规划器、记忆抽取、工具配置 | 默认 `agent.enabled=true`、`runtime=langgraph`、planner/memory extractor 使用 LLM |
| `configs/vision.yaml` | 摄像头、图像预处理、VLM、视觉触发词 | 框架可用 |
| `configs/rewards.yaml` | 奖励权重、探索顺序、多策略 Bandit | 可用 |
| `configs/logging.yaml` | 事件日志路径和开关 | 可用 |
| `configs/edge.yaml` | 板端配置预留 | 占位 |

密钥只能放 `.env` 或系统环境变量，不能写进 YAML。服务 provider 模块只读取环境变量，不负责自行寻找 `.env`；入口脚本必须先加载根目录 `.env`。

## 阶段路线

| 阶段 | 目标 | 当前状态 | 验收标准 |
| --- | --- | --- | --- |
| 语音最小闭环 | 录音、STT、LLM、TTS/播放 | 已实现并确认跑通 | 连续多轮不崩溃，错误可定位。 |
| 感知增强 | VAD、faster-whisper、FSM、可打断播放、语音唤醒 | 用户本地已验证，Orange Pi 待复验 | 连续 10-20 轮自动语音交互稳定。 |
| 视觉按需接入 | 摄像头抓帧、图像压缩、VLM、视觉触发 | 框架已实现 | “看看这个”类指令可稳定回答。 |
| Agent 工具系统 | LangGraph/ReAct 运行时、LLM 规划器、工具注册表、基础工具 | 框架已实现 | 能可靠判断是否调用工具并返回结构化结果。 |
| 记忆系统 | 短期上下文、摘要、长期记忆、偏好记忆 | 框架已实现 | 多轮任务上下文不丢失，偏好可查询、可覆盖、可删除。 |
| 自我进化 | 事件日志、奖励引擎、上下文 Bandit、DPO 偏好对导出 | Mac 端基础已实现 | 多类策略能根据日志和奖励产生可解释变化。 |
| 端侧模型工程 | 本地推理服务接入、模型产物登记表、训练后流程清单 | 接口已实现 | 不训练模型、不提交权重；能解释模型产物、adapter 和偏好数据来源。 |
| Orange Pi 部署 | systemd、健康检查、日志轮转、启动脚本 | 未实现，当前暂缓 | 开机后稳定自启动，故障可恢复。 |

## 当前最高优先级问题

1. 在真实摄像头和真实 VLM 上验收视觉链路。
2. 开启默认 Agent 主链路做 10-20 轮语音长链路验收，重点观察 LLM JSON 稳定性、工具确认、记忆写入和奖励日志。
3. 根据真实对话日志调奖励权重、上下文 key 和 Bandit 策略动作。
4. 为 weather/web_search 接入真实服务配置，并验证 API key、网络错误和降级提示。
5. 测试体系仍不完整，硬件路径、音频播放打断、真实服务 provider 和长链路覆盖仍需补。
6. Mac 端稳定后再补 Orange Pi 部署脚本、systemd service 和边缘健康检查。

## 工程原则

- 不把占位目录描述成已实现能力。
- 每个阶段先定义验收标准，再写代码。
- 硬件相关代码必须可 mock，单元测试不能依赖真实麦克风、音箱、摄像头、API key、模型下载或网络。
- 配置项应放在 YAML 或 `.env`，不要散落在代码里。
- 自我进化先做策略层在线优化，不做端侧重型训练。
- 本地小模型可以作为可选推理服务接入，但模型下载、量化、adapter 上线和效果验收必须显式记录。
- 风格奖励永远不能盖过任务奖励；MOSS 可以稍微不够优雅，但不能不可靠。

## 数据和安全

不要提交或打印以下内容：

- `.env`
- API key、token、密码、cookie、Authorization header、私钥
- 真实用户音频、图片、日志、SQLite 数据库
- `data/` 下的运行时数据和导出数据

文档和示例中只能写环境变量名，例如 `DASHSCOPE_API_KEY`、`OPENAI_API_KEY`、`HF_TOKEN`、`VLM_API_KEY`、`BRAVE_SEARCH_API_KEY`。

## 致谢

感谢来自中国科学院大学、华中科技大学、深圳大学和广西民族大学的小伙伴们对 MOSS 项目的支持。本项目由 5 位成员共同推进，感谢大家在系统设计、工程实现、硬件验证和文档完善中的投入。
