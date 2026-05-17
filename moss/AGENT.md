# `moss` 包开发规则

## 总体规则

- `moss.main` 保持可读、可调试，不要过早变成复杂框架。
- 新模块接入主链路前必须有测试和文档。
- 硬件相关代码放在 `audio`、`vision`、`edge`，不要散落到 core 或 llm。
- provider 相关代码放在 `llm` 或未来 STT/TTS/VLM client，不要和业务流程耦合。
- 占位模块不要被主流程 import，除非已经实现。

## 依赖边界

- `utils` 不能依赖业务模块。
- `core` 不能依赖硬件和 provider。
- `llm` 不应依赖 audio、vision、tools。
- `agent` 不应直接操作麦克风、摄像头、音箱。
- `evolve` 应基于日志，不应直接劫持主流程。

## 验收

修改 `moss/` 后应检查：

- 主链路是否仍能启动。
- 新逻辑是否可测试。
- 配置是否更新。
- 文档是否更新。
- 是否引入了硬件或 API 的不可控依赖。
