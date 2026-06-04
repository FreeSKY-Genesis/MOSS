# `moss` Python 主包

`moss/` 是 MOSS 的核心代码包。当前主链路由 `main`、`core`、`audio`、`llm`、`utils` 组成；`agent` 已可通过配置接入主链路；`vision`、`memory`、`logging`、`storage`、`evolve` 已完成 Mac 端基础框架。`edge` 暂不实现。

## 顶层文件

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `main.py` | 开发模式同步主循环 | 可用 |
| `app.py` | 包入口，调用 `run_dev()` | 可用 |
| `__init__.py` | 包标记 | 空 |

## 子包说明

| 子包 | 职责 | 当前状态 |
| --- | --- | --- |
| `core/` | 上下文、session、状态机、未来 runtime/event bus | 部分实现 |
| `audio/` | 录音、播放、VAD、STT、TTS、wake gate | 部分实现 |
| `llm/` | 模型客户端、模型路由、prompt、端侧模型 artifact registry | 部分实现 |
| `vision/` | 摄像头、VLM、视觉触发 | 框架可用 |
| `agent/` | Planner、Executor、工具和策略 | 框架可用 |
| `eval/` | 本地 Agent fixture eval 和 summary 导出 | 部分可用 |
| `memory/` | 短期/长期/偏好记忆 | 框架可用 |
| `logging/` | turn/tool 级结构化日志和指标 | 部分可用 |
| `storage/` | SQLite migrations 和初始化 | 部分可用 |
| `evolve/` | Reward、contextual Bandit、策略管理、显式反馈、DPO 数据导出、post-training manifest | 部分可用 |
| `edge/` | 板端设备和健康检查 | 未实现 |
| `utils/` | 配置、env、retry、json 等工具 | 部分实现 |

## 当前主链路依赖

```text
moss.main
  -> moss.utils.config / env
  -> moss.core.session / context / fsm
  -> moss.audio.recorder / player / stt / tts / vad / wakeword
  -> moss.llm.router
  -> moss.agent.controller         # agent.enabled=true 时启用
  -> moss.logging / moss.evolve    # AgentController 内部可选使用
```

主循环仍保持同步、可调试。视觉、工具、记忆和策略优化都通过 `AgentController` 或工具边界接入，不应让 `moss.main` 直接承担复杂业务。

## 近期代码目标

1. 在真实摄像头和真实 VLM 上验收视觉链路。
2. 开启 `agent.enabled=true` 做 10-20 轮语音主链路验收。
3. 根据真实日志调 reward 权重、context key 和各 policy arms。
4. 接入真实 weather/web_search provider 前先确定 API 和密钥策略。
5. Deploy 和 Edge Health 暂缓到 Mac 端链路稳定后。
