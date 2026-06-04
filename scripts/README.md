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
| `export_post_training.py` | 导出端侧模型 post-training manifest | 可用，不执行训练 |
| `sync_policy.py` | 查看本地多 policy Bandit 策略状态 | 可用，不做云端同步 |
| `eval_agent.py` | 运行本地 Agent eval fixture 并导出 summary | 可用，不依赖真实 API key |

## 常用命令

```bash
python scripts/check_audio.py
python scripts/check_tts.py
python scripts/check_camera.py
python scripts/init_db.py
python scripts/export_logs.py
python scripts/export_post_training.py
python scripts/sync_policy.py
python scripts/eval_agent.py
python scripts/run_dev.py
```

## 导出类脚本

| 脚本 | 读取 | 写入 | 硬件/API 依赖 |
| --- | --- | --- | --- |
| `export_logs.py` | `data/logs/turns.jsonl`、`data/logs/rewards/rewards.jsonl` | `data/exports/metrics/turn_metrics.json`、`data/exports/preference_pairs/dpo_pairs.json` | 无 |
| `export_post_training.py` | `configs/models.yaml`、可选 `data/exports/preference_pairs/dpo_pairs.json` | `data/exports/post_training/post_training_manifest.json` | 无；只写 manifest，不训练模型 |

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
3. 后续如需云端同步，再在 `sync_policy.py` 外接明确的上传/下载流程。
