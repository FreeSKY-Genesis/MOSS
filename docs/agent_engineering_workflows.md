# Agent 工程化能力说明

本文档集中说明最近补齐的 Agent/RL/工具/记忆/音频工程化能力。它不是新设计稿，而是对当前代码已经具备能力的使用说明和验收边界。

## 当前范围

已实现：

- RL 策略动作接入真实 Agent 运行路径，不只写日志。
- `legacy`、`langgraph`、`react` 三种运行时都支持副作用工具 pending confirmation。
- `ToolExecutor` 支持确认拦截、结构化错误和非副作用工具主线程等待超时。
- `weather` / `web_search` 已有可配置 provider，默认不请求网络。
- JSONL 记忆支持覆盖和删除，并保留敏感信息过滤。
- VAD 自动录音不再重复保存触发 chunk，`pre_roll_ms=0` 时也不会丢失首个语音 chunk，并有无硬件回归测试。

仍需验收：

- 真实语音长链路下的确认交互体验。
- 真实 VLM、真实 weather/search provider 的网络稳定性和结果质量。
- 策略收益是否优于默认策略，需要真实用户日志积累后评估。
- pending confirmation 目前只保存在进程内存中，重启后不会恢复。

明确不做：

- 不在 Mac 主链路或 Orange Pi 端训练大模型。
- 不做 PPO/GRPO 主流程。
- 不新增部署或边缘健康检查假实现。

## RL 策略接入点

当前策略由 `moss/evolve/policy_manager.py` 选择，由 `moss/agent/controller.py` 应用，并在 turn finalize 阶段用 `RewardEngine` 更新。

| 策略 | 动作 | 实际影响 |
| --- | --- | --- |
| `style` | `brief` / `balanced` / `detailed` | 重建 `StylePolicy`，进入 LLM 回复提示词。 |
| `proactive` | `low` / `medium` / `high` | 控制是否主动补充下一步建议，进入 LLM 回复提示词。 |
| `memory` | `no_memory` / `use_preferences` / `use_facts` / `use_all` | 控制本轮读取哪些长期记忆。 |
| `vision` | `planner_only` / `ask_before_vision` / `no_vision` / `prefer_vision` | 对视觉调用做执行前护栏或提升。 |
| `model` | `default` / `fast` / `strong` | 作为 `policy_arm` 传给 `LLMRouter.chat()`。 |
| `tool` | `planner` / `tool_safe` / `tool_fast` / `tool_minimal` / `ask_first` | 控制外部/感知工具是否先追问，或让低风险工具进入确认；被改写成澄清后本轮不会执行工具，用户确认后可用原 `PlanDecision` 继续执行。 |
| `clarify` | `planner` / `ask_when_uncertain` / `direct_when_low_risk` | 控制低风险澄清请求是否直接回答，或未知回答是否追问。 |

单轮只允许 `explore_policy_order` 中第一个启用策略探索，其它策略使用默认或当前最优动作。高风险任务不探索。

## 副作用工具确认流

`note` 和 `reminder` 会写本地 JSONL，因此默认：

```text
has_side_effects = true
requires_confirmation = true
```

执行流程：

```text
用户请求
  -> Planner 输出 tool_call
  -> ToolExecutor 返回 confirmation_required
  -> AgentController 保存 pending confirmation
  -> 用户回复“确认”
  -> 使用同一个 PlanDecision confirmed=True 执行工具
  -> 记录 ToolResult、turn 日志、reward
```

取消流程：

```text
用户回复“取消”
  -> pending confirmation 被删除
  -> 不执行工具，不写文件
```

超时流程：

```text
超过 agent.confirmation_ttl_seconds
  -> pending confirmation 失效
  -> 用户必须重新提出操作
```

默认配置：

```yaml
agent:
  confirmation_ttl_seconds: 120
```

确认等待轮只写 turn/tool 事件日志，不写 reward，也不更新 Bandit/RL policy；真正工具成功或失败会在用户确认后的下一轮计算。取消和超时回复也不会使用原 pending policy 更新策略。

## 外部工具 provider

默认配置不访问网络：

```yaml
tools:
  weather:
    provider: "disabled"
    timeout_sec: 10
  web_search:
    provider: "disabled"
    timeout_sec: 10
```

### 天气工具

支持：

- `disabled`：返回 `not_configured`，不请求网络。
- `wttr_in`：使用 wttr.in JSON 接口，不需要 API key。
- `http_json`：通用 HTTP JSON provider，适配私有或第三方天气服务。

示例：

```yaml
tools:
  weather:
    provider: "wttr_in"
    timeout_sec: 10
    base_url: "https://wttr.in"
    format: "j1"
    language: "zh"
```

通用 HTTP JSON 示例：

```yaml
tools:
  weather:
    provider: "http_json"
    base_url: "https://weather.example.com/query"
    query_param: "q"
    api_key_env: "MOSS_WEATHER_API_KEY"
    api_key_header: "Authorization"
    api_key_prefix: "Bearer "
    params:
      units: "metric"
```

### 搜索工具

支持：

- `disabled`：返回 `not_configured`，不请求网络。
- `brave`：Brave Search API，默认读取 `BRAVE_SEARCH_API_KEY`。
- `http_json`：通用 HTTP JSON provider，优先解析 `results` 或 `items`。

Brave 示例：

```yaml
tools:
  web_search:
    provider: "brave"
    timeout_sec: 10
    count: 5
    search_lang: "zh-hans"
```

通用 HTTP JSON 示例：

```yaml
tools:
  web_search:
    provider: "http_json"
    base_url: "https://search.example.com/api"
    query_param: "query"
    api_key_env: "MOSS_SEARCH_API_KEY"
    api_key_header: "Authorization"
    api_key_prefix: "Bearer "
```

单元测试通过 fake response 验证 provider 行为，不依赖真实网络或 API key。

## 记忆覆盖和删除

`JsonlMemoryStore` 现在支持：

| 接口 | 作用 |
| --- | --- |
| `append(item)` | 追加新记忆。 |
| `list_items(kind=None)` | 读取全部或指定类型记忆。 |
| `search(query, kinds, limit)` | 按 lexical score 检索。 |
| `update(item_id, ...)` | 覆盖内容、置信度、元数据和来源。 |
| `delete(item_id)` | 按 ID 删除。 |
| `replace_all(items)` | 原子重写 JSONL。 |

类型边界：

- `LongMemory.update_fact()` / `LongMemory.forget()` 只操作 `fact`。
- `PreferenceMemory.update()` / `PreferenceMemory.forget()` 只操作 `preference`。
- 类型不匹配时返回 `None` 或 `False`，不会误改另一类记忆。

安全边界：

- `MemoryItem.create()` 和 `JsonlMemoryStore.update()` 都会做敏感信息过滤。
- 包含 API key、token、password、密钥、令牌等内容会被拒绝写入。

## 工具超时和错误

`ToolExecutor` 统一返回 `ToolResult`：

```text
success
tool_name
result
error_type
error_message
latency_ms
safe_to_retry
metadata
```

重要错误：

| error_type | 含义 |
| --- | --- |
| `confirmation_required` | 工具需要用户确认，未执行。 |
| `timeout` | 非副作用工具超过 `timeout_sec`，主链路可继续。 |
| `tool_not_found` | Planner 选择了未注册工具。 |
| `tool_error` | LangGraph ToolNode 返回工具错误。 |
| Python 异常名 | 工具或执行器抛出未分类异常。 |

`timeout_sec` 从工具元数据读取。网络工具必须配置 timeout。当前 executor 对非副作用工具使用主线程等待超时，超时结果会带上 `metadata.timeout_scope=main_thread_wait` 和 `metadata.cancellation=best_effort`；副作用工具确认后以前台方式执行，要求工具自身保持快速、本地或内置网络 timeout，避免“主链路已返回 timeout 但后台仍在写入”的副作用歧义。

## VAD 录音边界

已修复：

- `record_until_silence()` 检测到开始说话时，当前 chunk 已在 pre-roll buffer 中，不再额外 append 一次。
- 当 `vad.pre_roll_ms=0` 时，当前触发 chunk 会作为起始音频写入，不会录出缺开头的音频。

测试：

- `tests/test_audio_recorder.py` 使用 fake `InputStream` 和 fake `sf.write`，验证写出的音频只包含一次触发 chunk。
- 同一测试文件覆盖 `pre_roll_ms=0` 的边界。
- 测试不打开真实麦克风。

仍需真机调参：

- `vad.threshold`
- `vad.chunk_ms`
- `vad.min_speech_ms`
- `vad.silence_ms`
- `vad.pre_roll_ms`

## 测试入口

推荐最小检查：

```bash
python3 -m pytest -q tests/test_agent_policies.py
python3 -m pytest -q tests/test_tool_executor.py
python3 -m pytest -q tests/test_external_tools.py
python3 -m pytest -q tests/test_memory.py
python3 -m pytest -q tests/test_audio_recorder.py
```

全量检查：

```bash
python3 -m pytest -q
```

编译检查可使用仓库外 pycache，避免 macOS 用户缓存权限影响：

```bash
PYTHONPYCACHEPREFIX=/private/tmp/moss_pycache python3 -m compileall -q moss
```

## 验收标准

这批能力完成的最低标准：

- 副作用工具第一次请求不写文件，确认后才写文件。
- 取消 pending confirmation 后不写文件。
- pending confirmation 等待轮不写 reward、不更新 policy；确认执行轮才更新。
- `tool_minimal` 将外部/感知工具改成澄清时，三种运行时第一轮都不执行工具，用户确认后继续执行原工具。
- 工具超时返回结构化 `timeout`。
- `weather` / `web_search` disabled 时不请求网络。
- fake provider 能解析结构化结果。
- 记忆可覆盖、可删除，敏感内容仍被拒绝。
- VAD 触发 chunk 不重复。
- 文档中的状态不把真实网络、真实 VLM、真实长语音链路写成已稳定。
