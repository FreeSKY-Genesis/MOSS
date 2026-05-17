# 配置修改规则

## 必须遵守

- 使用中文注释说明硬件和模型相关参数。
- 不提交真实 API key。
- YAML 中只能写环境变量名，例如 `api_key_env: "DASHSCOPE_API_KEY"`，不能写真实 key。
- 不把阈值、路径、模型名硬编码到业务代码里。
- 新增配置项时，同步更新相关模块 README 和文档。
- 配置项命名应稳定、直观，避免同一概念多个名字。

## 建议

- 对布尔开关使用明确名称，例如 `interrupt_enabled`。
- 对时间统一写单位，例如 `_ms`、`_seconds`、`timeout_sec`。
- 对路径优先使用相对项目根目录路径。
- 对 provider 配置保留 `base_url`、`api_key_env`、`timeout_sec`。

## 验收

配置变更完成后，应至少验证：

- `load_project_config()` 能加载。
- 缺少可选 key 时有默认值。
- 缺少必需 key 时错误清晰。
- README 中能找到该配置项说明。
