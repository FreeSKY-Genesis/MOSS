# tests 测试目录

`tests/` 用于自动化测试。当前视觉、Agent、记忆、自我进化关键纯逻辑、TTS、`.env` 加载和入口脚本环境加载约束已有基础测试，其它硬件和长链路仍需继续补覆盖。

## 当前问题

- `pyproject.toml` 已配置 pytest。
- 音频录放硬件路径仍缺少 mock 测试。
- storage、logging、evolve 已有基础测试，但还缺少长链路和异常路径覆盖。
- 当前测试不覆盖真实 API 调用、真实麦克风、真实音箱或真实摄像头。

## 优先补的测试

| 文件 | 应覆盖内容 |
| --- | --- |
| `test_tts.py` | backend 选择、pyttsx3_file 文件生成失败。 |
| `test_llm_router.py` | messages 构造、history 去重、provider 选择、本地 chat/completions client。 |
| `test_agent_planner.py` | Planner 实现后的 direct/clarify/tool 决策。 |
| `test_tool_executor.py` | 工具成功、失败、超时结构。 |
| `test_camera.py` | 图像预处理和 fake camera，不依赖真实摄像头。 |
| `test_agent_controller.py` | Agent 开关和视觉禁用路径。 |
| `test_memory.py` | JSONL 记忆、事实/偏好区分、敏感信息拒写。 |
| `test_env.py` | `.env` 加载和不覆盖已有环境变量。 |
| `test_script_env_loading.py` | 会触发 provider 的入口脚本必须加载 `.env`。 |
| `test_event_logger.py` | JSONL 写入、读取、敏感字段过滤。 |
| `test_reward_engine.py` | reward component、显式反馈和策略分。 |
| `test_bandit.py` | 选择、更新、高风险禁探索、context 分桶和单轮探索约束。 |
| `test_storage.py` | SQLite migrations 和幂等初始化。 |
| `test_export_logs.py` | metrics 和 DPO preference pair 导出逻辑。 |
| `test_edge_model_registry.py` | 端侧模型 artifact registry 和 active artifact。 |
| `test_post_training.py` | post-training manifest、偏好对计数和输出策略。 |

后续新增：

- `test_audio_recorder.py`：VAD 录音边界、chunk 重复问题、无语音 fallback。
- `test_audio_player.py`：分块播放、stop_event 打断。
- `test_stt.py`：补更多 faster-whisper 依赖错误和文本后处理边界。

## 测试原则

- 单元测试不依赖真实硬件。
- 单元测试不依赖真实 API key。
- 模型 provider 用 fake response。
- 硬件用 mock。
- 真机验证放在 `scripts/check_*.py`。

## 运行方式

```bash
pytest -q
```

当前推荐先运行：

```bash
python3 -m pytest -q
```
