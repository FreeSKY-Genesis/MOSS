# llm 开发规则

## 原则

- API key 只从环境变量读取，环境变量名来自配置。
- `llm` 模块不负责定位或加载 `.env`；入口脚本或 `moss.main.run_dev()` 必须先调用 `load_env_file()`。
- 单元测试不能调用真实模型 API。
- 服务提供方错误要转成清晰异常。
- 路由行为必须可测试。
- 提示词变更要记录原因。

## 禁止

- 不要在 import 时发起网络请求。
- 不要在异常中打印 Authorization header。
- 不要在服务提供方客户端内硬编码 `.env` 路径或项目根目录。
- 不要让 llm 模块 import audio、vision 或 tools。
- 不要把服务提供方名和模型名写死在业务流程里。

## 验收

LLM 改动后应测试：

- 缺 API key 的错误。
- 服务提供方选择。
- messages 顺序。
- history 去重逻辑。
- HTTP 失败响应。
- 返回格式异常。
