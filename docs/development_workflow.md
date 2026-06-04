# 开发流程

本文档定义 MOSS 的开发、测试、配置、文档和交付流程。当前项目处于早期阶段，最重要的是保证每一步可验证。

## 默认开发流程

1. 选择一个明确目标，例如 VAD 验证。
2. 阅读相关文档和目录 `AGENT.md`。
3. 确认当前代码状态，不假设占位文件已经实现。
4. 设计最小可交付切片。
5. 修改代码。
6. 补测试或 smoke script。
7. 更新配置。
8. 更新文档。
9. 运行验证。
10. 记录剩余风险。

## 代码修改原则

- 优先小改动。
- 保持主链路可运行。
- 不做无关重构。
- 不引入大框架解决小问题。
- 不把硬件依赖写死。
- 不把 API key 写死。
- 不把未来模块提前强接进主流程。

## 测试策略

| 类型 | 目标 | 要求 |
| --- | --- | --- |
| 单元测试 | 验证纯逻辑 | 不依赖硬件和真实 API。 |
| provider 测试 | 验证请求/响应处理 | 使用 fake response。 |
| 硬件 smoke test | 验证麦克风、音箱、摄像头 | 放在 `scripts/`。 |
| 集成测试 | 验证主链路 | 可手动，需要记录环境。 |

当前最需要补：

- `EnergyVAD` 测试。
- `ConversationContext` 测试。
- `SessionManager` 测试。
- `LLMRouter` message 构造测试。
- `TTSClient` backend 分支测试。
- `STTClient` backend 分支测试。
- `init_db` migration 测试。

当前已经有基础覆盖：

- Agent runtime、planner、tool executor、guardrails、fixture eval。
- memory store、memory extractor。
- reward engine、feedback、contextual Bandit、policy manager。
- LLM router、OpenAI Responses client、本地 chat/completions client。
- 端侧模型 registry 和 post-training manifest。

## 配置策略

配置应遵循：

- 模型 provider 放在 `configs/models.yaml`。
- 音频参数放在 `configs/audio.yaml`。
- 路径和运行模式放在 `configs/dev.yaml` 或未来 `configs/edge.yaml`。
- reward 权重放在 `configs/rewards.yaml`。
- 日志路径和 schema 配置放在 `configs/logging.yaml`。
- 密钥只放 `.env` 或系统环境变量。

新增配置时必须：

- 有默认值。
- 有文档说明。
- 有缺失配置时的错误处理。
- 更新对应模块 README。

## 文档策略

文档分三层：

1. 根文档：项目总览和当前事实。
2. `docs/`：系统设计、路线图、模块方案。
3. 模块目录：具体职责和开发约束。

任何能力状态变化，都要同步文档。例如视觉从“未实现”变成“待验证”，必须更新：

- `README.md`
- `PROJECT.md`
- `docs/project_status.md`
- `docs/roadmap.md`
- `docs/vision_pipeline.md`
- `moss/vision/README.md`

## 提交前检查

提交或交付前至少检查：

- 是否误改了无关业务代码。
- 是否新增空文件。
- 是否把占位能力写成已完成。
- 是否有测试或明确说明为什么无法测试。
- 是否更新了相关文档。
- 是否泄露 API key 或用户数据。

## 项目整理流程

当一次改动新增多个模块、脚本或文档时，按下面顺序整理：

1. 更新 `docs/project_status.md`，确认已实现、待验证、未实现边界。
2. 更新 `docs/module_map.md` 和 `moss/README.md`，让新增子包可发现。
3. 更新 `scripts/README.md`、`configs/README.md`、`tests/README.md`。
4. 重建 `code_tree.txt`，但只展示 `data/` 目录骨架，不列真实缓存、日志、图片、音频或数据库文件。
5. 检查 `.gitignore` 是否覆盖新产生的运行时产物。
6. 运行相关测试和 `python3 -m pytest -q`。

## 阶段完成标准

一个阶段可以标记为完成，必须满足：

- 主路径可运行。
- 失败模式可定位。
- 测试或 smoke script 覆盖核心路径。
- 配置文件可读。
- 文档准确。
- 下一阶段依赖清晰。
