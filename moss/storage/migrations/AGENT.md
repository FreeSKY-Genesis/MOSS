# migrations 开发规则

## 原则

- 使用有序编号。
- 早期原型可使用 `CREATE TABLE IF NOT EXISTS`。
- schema 字段命名要清晰。
- 新增表时同步更新 storage README 和测试。

## 禁止

- 不要在 migration 中删除用户数据。
- 不要存 API key。
- 不要把大音频或图片直接塞进 SQLite。
- 不要无说明地修改旧 migration。

## 验收

新增 migration 后应测试：

- 空数据库初始化。
- 重复执行。
- 表和索引存在。
- 旧数据不丢失。
