# systemd 服务

`deploy/systemd/` 保存 MOSS 的 systemd service 文件。当前不保留空 `moss.service`，板端常驻运行能力尚未实现。

## 目标 service 行为

未来 `moss.service` 应满足：

- 指定正确工作目录。
- 使用项目虚拟环境 Python。
- 运行 `scripts/run_edge.py`。
- 加载 `.env` 或 EnvironmentFile。
- 设置自动重启。
- 将日志写入 journal 或 `data/logs/`。
- 不输出 API key。

## 需要明确的部署变量

- 项目安装路径。
- 运行用户。
- Python 虚拟环境路径。
- `.env` 路径。
- 日志路径。
- 是否使用 ALSA/PulseAudio/PipeWire。

## 验收命令

未来实现后应能执行：

```bash
systemctl status moss
journalctl -u moss -n 100
systemctl restart moss
```

当前这些命令没有意义，因为 service 文件尚未创建。
