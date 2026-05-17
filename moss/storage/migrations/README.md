# SQLite 迁移

本目录保存 SQLite schema 迁移。`scripts/init_db.py` 会按文件名顺序执行这些 SQL，并在数据库内记录已执行版本，所以可以重复运行。

## 当前文件

| 文件 | 作用 |
| --- | --- |
| `001_init.sql` | 创建 migration tracking、sessions、turns 基础表。 |
| `002_events.sql` | 创建 tool_events 表。 |
| `003_rewards.sql` | 创建 rewards 表。 |
| `004_policies.sql` | 创建 policy_arms 表。 |

## 规则

- 新迁移使用递增编号，例如 `005_xxx.sql`。
- 迁移必须可重复追踪，不要修改已经执行过的历史 SQL。
- 不在迁移里写真实运行数据、API key、token 或本地绝对路径。
- 表结构变化后同步更新 `moss/storage/README.md`、相关测试和 `docs/project_status.md`。

## 验证

```bash
python3 scripts/init_db.py
python3 -m pytest tests/test_storage.py -q
```
