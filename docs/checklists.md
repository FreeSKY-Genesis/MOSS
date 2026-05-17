# 验收清单

本文档把各阶段的验收项集中列出，方便开发时逐项检查。

## v0.2 语音增强验收

- `python scripts/check_audio.py` 能录音并回放。
- VAD 不明显吞掉开头。
- VAD 不在安静环境误触发。
- VAD 在普通说话音量下能稳定触发。
- `python scripts/check_tts.py` 至少一种后端可用。
- `python scripts/run_dev.py` 能完成连续 10-20 轮。
- 说 `moss` 后能进入主录音。
- 不说 `moss` 时不会频繁误唤醒。
- faster-whisper 模型能加载。
- STT 延迟可接受。
- TTS 播放能完成。
- interrupt_enabled 开启时，用户插话能停止播放。
- interrupt_enabled 开启时，播放期间按回车能停止播报。
- interrupt_enabled 开启时，音箱声音不会频繁误触发。
- 缺 API key 时，硬件自检仍可运行。
- 错误会进入 ERROR 状态并回到 IDLE。

## v0.3 视觉验收

- `python scripts/check_camera.py` 能抓取单帧。
- 图片写入 `data/cache/image/`。
- 图片尺寸受控。
- 图片文件大小受控。
- VLM provider 可用 fake response 测试。
- “看看这个”类文本能触发视觉。
- 普通问答不触发视觉。
- VLM 失败时主链路不崩溃。
- 不常开视频上传。

## v0.4 Agent 工具验收

- Planner 能输出 direct_answer。
- Planner 能输出 clarify。
- Planner 能输出 tool_call。
- Planner 能输出 vision_call。
- Executor 能处理工具成功。
- Executor 能处理工具失败。
- Executor 能处理工具超时。
- ToolRegistry 能注册和查找工具。
- 工具结果结构统一。
- 高风险工具需要确认。
- 工具调用被日志记录。

## v0.5 记忆验收

- 能写入短期记忆。
- 能读取短期记忆。
- 能写入长期事实。
- 能写入偏好记忆。
- 能区分事实和偏好。
- 能删除或覆盖记忆。
- 记忆不会保存 API key。
- 检索结果可测试。

## v0.6 自我进化验收

- turn 级日志完整。
- reward component 可单独计算。
- reward total 可解释。
- policy store 可持久化。
- Bandit 可选择 arm。
- Bandit 可更新 arm。
- 高风险任务探索率为 0。
- 每轮只探索一个策略变量。
- 策略变化有日志依据。
- 策略更新失败不影响主链路。

## v0.7 板端部署验收

- install 脚本可重复执行。
- start 脚本可启动。
- stop 脚本可停止。
- restart 脚本可重启。
- systemd service 可 start/status/restart。
- 开机自启可用。
- 日志可通过 journal 或文件查看。
- 缺硬件时错误清晰。
- 断网时错误清晰。
- 不泄露 API key。
