# 脚本目录

`scripts/` 保存开发、检查、初始化、导出和同步入口。脚本应保持薄封装，业务逻辑应放在 `moss/` 包内。

## 文件说明

| 脚本 | 职责 | 当前状态 |
| --- | --- | --- |
| `run_dev.py` | 开发机主链路入口，调用 `moss.main.run_dev()` | 可用 |
| `run_edge.py` | 板端入口 | 当前复用 run_dev，未形成真正 edge 模式 |
| `check_audio.py` | VAD 录音并回放 | 可用但需硬件验证 |
| `check_tts.py` | TTS 合成/朗读检查 | 可用但需系统验证 |
| `check_camera.py` | 摄像头抓帧、图片预处理、可选 VLM 检查 | 可用 |
| `init_db.py` | 初始化 SQLite 并执行 migrations | 可用 |
| `export_logs.py` | 导出 turn 指标和 DPO 偏好对 | 可用 |
| `sync_policy.py` | 查看本地 Bandit 策略状态 | 可用，不做云端同步 |

## 常用命令

```bash
python scripts/check_audio.py
python scripts/check_tts.py
python scripts/check_camera.py
python scripts/init_db.py
python scripts/export_logs.py
python scripts/sync_policy.py
python scripts/run_dev.py
```

## 脚本设计要求

- 能从仓库根目录直接运行。
- 输出清晰，方便定位失败。
- 会触发 provider/API key 的入口脚本必须自动加载根目录 `.env`，不要要求用户手动 `export`。
- 硬件自检脚本不应依赖 LLM API key。
- 初始化脚本要可重复执行。
- 写数据前应明确目标目录。
- 不在脚本中散落业务逻辑。

## 近期任务

1. 让 `run_edge.py` 支持板端配置。
2. 给 `export_logs.py` 增加更多指标。
3. 后续如需云端同步，再扩展 `sync_policy.py`。
