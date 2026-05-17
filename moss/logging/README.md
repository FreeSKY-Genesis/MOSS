# logging 日志模块

`moss/logging/` 负责 turn 级事件日志、工具事件日志、日志读取和基础指标。当前 Mac 端已实现 JSONL 落盘，供 reward、Bandit 和未来 DPO 偏好对构建使用。

## 当前实现

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `schemas.py` | `TurnLogEvent`、`ToolLogEvent` schema | 可用 |
| `log_writer.py` | JSONL 写入、敏感字段脱敏、文本截断 | 可用 |
| `event_logger.py` | 主链路 turn/tool 事件写入 | 可用 |
| `log_reader.py` | JSONL 读取 | 可用 |
| `metrics.py` | turn 数、错误数、工具调用数统计 | 可用 |

## 写入位置

来自 `configs/logging.yaml`：

- `data/logs/events/turns.jsonl`
- `data/logs/events/tools.jsonl`
- `data/logs/rewards/rewards.jsonl`

日志写失败默认只打印警告，不打断语音主链路。

## 安全边界

- 不记录 API key。
- 对敏感字段做 `[REDACTED]`。
- 文本字段按 `max_text_chars` 截断。
- 不保存原始音频或图片内容，只保存必要元数据。
