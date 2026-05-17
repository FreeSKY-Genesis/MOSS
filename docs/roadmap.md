# 版本路线图

MOSS 后续开发应采用小步验收路线。每个版本只解决一个主要问题，避免视觉、Agent、记忆、自我进化同时接入导致错误无法定位。

## v0.1 语音最小闭环

状态：已实现并本地确认。

目标：

- 用户能说话。
- 系统能转写。
- 系统能调用 LLM。
- 系统能用语音回复。

范围：

- 录音。
- STT。
- Qwen LLM。
- TTS。
- 播放。
- 短期上下文。
- session/turn。

验收标准：

- 连续 20 轮基本对话不崩溃。
- 失败能定位到录音、STT、LLM、TTS 或播放。
- `.env` 和 YAML 配置能正常加载。

## v0.2 感知增强

状态：已由用户本地验证；Orange Pi 真机仍需单独验收。

目标：

- 从固定录音或手动录音升级为 VAD 自动录音。
- 从手动 STT 升级到 faster-whisper 自动 STT。
- 引入状态机。
- 支持播放期间被用户语音打断。
- 支持说 `moss` 进入主录音；当前实现为短录音 + STT 匹配，真实低功耗 Wake Word 模型仍待后续接入。

范围：

- `moss/audio/vad.py`
- `moss/audio/recorder.py`
- `moss/audio/player.py`
- `moss/audio/stt.py`
- `moss/audio/wakeword.py`
- `moss/core/fsm.py`
- `scripts/check_audio.py`
- `scripts/check_tts.py`

验收标准：

- `python scripts/check_audio.py` 可稳定录音并回放。
- `python scripts/check_tts.py` 至少一种 TTS 后端可用。
- `python scripts/run_dev.py` 连续 10-20 轮自动语音交互不崩溃。
- 记录并分类失败：唤醒漏触发、唤醒误触发、VAD 误触发、VAD 未触发、STT 慢、STT 错字、TTS 失败、打断误触发。

退出前必须修复：

- VAD 开始录音时触发 chunk 重复保存。
- 缺 API key 时无法只测本地音频链路的问题。

## v0.3 视觉按需接入

状态：框架已实现，真实摄像头/VLM 待验收。

目标：

- 用户说“看看这个”“这是什么”时，系统能抓取摄像头画面并调用 VLM 回答。
- 默认不常开视频上传。

范围：

- `scripts/check_camera.py`
- `moss/vision/camera.py`
- `moss/vision/image_preprocess.py`
- `moss/vision/frame_selector.py`
- `moss/vision/vlm.py`
- `moss/vision/vision_trigger.py`

验收标准：

- 开发机和 Orange Pi 均能抓取单帧。
- 图像尺寸和文件大小受控。
- VLM provider 失败时主流程不崩溃。
- “看看这个”类指令可稳定得到图像相关回答。

## v0.4 Agent 工具系统

状态：框架已实现，主语音链路开启后待验收。

目标：

- MOSS 能判断直接回答、追问澄清或调用工具。
- 工具调用有统一协议和结构化结果。

范围：

- `moss/agent/planner.py`
- `moss/agent/executor.py`
- `moss/agent/intent.py`
- `moss/agent/tool_policy.py`
- `moss/agent/style_policy.py`
- `moss/agent/response_builder.py`
- `moss/agent/tools/*`

第一批工具：

1. `system_status`
2. `note`
3. `camera_describe`
4. `reminder`
5. `weather`
6. `web_search`

验收标准：

- Planner 输出可解释决策。
- Executor 返回统一成功/失败结构。
- 工具调用不会导致主语音链路崩溃。
- 高风险动作必须确认。

## v0.5 记忆系统

状态：框架已实现，长期使用和删除/覆盖策略待补。

目标：

- 保留多轮任务上下文。
- 存储长期事实。
- 记录用户偏好。
- 为 LLM 构造更贴合用户的上下文。

范围：

- `moss/memory/short_memory.py`
- `moss/memory/long_memory.py`
- `moss/memory/preference_memory.py`
- `moss/memory/summarizer.py`
- `moss/memory/store.py`
- `moss/memory/schemas.py`

验收标准：

- 可写入和读取用户偏好。
- 可区分事实记忆和风格偏好。
- 不保存 API key 或敏感隐私。
- 记忆检索结果可测试。

## v0.6 自我进化 1.0

状态：Mac 端基础已实现，真实长期数据待验证。

目标：

- 基于用户打断、纠正、任务成功、延迟等信号优化策略。
- 只做策略级在线优化，不做端侧大模型训练。

范围：

- `moss/logging/*`
- `moss/evolve/reward_engine.py`
- `moss/evolve/reward_rules.py`
- `moss/evolve/bandit.py`
- `moss/evolve/policy_store.py`
- `moss/evolve/preference_builder.py`
- `scripts/export_logs.py`
- `scripts/sync_policy.py`

验收标准：

- turn/tool 级日志完整。
- reward 由可解释组件组成。
- Bandit 策略变化能从日志解释。
- DPO 偏好对可离线导出。
- 高风险任务不探索。
- 风格 reward 不盖过任务 reward。

当前不实现：

- PPO 在线训练。
- 端侧大模型训练。
- 云端策略同步。

## v0.7 Orange Pi 部署

状态：未实现。

目标：

- MOSS 能作为 Orange Pi Zero 3 常驻服务运行。
- 开机自启。
- 异常可重启。
- 日志可查看。

范围：

- `deploy/install_deps.sh`
- `deploy/edge_start.sh`
- `deploy/edge_stop.sh`
- `deploy/edge_restart.sh`
- `deploy/update_project.sh`
- `deploy/systemd/moss.service`
- `moss/edge/*`

验收标准：

- systemd service 可启动、停止、重启。
- 断网、设备缺失、API 失败有清晰错误。
- 日志写入 `data/logs/`。
- 重启后不丢关键状态。

## 总体推进原则

- 每一版必须有测试或 smoke script。
- 每一版必须更新文档。
- 不跨阶段引入高复杂度模块。
- 优先让系统“稳定可用”，再让系统“聪明”。
