## 变更概述

-

## 影响范围

-

## 验证

- [ ] `python3 -m pytest -q`
- [ ] `python3 scripts/init_db.py`
- [ ] 未运行，原因：

## 提交信息

- [ ] Commit message 符合 `type: summary` 格式，例如 `docs: add github repository framework`。

## 文档和配置

- [ ] 不涉及文档或配置变化。
- [ ] 已同步更新相关 README / `docs/` / 配置说明。

## 安全和数据

- [ ] 未提交 `.env`、API key、token、密码、cookie、Authorization header 或私钥。
- [ ] 未提交真实音频、图片、日志、SQLite 数据库或 `data/` 下的运行时数据。
- [ ] 单元测试不依赖真实硬件、API key、模型下载或网络。

## 状态口径

- [ ] 没有把待验证能力写成已稳定。
- [ ] 没有新增部署、systemd 或边缘健康检查的假实现。
