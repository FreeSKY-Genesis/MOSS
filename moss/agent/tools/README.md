# Agent 工具目录

`moss/agent/tools/` 保存 Agent 可调用的具体工具。当前已经实现第一批本地可复现工具，并补齐了可配置外部查询工具。默认配置不请求网络，避免缺少 API key 或网络时让主链路不可用。

## 文件说明

| 文件 | 职责 | 状态 |
| --- | --- | --- |
| `base.py` | 工具协议，定义 name/description/run/timeout/确认元数据 | 可用 |
| `registry.py` | 工具注册和查找 | 可用 |
| `system_status.py` | 系统状态工具 | 可用 |
| `note.py` | 本地 JSONL 笔记工具 | 可用，执行前确认 |
| `reminder.py` | 本地提醒草稿工具 | 可用，执行前确认，不做系统通知 |
| `camera_describe.py` | 摄像头描述工具 | 可用，真实摄像头/VLM 需配置 |
| `weather.py` | 天气工具 | 支持 `disabled` / `wttr_in` / `http_json` |
| `web_search.py` | 搜索工具 | 支持 `disabled` / `brave` / `http_json` |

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

- `note` 和 `reminder` 会写入 `data/memory/*.jsonl`，必须用户确认后执行。
- `camera_describe` 通过 `moss/vision` 抓图、预处理并调用 VLM。
- `weather` 和 `web_search` 默认不请求网络；启用 provider 后必须配置 timeout，缺少 key 时返回 `not_configured`。
- 副作用工具确认后以前台方式执行，不走 executor 的后台等待超时；工具自身必须快速完成或内置 timeout。
- 高风险工具仍不在第一批范围内。

## 外部工具配置

`configs/agent.yaml` 中的默认配置：

```yaml
tools:
  weather:
    provider: "disabled"
    timeout_sec: 10
  web_search:
    provider: "disabled"
    timeout_sec: 10
```

天气工具可选：

- `provider: "wttr_in"`：使用 wttr.in JSON 接口，不需要 API key。
- `provider: "http_json"`：通用 HTTP JSON provider，使用 `base_url`、`query_param`、`params`、`api_key_env`、`api_key_header`、`api_key_prefix` 拼接请求。

搜索工具可选：

- `provider: "brave"`：使用 Brave Search API，默认读取环境变量 `BRAVE_SEARCH_API_KEY`，请求头使用 `X-Subscription-Token`。
- `provider: "http_json"`：通用 HTTP JSON provider，返回中优先解析 `results` 或 `items`。

单元测试通过 fake response 覆盖 provider 行为，不调用真实网络。

## 验收标准

- 工具有稳定 name。
- 输入输出可测试。
- 失败有结构化错误。
- 超时可控。
- 是否有副作用被明确标记。
- 有副作用工具默认 `requires_confirmation: true`。
- 有副作用工具不能依赖后台线程取消来保证不写入。
