# Agent 工具目录

`moss/agent/tools/` 保存 Agent 可调用的具体工具。当前已经实现第一批低风险工具的本地可复现版本。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `base.py` | Tool 协议，定义 name/description/run | 简单实现 |
| `registry.py` | 工具注册和查找 | 可用 |
| `system_status.py` | 系统状态工具 | 可用 |
| `note.py` | 本地 JSONL 笔记工具 | 可用 |
| `reminder.py` | 本地提醒草稿工具 | 可用，不做系统通知 |
| `camera_describe.py` | 摄像头描述工具 | 可用，真实摄像头/VLM 需配置 |
| `weather.py` | 天气工具 | provider 未配置时返回 `not_configured` |
| `web_search.py` | 搜索工具 | provider 未配置时返回 `not_configured` |

## 工具结果建议

工具不应只返回字符串，建议统一返回：

```text
success
data
error_type
error_message
latency_ms
metadata
```

## 当前边界

- `note` 和 `reminder` 会写入 `data/memory/*.jsonl`。
- `camera_describe` 通过 `moss/vision` 抓图、预处理并调用 VLM。
- `weather` 和 `web_search` 当前不请求网络，避免没有 provider 时返回假结果。
- 高风险工具仍不在第一批范围内。

## 验收标准

- 工具有稳定 name。
- 输入输出可测试。
- 失败有结构化错误。
- 超时可控。
- 是否有副作用被明确标记。
