# `.vscode` 目录规则

`.vscode/` 只保存本地开发辅助配置，不应承载项目运行逻辑。

## 修改要求

- 不把个人绝对路径、API key、token 或私有环境变量写入 VS Code 配置。
- 如果新增 launch/task 配置，命令必须从仓库根目录可运行。
- 运行参数变化时同步 `README.md` 或 `docs/development_workflow.md`。
