# deploy 开发规则

## 原则

- 部署脚本要幂等。
- 所有路径和用户假设要写清楚。
- 不把 secret 写进脚本或 service。
- 不做隐式 destructive 操作。
- 真机验证结果要记录到文档。

## 禁止

- 不要执行 `rm -rf data`。
- 不要自动覆盖 `.env`。
- 不要在没有说明的情况下修改系统服务。
- 不要把开发机路径写死到板端脚本。

## 验收

部署改动应验证：

- start/stop/restart。
- systemd enable/start/status。
- 日志路径。
- 重复执行。
- 失败回滚或错误提示。
