# systemd 开发规则

## 原则

- service 文件保持简洁。
- 不写真实 API key。
- 运行用户和路径必须文档化。
- 重启策略要避免无限高频重启。
- 日志输出要便于排查。

## 禁止

- 不要硬编码开发机用户名。
- 不要把 `.env` 内容写入 service。
- 不要用 root 运行，除非有明确理由。
- 不要让 service 依赖未实现脚本。

## 验收

service 改动应在 Orange Pi 上验证：

- daemon-reload。
- start。
- status。
- restart。
- 开机自启。
- 日志查看。
