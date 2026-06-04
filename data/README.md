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
| `memory/policies/` | contextual Bandit 多策略表。 |
| `exports/preference_pairs/` | 偏好对导出。 |
| `exports/trajectories/` | 轨迹导出。 |
| `exports/metrics/` | 指标导出。 |
| `exports/eval/` | 本地 Agent eval summary。 |
| `exports/post_training/` | post-training manifest。 |

## 当前状态

- `data/db/moss.sqlite3` 属于运行时数据库；`scripts/init_db.py` 可重复执行 SQLite migrations。
- `data/cache/*`、`data/logs/*`、`data/memory/*` 和 `data/exports/*` 都是运行时产物，默认不提交。
- `exports/preference_pairs/` 和 `exports/post_training/` 用于离线训练数据链路；MOSS 只导出数据和 manifest，不在端侧训练模型。

## 数据管理原则

- 不提交真实用户日志。
- 不提交真实用户音频和图片。
- 不在这里保存 API key。
- 缓存可以清理，但用户数据不能随意删除。
- 数据 schema 变更应通过 migrations。

## 后续任务

1. 增加日志轮转和缓存清理脚本。
2. 为导出数据增加 schema version。
3. 为策略表增加离线评估和回滚说明。
