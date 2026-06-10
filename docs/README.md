# 文档目录

本目录承载项目的工程文档。文档目标不是宣传项目，而是让后续开发者能够明确知道：项目当前在哪里、下一步做什么、每个模块应该如何验收。

## 推荐阅读顺序

1. `project_overview.md`：项目总图、边界、当前事实和近期工作队列。
2. `project_handoff_overview.md`：给新同学的项目交接总览，从环境到整体框架。
3. `project_status.md`：项目当前状态，区分已实现、待验证和未实现。
4. `architecture.md`：整体系统架构，说明边缘运行时、云端大脑和云端学习层。
5. `roadmap.md`：阶段路线和验收标准。
6. `audio_pipeline.md`：当前最核心的语音链路。
7. `vision_pipeline.md`：按需视觉能力设计。
8. `agent_design.md`：Agent planner、executor、工具协议和策略。
9. `agent_engineering_workflows.md`：Agent/RL/工具/记忆/音频工程化能力的使用说明、配置和验收。
10. `agent_topology.md`：LangGraph/ReAct 节点、工具、记忆、策略和日志的调用关系。
11. `self_evolution_design.md`：自我进化边界、奖励、Bandit 和离线偏好学习。
12. `rl_practice_plan.md`：RL 实践路线、工业参考、Agent/RL 岗位技能映射、端侧模型训练后工作流。
13. `module_map.md`：代码模块地图和依赖方向。
14. `repository_structure.md`：标准 GitHub/Python 仓库结构和目录职责。
15. `development_workflow.md`：开发、测试、配置、文档和交付流程。
16. `checklists.md`：各阶段验收清单。
17. `hardware_setup.md`：硬件方案与风险。
18. `orange_pi_zero3_setup.md`：板端部署准备。
19. `api_keys_setup.md`：API key 管理规范。
20. `CONTRIBUTING.md`：贡献流程。
21. `SECURITY.md`：安全问题报告和敏感数据规则。
22. `SUPPORT.md`：获取帮助的方式和边界。
23. `CODE_OF_CONDUCT.md`：行为准则。
24. `CHANGELOG.md`：变更记录。

## 按任务阅读

| 任务 | 推荐文档 |
| --- | --- |
| 了解当前真实状态 | `project_status.md`、`module_map.md`、`project_overview.md` |
| 跑主语音链路 | `audio_pipeline.md`、`../README.md`、`../configs/README.md` |
| 改 Agent / ReAct / 工具 | `agent_design.md`、`agent_engineering_workflows.md`、`agent_topology.md`、`moss/agent/README.md` |
| 改 RL / 奖励 / 策略 | `self_evolution_design.md`、`rl_practice_plan.md`、`moss/evolve/README.md` |
| 改外部工具 / 工具确认 / 记忆覆盖 | `agent_engineering_workflows.md`、`moss/agent/tools/README.md`、`moss/memory/README.md` |
| 改本地/端侧模型 | `architecture.md`、`rl_practice_plan.md`、`moss/llm/README.md`、`configs/README.md` |
| 做板端迁移准备 | `orange_pi_zero3_setup.md`、`hardware_setup.md` |
| 参与贡献或提 PR | `CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`SECURITY.md` |
| 获取帮助或报告问题 | `SUPPORT.md`、`SECURITY.md` |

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
