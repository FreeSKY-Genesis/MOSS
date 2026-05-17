# storage 存储模块

`moss/storage/` 负责 SQLite 初始化和迁移。当前 JSONL 仍是日志主存储，SQLite 用作 Mac 端可重复初始化和后续查询基础。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `sqlite_store.py` | SQLite 连接、迁移执行、表列表查询 | 可用 |
| `migrations/001_init.sql` | sessions、turns 基础表 | 可用 |
| `migrations/002_events.sql` | tool_events 表 | 可用 |
| `migrations/003_rewards.sql` | reward_events 表 | 可用 |
| `migrations/004_policies.sql` | policy_snapshots 表 | 可用 |

## 初始化

```bash
python3 scripts/init_db.py
```

脚本会读取 `configs/dev.yaml` 中的 `paths.sqlite_db`，并可重复执行迁移。

## 边界

- SQLite 不保存 API key。
- 音频、图片、导出文件仍保存在文件系统。
- 大对象不直接塞进 SQLite。
