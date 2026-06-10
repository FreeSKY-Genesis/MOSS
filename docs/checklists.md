# 验收清单

本文档把各阶段的验收项集中列出，方便开发时逐项检查。

## 语音增强验收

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

## 视觉验收

- `python scripts/check_camera.py` 能抓取单帧。
- 图片写入 `data/cache/image/`。
- 图片尺寸受控。
- 图片文件大小受控。
- VLM 服务提供方可用 fake 响应测试。
- “看看这个”类文本能触发视觉。
- 普通问答不触发视觉。
- VLM 失败时主链路不崩溃。
- 不常开视频上传。

## Agent 工具验收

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
- `note` / `reminder` 等副作用工具第一次请求不写文件。
- 用户回复“确认”后，pending confirmation 能执行原工具。
- 用户回复“取消”后，pending confirmation 不执行工具。
- `weather` / `web_search` disabled 时不请求网络。
- 外部工具 fake provider 测试不依赖 API key。
- 工具调用被日志记录。

## 记忆验收

- 能写入短期记忆。
- 能读取短期记忆。
- 能写入长期事实。
- 能写入偏好记忆。
- 能区分事实和偏好。
- 能删除或覆盖记忆。
- fact 和 preference 的覆盖/删除不会串类型。
- 记忆不会保存 API key。
- 检索结果可测试。

## 自我进化验收

- turn 级日志完整。
- 奖励组件可单独计算。
- 奖励总分可解释。
- 策略存储可持久化。
- Bandit 可选择动作。
- Bandit 可更新动作。
- 高风险任务探索率为 0。
- 每轮只探索一个策略变量。
- 策略变化有日志依据。
- 策略更新失败不影响主链路。

## 端侧模型工程验收

- `llm.provider=local` / `ollama` / `llama_cpp` 能构造本地 chat/completions 客户端。
- 无 API key 的本地服务不会发送 Authorization header。
- `edge_models.active` 能解析到有效模型产物。
- `post_training` 训练后流程清单能导出。
- 训练后流程清单不包含真实 API key 或用户原始日志。
- 训练后流程清单能说明基础产物、偏好对数量、目标运行时和输出策略。
- 训练不在 Mac 主链路或 Orange Pi 端执行。
- adapter 未人工验收前保持禁用。

## 项目文件整理验收

- `docs/code_tree.txt` 和真实源码结构一致。
- `docs/README.md` 推荐阅读顺序包含新增系统文档。
- `docs/module_map.md` 包含新增 Python 子包。
- 根 `README.md`、`docs/project_overview.md`、`docs/project_status.md` 对能力状态描述一致。
- `scripts/README.md` 包含新增脚本的读写路径和依赖说明。
- `configs/README.md` 包含新增配置项。
- `tests/README.md` 包含新增测试覆盖点。
- `.gitignore` 覆盖缓存、真实运行数据、音频、图片和压缩包。
- `data/README.md` 明确运行时数据目录和不提交原则。
- 不删除 `data/` 中用户数据，不把缓存文件写入文档文件树。

## 板端部署验收

- install 脚本可重复执行。
- start 脚本可启动。
- stop 脚本可停止。
- restart 脚本可重启。
- systemd 服务可 start/status/restart。
- 开机自启可用。
- 日志可通过 journal 或文件查看。
- 缺硬件时错误清晰。
- 断网时错误清晰。
- 不泄露 API key。
