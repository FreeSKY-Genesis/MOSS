# `.ai/rules` 目录规则

本目录保存细分规则，供 Agent 渐进读取。不要把所有规则复制到根文档，根文档只保留入口和关键边界。

## 文件职责

- `project-architecture.md`：模块边界和依赖方向。
- `code-style.md`：代码风格和编辑约束。
- `commands.md`：常用命令、验证状态和 smoke 边界。
- `testing.md`：测试策略和模块测试地图。
- `git-workflow.md`：版本管理和变更提交规则。
- `security-and-boundaries.md`：安全、秘密和数据边界。

## 修改要求

- 使用中文。
- 只更新与当前行为一致的事实。
- 不把尚未实现的能力写成已完成。
- 涉及命令变化时同步 `AGENTS.md`、`README.md` 或相关模块 README。
