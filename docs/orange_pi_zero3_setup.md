# Orange Pi Zero 3 部署准备

本文档描述将 MOSS 迁移到 Orange Pi Zero 3 的准备流程。当前仓库的 deploy 脚本和 systemd service 仍未实现，因此本文件是目标流程，不代表已经可一键部署。

## 目标

在 Orange Pi Zero 3 上实现：

- 开机自启 MOSS。
- 能稳定访问麦克风、摄像头、音箱。
- 能访问云端模型 API。
- 能写本地日志。
- 失败后能重启或给出清晰错误。

## 系统准备

建议使用稳定的 Armbian、Debian 或 Ubuntu 系系统镜像。优先选择包管理和硬件驱动更稳定的版本。

基本步骤：

1. 烧录系统到 TF 卡。
2. 首次启动并配置用户。
3. 开启 SSH。
4. 配置 Wi-Fi 或有线网络。
5. 更新系统包。
6. 安装 Python 3 和 venv。
7. 安装音频、摄像头相关系统依赖。
8. 克隆或复制 MOSS 仓库。
9. 创建 Python 虚拟环境。
10. 安装 `requirements.txt`。
11. 创建 `.env`。
12. 运行自检脚本。

## 建议命令形态

实际命令会随系统镜像变化，deploy 脚本实现前不要把这些视为最终命令。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_audio.py
python scripts/check_tts.py
python scripts/check_camera.py
板端主链路入口暂不实现。当前请先在 Mac 端使用：

```bash
python scripts/run_dev.py
```
```

## 自检项目

| 项目 | 脚本 | 当前状态 |
| --- | --- | --- |
| 音频录制和播放 | `scripts/check_audio.py` | 已有脚本，需板端验证。 |
| TTS | `scripts/check_tts.py` | 已有脚本，需板端验证。 |
| 摄像头 | `scripts/check_camera.py` | 已实现，需在 Orange Pi 上把 camera backend 配成 opencv 后验收。 |
| 主链路 | `scripts/run_edge.py` | 已显式禁用，真正 edge 模式未实现。 |

## systemd 目标

未来 `deploy/systemd/moss.service` 应满足：

- 设置正确 working directory。
- 使用项目虚拟环境 Python。
- 加载 `.env` 或通过 EnvironmentFile 注入。
- 标准输出写入 journal 或 `data/logs/`。
- 异常退出自动重启。
- 不把 API key 打印到日志。
- 服务用户权限最小化。

## deploy 脚本目标

| 脚本 | 目标 |
| --- | --- |
| `install_deps.sh` | 安装系统依赖和 Python 依赖。 |
| `edge_start.sh` | 启动服务或前台启动。 |
| `edge_stop.sh` | 停止服务。 |
| `edge_restart.sh` | 重启服务。 |
| `update_project.sh` | 安全更新项目代码和依赖。 |

## 板端验收标准

- 重启板子后 MOSS 自动启动。
- 麦克风、音箱、摄像头都能被识别。
- 缺 API key 时错误明确。
- 网络断开时不会死循环刷屏。
- 日志可定位最近一次失败。
- 不需要手动进入 Python 解释器才能恢复服务。

## 当前缺口

- 部署脚本尚未创建。
- 服务文件尚未创建。
- 边缘健康检查未实现。
- check_camera 已有脚本，但 Orange Pi 真机摄像头仍需验收。
- run_edge 仍复用 run_dev。

这些缺口解决前，项目不能算完成板端部署。
