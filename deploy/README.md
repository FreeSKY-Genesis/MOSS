# deploy 部署目录

`deploy/` 用于 Orange Pi Zero 3 板端部署。当前不保留空脚本和空 systemd service，部署能力尚未实现。

## 目标

未来部署能力应支持：

- 安装系统依赖。
- 安装 Python 依赖。
- 启动 MOSS。
- 停止 MOSS。
- 重启 MOSS。
- 更新项目代码。
- 注册 systemd service。
- 查看日志。

## 计划文件

这些文件当前未创建，等部署实现时再新增，避免保留空占位文件。

| 文件 | 目标职责 |
| --- | --- | --- |
| `install_deps.sh` | 安装系统包、Python 依赖、虚拟环境 |
| `edge_start.sh` | 启动 MOSS 服务或前台进程 |
| `edge_stop.sh` | 停止 MOSS |
| `edge_restart.sh` | 重启 MOSS |
| `update_project.sh` | 安全更新代码和依赖 |
| `systemd/moss.service` | systemd 服务定义 |

## 设计原则

- 脚本必须可重复执行。
- 不要删除用户数据。
- 不要把 API key 写入脚本。
- 错误输出要能指导排查。
- install 和 update 要区分。
- 先支持前台启动，再支持 systemd。

## 推荐实现顺序

1. 实现 `edge_start.sh`，前台启动 `python scripts/run_edge.py`。
2. 实现 `edge_stop.sh` 和 `edge_restart.sh`。
3. 实现 `moss.service`。
4. 实现 `install_deps.sh`。
5. 实现 `update_project.sh`。
6. 加入日志查看说明。

## 验收标准

- Orange Pi 重启后服务能自动启动。
- 服务失败后能自动重启。
- 日志可查看。
- 缺少硬件或 API key 时错误清晰。
- 脚本重复执行不会破坏数据。
