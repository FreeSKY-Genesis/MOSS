# data 运行时数据目录

`data/` 保存 MOSS 运行时产生的数据。这里不是源码目录，未来应谨慎管理，避免提交用户隐私数据。

## 子目录说明

| 目录 | 用途 |
| --- | --- |
| `db/` | SQLite 数据库。 |
| `cache/audio/` | 用户输入录音缓存。 |
| `cache/tts/` | TTS 输出缓存。 |
| `cache/image/` | 摄像头抓帧缓存。 |
| `logs/events/` | turn 和工具事件日志。 |
| `logs/rewards/` | reward 计算结果。 |
| `logs/sessions/` | session 级日志。 |
| `memory/short/` | 短期记忆。 |
| `memory/long/` | 长期记忆。 |
| `memory/preferences/` | 偏好记忆。 |
| `exports/preference_pairs/` | 偏好对导出。 |
| `exports/trajectories/` | 轨迹导出。 |
| `exports/metrics/` | 指标导出。 |

## 当前状态

- `data/db/moss.sqlite3` 存在，但初始化脚本目前只创建空文件。
- `data/cache/audio/input.wav` 已存在，属于运行缓存。
- 日志、记忆、导出目录已预留。

## 数据管理原则

- 不提交真实用户日志。
- 不提交真实用户音频和图片。
- 不在这里保存 API key。
- 缓存可以清理，但用户数据不能随意删除。
- 数据 schema 变更应通过 migrations。

## 后续任务

1. 明确哪些数据进入 gitignore。
2. 实现日志落盘。
3. 实现 SQLite 迁移。
4. 实现数据导出。
5. 实现日志轮转和缓存清理。
