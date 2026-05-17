# 模块地图

本文档描述仓库模块边界、当前状态和推荐依赖方向。它用于防止后续开发时模块互相乱引用。

## 顶层目录

| 目录 | 职责 | 状态 |
| --- | --- | --- |
| `configs/` | YAML 配置 | 部分可用 |
| `scripts/` | 启动、自检、初始化、导出脚本 | 部分可用 |
| `moss/` | Python 主包 | 部分可用 |
| `docs/` | 工程文档 | 已补齐基础 |
| `deploy/` | 板端部署 | 未实现 |
| `tests/` | 自动化测试 | 部分实现 |
| `data/` | 运行时数据 | 目录已准备 |

## Python 模块

| 模块 | 状态 | 职责 |
| --- | --- | --- |
| `moss.main` | 已实现 | 同步式开发主循环。 |
| `moss.app` | 已实现 | 包入口。 |
| `moss.core` | 部分实现 | session、context、FSM、未来 runtime/event bus。 |
| `moss.audio` | 部分实现 | 录音、播放、VAD、STT、TTS、唤醒。 |
| `moss.llm` | 部分实现 | Qwen client、OpenAI Responses client、router、prompt。 |
| `moss.vision` | 框架实现 | fake/opencv 摄像头、图像处理、VLM、视觉触发。 |
| `moss.agent` | 框架实现 | controller、planner、executor、策略、回复构建。 |
| `moss.agent.tools` | 部分实现 | Tool base、registry、system_status、note、reminder、camera_describe、weather/web_search 未配置返回。 |
| `moss.memory` | 框架实现 | JSONL 短期、长期、偏好记忆和摘要。 |
| `moss.logging` | 部分可用 | turn/tool JSONL 事件、脱敏写入、日志读取和基础指标。 |
| `moss.storage` | 部分可用 | SQLite store 和可重复 migrations。 |
| `moss.evolve` | 部分可用 | reward、bandit、policy store、DPO preference pair 构建；cloud sync 未实现。 |
| `moss.edge` | 未实现 | 板端设备、健康、进程、网络监控。 |
| `moss.utils` | 部分实现 | config、env、retry、json、ids、timers。 |

## 推荐依赖方向

```text
scripts
  -> moss.main / moss.app
  -> core + audio + llm
  -> agent
  -> tools + vision + memory
  -> logging + storage + evolve
  -> utils
```

更具体地说：

- `utils` 不应依赖业务模块。
- `core` 不应依赖 provider、硬件或工具。
- `audio` 可以依赖 `utils`，但不应依赖 Agent。
- `llm` 可以依赖 `utils`，但不应依赖 audio、vision 或 tools。
- `agent` 可以依赖 tools、memory、llm 接口，但不应直接操作硬件。
- `tools` 可以调用 vision 或 edge 的接口，但应通过抽象边界。
- `evolve` 应依赖 logging 数据，不应直接侵入主流程。

## 当前容易出问题的边界

### LLM 初始化

`LLMRouter` 已改为惰性初始化，缺 API key 不会阻塞硬件 smoke script；只有真正调用 provider 时才读取密钥。

### Storage 迁移

`scripts/init_db.py` 会执行 `moss/storage/migrations/*.sql`，当前创建 sessions、turns、tool_events、rewards 和 policy_arms 表。迁移必须可重复执行，不要在迁移里写真实运行数据。

### Agent 接入

Agent 已通过 `configs/agent.yaml` 的 `agent.enabled` 开关接入 `moss/main.py`。开启后走 `AgentController`，并可选使用 memory、logging、reward 和 Bandit。工具失败必须返回结构化错误，不能让主语音链路崩溃。

### 自我进化

当前只做轻量策略层在线优化：Bandit 根据 reward 调整回答风格 arm。DPO 只导出偏好对数据，不在本机训练；PPO 未实现，也不应在 Orange Pi 端运行。

## 模块完成标准

一个模块从“占位”变为“实现”，至少需要：

- 非空业务代码。
- 输入输出说明。
- 配置项说明。
- 单元测试。
- 失败处理。
- 对应 README 和 AGENT 更新。
