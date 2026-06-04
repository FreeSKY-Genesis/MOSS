# MOSS 项目交接总览

这份文档用于把当前 MOSS 项目讲给新加入的同学：从环境准备、运行入口、主链路，到当前已经实现的框架能力和后续边界。它不是 API 细节手册，而是让别人能快速建立全局地图。

## 一句话说明

MOSS 是一个先在 Mac 端开发验证、后续迁移到 Orange Pi Zero 3 的桌面多模态 Agent 原型。

它的核心目标不是在小板子上本地跑大模型，而是把边缘设备做成稳定的交互终端：

```text
边缘端：麦克风 / 摄像头 / 扬声器 / VAD / 缓存 / 日志 / 轻量策略选择 / 可选本地小模型推理服务
云端：STT / LLM / VLM / TTS 等高成本模型能力
后续：基于日志、reward、Bandit、DPO 数据和 post-training manifest 做策略自我优化与离线对齐
```

当前优先级是：**先把 Mac 端整条链路跑顺，再迁移到 Orange Pi。**

## 当前项目状态

| 能力 | 当前状态 | 说明 |
| --- | --- | --- |
| 语音主链路 | 已实现并确认跑通 | 录音 -> STT -> Qwen LLM -> TTS/播放。 |
| VAD 自动录音 | 已有代码，用户本地验证过 | 用能量阈值判断说话起止。 |
| faster-whisper STT | 已接入 | 当前配置使用 `small`，输出简体中文。 |
| Qwen LLM | 已接入 | 默认 provider 是 Qwen DashScope。 |
| OpenAI/ChatGPT 接口 | 已接入 | 走 OpenAI Responses API，默认低延迟配置。 |
| TTS | 已接入 | Mac 默认使用 `macos_say`。 |
| 摄像头/VLM | 框架已实现，真实链路待持续验收 | OpenCV 抓帧、Pillow 压缩、VLM `chat_completions`。 |
| Agent 工具系统 | LangGraph/ReAct/LLM Planner 框架已实现，长链路待验收 | Planner、Executor、工具注册、结构化结果、guardrails、本地 eval。 |
| 记忆系统 | 框架已实现 | JSONL 长期事实、偏好记忆、短期记忆、轻量 lexical 检索。 |
| 日志系统 | 已实现基础版 | turn/tool/reward JSONL 日志。 |
| SQLite 初始化 | 已实现 | `init_db.py` 执行 migrations。 |
| Reward/Bandit | 已实现多策略基础版 | 优化 style、memory、vision、model、tool、clarify、proactive policy。 |
| DPO 数据导出 | 已实现基础版 | 从日志导出 preference pairs。 |
| 端侧模型工程 | 基础接口已实现，真实模型效果待验收 | 本地 chat/completions client、模型 artifact registry、post-training manifest。 |
| Deploy/Edge Health | 暂不实现 | 等 Mac 端稳定后再迁移。 |

## 环境准备

### 1. Python 环境

项目要求 Python 3.10+。当前本机 `python3` 可能是 3.9，因此实际开发时建议使用独立 Python 3.10+ venv。

安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

主要依赖：

| 依赖 | 用途 |
| --- | --- |
| `pyyaml` | 读取 YAML 配置。 |
| `requests` | 调用模型 API。 |
| `sounddevice` | 麦克风录音和播放。 |
| `soundfile` | WAV 文件读写。 |
| `numpy` | 音频数组处理。 |
| `pyttsx3` | 备用 TTS。 |
| `faster-whisper` | 本地 STT。 |
| `opencv-python` | 摄像头抓帧。 |
| `Pillow` | 图片缩放和 JPEG 压缩。 |
| `pytest` | 自动化测试。 |

### 2. `.env`

密钥只放在仓库根目录 `.env`，不要写进 YAML、代码或文档。

当前常用：

```bash
DASHSCOPE_API_KEY=替换为你的_dashscope_api_key
HF_TOKEN=替换为你的_huggingface_token
```

可选：

```bash
OPENAI_API_KEY=替换为你的_openai_api_key
```

脚本入口会自动加载 `.env`。不需要手动 `export`。

### 3. macOS 权限

如果在 Mac 上测试真实硬件，需要给运行终端或 IDE 授权：

| 权限 | 影响 |
| --- | --- |
| 麦克风 | `check_audio.py`、`run_dev.py` 录音。 |
| 摄像头 | `check_camera.py` 抓帧。 |
| 扬声器 | TTS 播放和录音回放。 |

## 快速运行顺序

建议新同学按这个顺序验证：

```bash
python3 scripts/init_db.py
python3 -m pytest -q
python3 scripts/check_tts.py
python3 scripts/check_camera.py
python3 scripts/check_audio.py
python3 scripts/run_dev.py
```

如果只想先跑主入口但不说话：

```bash
printf 'q\n' | python3 scripts/run_dev.py
```

常用辅助：

```bash
python3 scripts/export_logs.py
python3 scripts/sync_policy.py
```

## 核心入口

| 入口 | 作用 |
| --- | --- |
| `scripts/run_dev.py` | Mac 开发主链路入口。 |
| `moss/main.py` | 同步语音主循环。 |
| `scripts/check_audio.py` | 麦克风 + VAD + 回放自检。 |
| `scripts/check_tts.py` | TTS 自检。 |
| `scripts/check_camera.py` | 摄像头 + 图片预处理 + 可选 VLM 自检。 |
| `scripts/init_db.py` | 初始化或升级 SQLite 表结构。 |
| `scripts/export_logs.py` | 导出 turn 指标和 DPO 偏好对。 |
| `scripts/sync_policy.py` | 查看本地 Bandit 策略状态。 |

## 主链路怎么跑

当前主链路是同步式单进程循环。这样做是为了方便调试硬件、模型 API 和 Agent 逻辑。

```text
scripts/run_dev.py
  -> moss.main.run_dev()
  -> load_env_file(.env)
  -> load_project_config(configs/*.yaml)
  -> 初始化 AudioRecorder / AudioPlayer
  -> 初始化 STTClient / TTSClient / LLMRouter
  -> 如果 agent.enabled=true，初始化 AgentController
  -> 等待语音说 moss 唤醒
  -> 录制 wake_wav 并用 STT 匹配 moss
  -> VAD 自动录音
  -> STT 转文本
  -> Agent 或 LLM 生成回复
  -> TTS 合成语音
  -> 播放回复
  -> 记录日志和 reward
  -> 更新 Bandit 策略
```

更具体的运行图：

```text
用户说话
  |
  v
WakeWordGate + wakeword_vad
  |
  v
data/cache/audio/wake.wav
  |
  v
STTClient 匹配 moss
  |
  v
AudioRecorder + EnergyVAD
  |
  v
data/cache/audio/input.wav
  |
  v
STTClient faster-whisper
  |
  v
user_text
  |
  +--> AgentController enabled
  |      |
  |      +--> LangGraph runtime 编排 turn 状态
  |      +--> LLMPlanner 判断 direct/tool/vision/clarify
  |      +--> Memory 读取事实/偏好
  |      +--> ToolExecutor 可选执行工具
  |      +--> LLMRouter 调 Qwen/OpenAI
  |      +--> EventLogger 写日志
  |      +--> RewardEngine 打分
  |      +--> Bandit 更新策略
  |
  +--> Agent disabled 时直接 LLMRouter
  |
  v
reply_text
  |
  v
TTSClient
  |
  v
data/cache/tts/reply.wav
  |
  v
AudioPlayer 播放
  |
  v
用户语音或回车打断
```

## 配置总览

所有可调参数都放在 `configs/`。

| 文件 | 作用 | 当前关键配置 |
| --- | --- | --- |
| `configs/dev.yaml` | 运行模式和路径 | `listen_mode: vad`，`interrupt_enabled: true`。 |
| `configs/audio.yaml` | 录音、VAD、语音唤醒、STT、TTS | wakeword=`moss`，wakeword_vad 短录音，STT=`faster_whisper small`，TTS=`macos_say`。 |
| `configs/models.yaml` | LLM provider | 默认 `qwen`，模型 `qwen-plus`。 |
| `configs/agent.yaml` | Agent、LangGraph runtime、LLM planner、记忆、工具 | `agent.enabled: true`，weather/search 暂禁用。 |
| `configs/vision.yaml` | 摄像头、图片处理、VLM | camera=`opencv`，preprocess=`pillow`，VLM=`chat_completions`。 |
| `configs/logging.yaml` | 事件日志 | turn/tool/reward JSONL 路径。 |
| `configs/rewards.yaml` | Reward 和 Bandit | arms=`brief/balanced/detailed`。 |
| `configs/edge.yaml` | 板端预留 | 当前不实现 edge health。 |

## 模块地图

```text
moss/
  core/       会话、上下文、状态机
  audio/      录音、播放、VAD、STT、TTS、唤醒 gate
  llm/        Qwen/OpenAI provider、router、prompt
  vision/     摄像头、图片预处理、VLM、视觉触发
  agent/      LangGraph runtime、LLM Planner、Executor、工具、回复构建、策略接入
  memory/     短期记忆、长期事实、偏好记忆、JSONL store
  logging/    turn/tool 事件日志、指标、读取工具
  storage/    SQLite store 和 migrations
  evolve/     reward、Bandit、policy store、DPO 偏好对
  utils/      config、env、json、路径等通用工具
  edge/       暂不实现
```

依赖方向：

```text
scripts
  -> moss.main
  -> core + audio + llm
  -> agent
  -> tools + vision + memory
  -> logging + evolve
  -> storage
  -> utils
```

重要边界：

- `core` 不直接依赖硬件和 provider。
- `agent` 不直接操作麦克风、摄像头或扬声器。
- `vision` 只按需抓帧，不常开视频上传。
- `logging` 写失败不应打断主链路。
- `evolve` 只做轻量策略优化和训练 manifest 导出，不做端侧大模型训练。

## 已经实现的关键能力

### 1. 语音输入输出

| 文件 | 作用 |
| --- | --- |
| `moss/audio/recorder.py` | 固定录音、VAD 自动录音。 |
| `moss/audio/vad.py` | 能量阈值 VAD 和播放打断监听。 |
| `moss/audio/stt.py` | manual / faster-whisper STT。 |
| `moss/audio/tts.py` | macos_say / pyttsx3 / manual TTS。 |
| `moss/audio/player.py` | WAV 播放和可打断播放。 |
| `moss/audio/wakeword.py` | 语音说 moss 唤醒，当前基于短录音和 STT 匹配。 |

### 2. LLM 路由

默认使用 Qwen：

```yaml
llm:
  provider: "qwen"
  model: "qwen-plus"
```

也可以切 OpenAI/ChatGPT：

```yaml
llm:
  provider: "openai"

openai:
  model: "gpt-5.5"
  reasoning_effort: "none"
  text_verbosity: "low"
```

`LLMRouter` 是惰性初始化：创建 router 时不读 key，真正调用模型时才读当前 provider key。

### 3. 视觉链路

视觉当前是按需设计，不是常开摄像头。

```text
视觉触发词
  -> OpenCV 抓帧
  -> Pillow 压缩成 JPEG
  -> VLM chat_completions
  -> 返回画面描述
```

关键配置：

```yaml
camera:
  backend: "opencv"

image_preprocess:
  backend: "pillow"

vlm:
  backend: "chat_completions"
  model: "qwen-vl-plus"
```

如果只测摄像头、不测 VLM，可以临时把 VLM 改成：

```yaml
backend: "fake"
```

### 4. Agent 工具系统

AgentController 负责把普通聊天升级为“可规划、可调用工具、可读写记忆”的链路。

当前工具：

| 工具 | 状态 | 说明 |
| --- | --- | --- |
| `system_status` | 可用 | 返回项目路径、配置状态等基础信息。 |
| `note` | 可用 | 写入 JSONL 笔记。 |
| `reminder` | 可用 | 写入 JSONL 提醒草稿。 |
| `camera_describe` | 框架可用 | 抓图并调用 VLM。 |
| `weather` | 未配置真实 provider | 当前返回 `not_configured`。 |
| `web_search` | 未配置真实 provider | 当前返回 `not_configured`。 |

Planner 当前是轻量规则版：

```text
vision 关键词 -> camera_describe
记一下/记录 -> note
提醒我 -> reminder
天气/下雨 -> weather
搜索/最新 -> web_search
系统状态 -> system_status
其他 -> direct answer 或 chat
```

### 5. 记忆系统

当前记忆是本地 JSONL，不依赖数据库。

| 类型 | 作用 |
| --- | --- |
| 短期记忆 | 保存最近几轮上下文。 |
| 长期事实 | 用户明确说“记住...”时写入。 |
| 偏好记忆 | 用户说“我喜欢...”“以后回答...”时写入。 |

默认路径：

```text
data/memory/memory.jsonl
```

### 6. 日志和存储

日志主要是 JSONL：

```text
data/logs/events/turns.jsonl
data/logs/events/tools.jsonl
data/logs/rewards/rewards.jsonl
```

SQLite 当前负责表结构初始化和后续查询基础：

```text
data/db/moss.sqlite3
```

初始化：

```bash
python3 scripts/init_db.py
```

它会执行：

```text
moss/storage/migrations/001_init.sql
moss/storage/migrations/002_events.sql
moss/storage/migrations/003_rewards.sql
moss/storage/migrations/004_policies.sql
```

## RL 和自我优化框架

MOSS 当前最重要的研究方向是 RL 实践，但现在做的是轻量策略学习，不是训练大模型。

当前已实现：

```text
RewardEngine
  -> 根据一轮对话结果打分

EpsilonGreedyBandit
  -> 按 context 选择各 policy arm
  -> 根据 reward 更新 arm value

RLPolicyManager
  -> 统一管理 style/memory/vision/model/tool/clarify/proactive
  -> 每轮最多一个 policy 探索

PolicyStore
  -> 保存到 data/memory/policies/*_bandit.json

PreferenceBuilder
  -> 从日志导出 DPO chosen/rejected 数据

PostTrainingManifest
  -> 导出 base artifact、偏好对数量和 adapter 输出策略
```

当前 reward：

```yaml
turn_success: 1.0
tool_success: 0.4
tool_failure: -0.5
error: -1.0
latency_penalty_per_second: -0.03
memory_used: 0.1
```

策略更新图：

```text
Agent 选择多个 policy arm
  -> LLM 回复
  -> TurnLogEvent
  -> RewardEngine 计算 reward_total
  -> RLPolicyManager.update_all(reward_total)
  -> data/memory/policies/*_bandit.json 更新
```

查看策略：

```bash
python3 scripts/sync_policy.py
```

导出 DPO 数据：

```bash
python3 scripts/export_logs.py
```

更完整的 RL 实践路线看：

```text
docs/rl_practice_plan.md
```

## 数据目录说明

`data/` 是运行时数据目录，不提交真实数据。

| 路径 | 作用 |
| --- | --- |
| `data/cache/audio/` | 输入音频缓存。 |
| `data/cache/tts/` | TTS 输出缓存。 |
| `data/cache/image/` | 摄像头抓帧和预处理图片。 |
| `data/db/` | SQLite 数据库。 |
| `data/logs/` | turn/tool/reward 日志。 |
| `data/memory/` | 记忆、笔记、提醒、策略文件。 |
| `data/exports/` | 指标、DPO 偏好对等导出。 |

安全规则：

- 不提交 `.env`。
- 不提交真实音频、图片、日志、数据库。
- 不在文档或日志里打印 API key。

## 自动化测试

当前已有第一批测试，覆盖：

```text
LLM router
STT 文本归一化
TTS 分支
视觉 fake 路径
Agent planner/executor/controller
Memory
Event logger
Reward engine
Bandit
Storage migrations
日志导出
.env 加载
脚本环境加载约束
```

运行：

```bash
python3 -m pytest -q
```

当前硬件链路仍靠 smoke script：

```bash
python3 scripts/check_audio.py
python3 scripts/check_tts.py
python3 scripts/check_camera.py
```

## 什么已经做了，什么不要误解

### 已经做了

- Mac 端主语音链路。
- Qwen LLM 和 OpenAI Responses client。
- STT 简体中文后处理。
- 摄像头/VLM 框架。
- Agent 工具框架。
- 本地记忆框架。
- 结构化 JSONL 日志。
- SQLite migrations。
- Reward/Contextual Bandit 多策略闭环。
- DPO 偏好对导出。
- post-training manifest 导出。

### 待验证

- 真实摄像头 + 真实 VLM 的长期稳定性。
- `agent.enabled=true` 后连续多轮语音主链路。
- VAD 和播放打断在不同环境下的稳定性。
- Reward 权重是否符合真实用户反馈。
- 多策略 Bandit 是否真的改善体验。
- 本地/端侧小模型的延迟、质量、内存占用和 fallback 策略。
- post-trained adapter 对 MOSS 任务是否有稳定收益。

### 当前不做

- Orange Pi deploy 脚本。
- systemd service。
- edge health。
- 端侧大模型训练。
- PPO/GRPO 主流程。
- 未验收 adapter 自动上线。
- 真实 weather/search provider。

## 给新同学的阅读顺序

建议按这个顺序读：

1. 本文档：建立全局地图。
2. `README.md`：项目定位和当前状态。
3. `docs/project_status.md`：已实现、待验证、未实现。
4. `docs/architecture.md`：边云协同架构。
5. `docs/audio_pipeline.md`：语音主链路。
6. `docs/agent_design.md`：Agent 和工具。
7. `docs/agent_topology.md`：Agent 节点和图结构。
8. `docs/vision_pipeline.md`：视觉按需链路。
9. `docs/rl_practice_plan.md`：RL 实践路线、岗位技能映射和端侧模型 workflow。
10. 目标目录下的 `AGENT.md`：修改规则。

## 一次完整讲解可以这样说

可以用下面这段话给别人快速介绍项目：

```text
MOSS 是一个 Mac 端先跑通、未来迁移到 Orange Pi 的桌面多模态 Agent。
当前主链路已经能做到录音、VAD、STT、Qwen LLM、TTS 和播放。
在主链路外，我们已经搭了视觉、LangGraph/ReAct Agent、工具、记忆、eval、日志、SQLite、reward、contextual Bandit、DPO 数据导出和 post-training manifest。
现在系统最重要的方向是 RL 和 Agent 工程实践：先用多策略 Contextual Bandit 优化低风险策略，比如回答长度、记忆使用、是否调用 VLM、模型 profile、工具确认和澄清；离线侧只导出 DPO/LoRA/QLoRA 所需数据和 manifest。
项目暂时不做 deploy、edge health、PPO 和端侧训练，先在 Mac 端把链路、日志、reward、eval 和本地模型 fallback 跑稳定。
```
