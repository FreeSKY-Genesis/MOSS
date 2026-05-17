# utils 开发规则

## 原则

- 保持通用。
- 保持低依赖。
- 不 import 业务模块。
- 工具函数应可单独测试。
- 错误信息要清晰。

## 禁止

- 不要把 provider client 放进 utils。
- 不要把 audio/vision/agent/evolve 逻辑放进 utils。
- 不要引入重依赖解决小问题。

## 验收

utils 改动应有：

- 单元测试。
- 边界条件测试。
- 文档更新。
- 无业务模块反向依赖。
