# AGENTS.md

这是 AI Coding Agent 进入 MOSS 仓库时必须先读的入口文件。读完本文件后，再读取你要修改目录中最接近的 `AGENT.md`，必要时再读取相关 README 和 `docs/` 文档。

## 项目概览

MOSS 是一个 Python 3.10+ 桌面/边缘多模态 Agent 原型，目标硬件是 Orange Pi Zero 3 + USB 麦克风 + USB 摄像头 + 小音箱。

当前阶段先在 Mac 端把完整链路跑顺，再迁移到 Orange Pi。端侧负责唤醒、VAD、音视频采集、播放、本地缓存、日志和轻量策略选择；云端负责 STT/LLM/VLM/TTS 等高成本推理。Deploy 和 Edge Health 当前明确暂缓。

## 当前工程事实

| 能力 | 状态 | 说明 |
| --- | --- | --- |
| v0.1 语音主链路 | 已实现并确认跑通 | `scripts/run_dev.py` -> `moss.main.run_dev()`，录音 -> STT -> Qwen LLM -> TTS/播放。 |
| v0.2 感知增强 | 用户本地已验证 | VAD、faster-whisper、FSM、可打断播放、键盘唤醒仍需 Orange Pi 复验。 |
| v0.3 视觉按需接入 | 框架已实现，待真实 VLM 验收 | fake/opencv 抓帧、图片预处理、VLM provider、视觉触发、camera smoke。 |
| v0.4 Agent 工具系统 | 框架已实现，待长链路验收 | Planner、Executor、AgentController、工具注册、第一批工具。 |
| v0.5 记忆系统 | 框架已实现，待长期使用验证 | JSONL 长期事实/偏好记忆、短期记忆、摘要器、敏感信息过滤。 |
| v0.6 自我进化 1.0 | Mac 端基础已实现 | 结构化日志、SQLite migrations、Reward Engine、Bandit、DPO 偏好对导出。 |
| Deploy / Edge Health | 暂不实现 | 不要新增假脚本或空 service。 |

## 目录导航

| 路径 | 职责 | Agent 读取规则 |
| --- | --- | --- |
| `moss/` | Python 主包 | 先读 `moss/AGENT.md`，再读目标子目录 `AGENT.md`。 |
| `moss/main.py` | 同步开发主循环 | 保持可独立运行，不强依赖硬件以外的占位模块。 |
| `configs/` | YAML 运行配置 | 模型名、provider、路径、阈值和 timeout 放这里。 |
| `scripts/` | 启动、自检、初始化、导出、策略查看脚本 | 脚本保持薄入口，复用逻辑放进 `moss/`。 |
| `tests/` | pytest 测试 | 单元测试不得依赖真实硬件、API key、模型下载或网络。 |
| `docs/` | 架构、状态、路线、流程文档 | 文档使用中文，状态必须贴近代码事实。 |
| `deploy/` | 未来 Orange Pi 部署 | 当前暂缓，不新增假实现。 |
| `data/` | 运行时数据库、日志、缓存、记忆、导出 | 敏感目录，不删除、不提交真实数据。 |

## 常用命令

| 任务 | 命令 | 说明 |
| --- | --- | --- |
| 安装依赖 | `python3 -m pip install -r requirements.txt` | 需要 Python 3.10+ 环境。 |
| 运行开发主链路 | `python3 scripts/run_dev.py` | 需要音频设备和当前 provider 的 API key。 |
| 音频自检 | `python3 scripts/check_audio.py` | 需要麦克风和扬声器权限。 |
| TTS 自检 | `python3 scripts/check_tts.py` | 需要本地 TTS/audio 支持。 |
| 摄像头自检 | `python3 scripts/check_camera.py` | 需要摄像头权限；VLM 可用 fake 或真实 provider。 |
| 初始化数据库 | `python3 scripts/init_db.py` | 执行 SQLite migrations，可重复运行。 |
| 导出日志和 DPO 数据 | `python3 scripts/export_logs.py` | 输出 metrics 和 preference pairs。 |
| 查看本地策略 | `python3 scripts/sync_policy.py` | 当前只查看本地 Bandit，不做云同步。 |
| 运行测试 | `python3 -m pytest -q` | 当前已有第一批自动化测试。 |

## 架构边界

- `utils` 保持通用，不依赖业务模块。
- `core` 保持纯运行时逻辑，不依赖硬件、provider 或工具。
- `audio` 负责麦克风、扬声器、VAD、STT、TTS、wake gate。
- `llm` 负责 provider client、router、prompt 和响应解析。
- `vision` 只做按需抓帧和 VLM，不做常开视频上传。
- `agent` 负责规划和工具执行，不直接操作麦克风、摄像头或音箱。
- `logging` 负责结构化事件日志，默认不能让主循环崩溃。
- `evolve` 基于日志和策略文件做轻量在线优化，不在端侧做重型训练。
- `storage` 负责 SQLite migrations 和后续持久化边界。
- `edge` 和 `deploy` 当前不实现。

## 安全和数据

永远不要提交或打印以下内容：

- `.env`
- API key、token、密码、cookie、Authorization header、私钥
- 真实用户音频、图片、日志、SQLite 数据库
- `data/` 下的运行时数据和导出数据

只能在文档和示例中写环境变量名，例如 `DASHSCOPE_API_KEY`、`OPENAI_API_KEY`、`HF_TOKEN`、`VLM_API_KEY`。

所有仓库入口脚本如果会直接或间接调用 provider/API key，必须先加载根目录 `.env`。provider 模块只读取环境变量，不负责自行寻找 `.env`。

## 修改要求

- 修改前读取相关代码、README、`AGENT.md` 和必要的 `docs/`。
- 行为变更要补测试。
- 更新配置、命令、状态或公共接口时同步文档。
- 不引入新依赖或大框架，除非用户明确同意。
- 不删除失败测试来让套件通过。
- 不回滚用户已有改动。

## 完成标准

一次改动完成前至少确认：

- 相关单元测试通过，或说明为什么不能运行。
- 主链路入口没有被破坏。
- 新配置有默认值和文档说明。
- 错误路径有清晰中文提示。
- 文档没有把待验证能力写成已稳定。
