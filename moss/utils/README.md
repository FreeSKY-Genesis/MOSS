# utils 通用工具

`moss/utils/` 保存通用工具函数。它应保持低依赖、通用、可测试，不应混入业务逻辑。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `config.py` | YAML 加载、项目路径解析、父目录创建 | 可用 |
| `env.py` | 简单 `.env` 加载器 | 可用 |
| `jsonx.py` | JSON helper | 简单实现 |
| `retry.py` | retry helper | 简单实现 |
| `ids.py` | ID helper | 简单实现 |
| `timers.py` | 计时 helper | 简单实现 |
| `audio_format.py` | 音频格式 helper | 简单实现 |

## 边界

utils 可以提供：

- 配置加载。
- 文件路径处理。
- JSON 读写。
- retry。
- ID。
- timer。

utils 不应提供：

- LLM provider。
- 音频录制。
- 摄像头访问。
- Agent planning。
- reward 计算。

## 近期任务

1. 为 config loader 增加测试。
2. 为 env loader 增加测试。
3. 增加配置校验 helper。
4. 删除或迁移过于领域化的工具。
