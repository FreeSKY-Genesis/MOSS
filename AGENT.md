# MOSS 仓库级开发指南

本文件是旧版单数入口，保留给只读取 `AGENT.md` 的工具使用。新 Agent 应优先读取根目录 `AGENTS.md`，再读取要修改目录下最接近的 `AGENT.md`。

## 当前事实

- v0.1 语音主链路已实现并确认跑通：录音 -> STT -> Qwen LLM -> TTS/播放。
- v0.2 感知增强已由用户本地验证；Orange Pi 真机仍需单独验收。
- v0.3 视觉按需接入已完成框架：fake/opencv 摄像头、图片预处理、VLM provider、视觉触发和 camera smoke。
- v0.4 Agent 工具系统已完成框架：Planner、Executor、AgentController、工具注册、第一批工具和结构化结果。
- v0.5 记忆系统已完成框架：短期记忆、长期事实、偏好记忆、JSONL store、敏感信息过滤。
- v0.6 Mac 端基础已落地：结构化日志、SQLite migrations、Reward Engine、Bandit 策略、DPO 偏好对导出。
- 暂不实现：Orange Pi deploy、systemd、edge health。

不要把待验收能力描述成已经稳定运行。硬件、真实 VLM、外部网络工具和长期运行仍需单独验收。

## 修改原则

1. 保持 `scripts/run_dev.py` 和 `moss.main.run_dev()` 可独立启动。
2. 配置优先。模型名、provider、路径、阈值、timeout、reward 权重放在 `configs/*.yaml` 或 `.env`。
3. 硬件和模型 provider 必须可 mock，单元测试不得依赖真实麦克风、音箱、摄像头、API key、模型下载或网络。
4. 入口脚本如会触发 provider/API key，必须先加载仓库根目录 `.env`；provider 模块只读环境变量。
5. Agent 只能通过工具边界使用视觉、记忆和外部能力，不要直接操作硬件。
6. 自我进化先做日志、reward、Bandit 和离线 DPO 数据导出，不在端侧做 PPO 或重型训练。
7. 文档使用中文，并同步状态、命令、配置和验收方式。

## 测试要求

- 行为变更必须补单元测试或更新现有测试。
- 硬件链路用 `scripts/check_audio.py`、`scripts/check_tts.py`、`scripts/check_camera.py` 做 smoke。
- 常规自动化检查使用 `python3 -m pytest -q`。
- 数据库初始化检查使用 `python3 scripts/init_db.py`。
- 导出检查使用 `python3 scripts/export_logs.py`。

## 禁止事项

- 不提交 `.env`、API key、token、真实音频、真实图片、真实日志、数据库或运行时缓存。
- 不删除 `data/` 下用户数据，除非用户明确要求具体文件或目录。
- 不把 deploy/edge health 做成假实现；这两块当前明确暂缓。
- 不让风格优化覆盖任务成功率。
