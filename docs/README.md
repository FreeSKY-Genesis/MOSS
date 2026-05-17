# 文档目录

本目录承载项目的工程文档。文档目标不是宣传项目，而是让后续开发者能够明确知道：项目当前在哪里、下一步做什么、每个模块应该如何验收。

## 推荐阅读顺序

1. `project_handoff_overview.md`：给新同学的项目交接总览，从环境到整体框架。
2. `project_status.md`：项目当前状态，区分已实现、待验证和未实现。
3. `architecture.md`：整体系统架构，说明边缘运行时、云端大脑和云端学习层。
4. `roadmap.md`：v0.1 到 v0.7 的版本路线和验收标准。
5. `audio_pipeline.md`：当前最核心的语音链路。
6. `vision_pipeline.md`：按需视觉能力设计。
7. `agent_design.md`：Agent planner、executor、工具协议和策略。
8. `self_evolution_design.md`：自我进化边界、reward 和 Bandit。
9. `rl_practice_plan.md`：本项目后续 RL 实践路线、可做场景、算法选择和风险边界。
10. `module_map.md`：代码模块地图和依赖方向。
11. `development_workflow.md`：开发、测试、配置、文档和交付流程。
12. `checklists.md`：各阶段验收清单。
13. `hardware_setup.md`：硬件方案与风险。
14. `orange_pi_zero3_setup.md`：板端部署准备。
15. `api_keys_setup.md`：API key 管理规范。

## 文档维护原则

- 所有状态必须和代码一致。
- 不能把空文件、占位目录或设计方案写成已完成。
- 新增功能必须同步补充对应文档。
- 阶段完成必须写清楚验收标准和实际验证结果。
- 文档应尽量给出开发顺序、输入输出、失败模式和测试要求。

## 和目录级文档的关系

`docs/` 负责系统层说明；各代码目录下的 `README.md` 和 `AGENT.md` 负责模块层说明。例如：

- 音频主链路看 `docs/audio_pipeline.md`。
- 音频模块内文件职责看 `moss/audio/README.md`。
- 修改音频模块的规则看 `moss/audio/AGENT.md`。
