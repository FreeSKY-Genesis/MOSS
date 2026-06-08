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
| `moss.core` | 部分实现 | 会话、上下文、FSM、未来运行时/事件总线。 |
| `moss.audio` | 部分实现 | 录音、播放、VAD、STT、TTS、唤醒。 |
| `moss.llm` | 部分实现 | Qwen 客户端、OpenAI Responses 客户端、本地 chat/completions 客户端、路由、提示词、端侧模型产物登记表。 |
| `moss.vision` | 框架实现 | fake/opencv 摄像头、图像处理、VLM、视觉触发。 |
| `moss.agent` | 框架实现 | LangGraph 运行时、LangChain runnable/tool-calling 规划器、LangChain 记忆抽取器、ToolNode 执行器。 |
| `moss.agent.tools` | 部分实现 | LangChain BaseTool 基类、登记表、system_status、note、reminder、camera_describe、weather/web_search 未配置返回。 |
| `moss.eval` | 部分可用 | 本地 Agent 评测用例、评测运行和摘要导出。 |
| `moss.memory` | 框架实现 | JSONL 短期、长期、偏好记忆和摘要。 |
| `moss.logging` | 部分可用 | turn/tool JSONL 事件、脱敏写入、日志读取和基础指标。 |
| `moss.storage` | 部分可用 | SQLite 存储和可重复迁移。 |
| `moss.evolve` | 部分可用 | 奖励、反馈、上下文 Bandit、策略管理器、策略存储、DPO 偏好对构建、训练后流程清单导出；云同步未实现。 |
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
- `core` 不应依赖服务提供方、硬件或工具。
- `audio` 可以依赖 `utils`，但不应依赖 Agent。
- `llm` 可以依赖 `utils`，但不应依赖 audio、vision 或 tools。
- `agent` 可以依赖 tools、memory、llm 接口，但不应直接操作硬件。
- `tools` 可以调用 vision 或 edge 的接口，但应通过抽象边界。
- `evolve` 应依赖 logging 数据，不应直接侵入主流程。

## 当前容易出问题的边界

### LLM 初始化

`LLMRouter` 已改为惰性初始化，缺 API key 不会阻塞硬件冒烟检查脚本；只有真正调用服务提供方时才读取密钥。

### Storage 迁移

`scripts/init_db.py` 会执行 `moss/storage/migrations/*.sql`，当前创建 sessions、turns、tool_events、rewards 和 policy_arms 表。迁移必须可重复执行，不要在迁移里写真实运行数据。

### Agent 接入

Agent 已通过 `configs/agent.yaml` 的 `agent.enabled` 开关接入 `moss/main.py`。开启后走 `AgentController`，默认使用 `agent.runtime=langgraph`。默认设计是 LangGraph 编排对话轮次状态，LangChain 提示词/runnable、provider tool-calling 和解析链做行为、工具和视觉判断，工具继承 LangChain `BaseTool` 并通过 LangGraph `ToolNode` 执行。旧规则规划器不再作为运行时 fallback。工具失败必须返回结构化错误，不能让主语音链路崩溃。

### 自我进化

当前只做轻量策略层在线优化：上下文 Bandit 根据奖励调整风格、记忆、视觉、模型、工具、澄清和主动性策略动作。DPO 只导出偏好对数据，训练后流程清单只描述基础产物、偏好数据和 adapter 输出策略，不在本机训练；PPO 未实现，也不应在 Orange Pi 端运行。

## 模块完成标准

一个模块从“占位”变为“实现”，至少需要：

- 非空业务代码。
- 输入输出说明。
- 配置项说明。
- 单元测试。
- 失败处理。
- 对应 README 和 AGENT 更新。
