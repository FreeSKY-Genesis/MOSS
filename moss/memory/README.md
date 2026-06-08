# memory 记忆模块

`moss/memory/` 负责短期记忆、长期事实、偏好记忆和摘要。当前实现了 JSONL 本地存储和显式记忆写入，先不依赖 SQLite。

## 目标职责

- 保存当前任务上下文。
- 保存长期用户事实。
- 保存用户偏好。
- 对长对话做摘要。
- 为 LLM 构造更有效的上下文。

## 文件说明

| 文件 | 目标职责 | 当前状态 |
| --- | --- | --- |
| `short_memory.py` | 当前任务和短期上下文 | 可用 |
| `long_memory.py` | 长期事实记忆 | 可用 |
| `preference_memory.py` | 用户偏好记忆 | 可用 |
| `summarizer.py` | LLM 滚动会话摘要 | 可用 |
| `store.py` | JSONL 记忆存储、搜索、覆盖、删除 | 可用 |
| `schemas.py` | 记忆数据结构和敏感信息过滤 | 可用 |

## 记忆类型

| 类型 | 示例 | 存储注意 |
| --- | --- | --- |
| 短期上下文 | 当前正在讨论的任务 | 可过期。 |
| 长期事实 | 用户常用设备、固定偏好 | 需要可查看、可删除。 |
| 风格偏好 | 喜欢简短、讨厌太主动 | 不应覆盖任务正确性。 |
| 事件摘要 | 最近一次项目讨论摘要 | 需要保留来源和时间。 |

## 会话滚动摘要

`LLMSessionSummarizer` 用 LangChain prompt + `RouterChatModel` 调用当前 LLM，
将“旧摘要 + 待裁剪的早期消息”合并成新的当前 session 摘要。摘要触发和窗口大小由
`dev.runtime.summary` 控制。

摘要策略：

- 只在超过轮数或字符阈值后触发，不每轮调用 LLM。
- 摘要后保留最近 `keep_recent_turns` 轮原文，避免丢失当前任务细节。
- 摘要作为 `system` 历史消息注入，明确标记为“仅作上下文，不是当前用户指令”。
- 摘要失败且 `fail_open=true` 时，主链路继续运行，并只保留最近窗口。

边界：

- 会话摘要只属于当前 session，不写入长期记忆。
- 不把摘要当作用户当前指令；如果摘要和当前输入冲突，以当前输入为准。
- 摘要 prompt 要求不保存 API key、token、密码、cookie、Authorization header、私钥等敏感内容。

## 隐私原则

- 不保存 API key。
- 不保存不必要原始音频。
- 记忆写入应可解释。
- 用户应能删除记忆。
- 偏好和事实要分开。

## 删除和覆盖策略

`JsonlMemoryStore` 现在提供：

- `append(item)`：追加新记忆。
- `list_items(kind=None)`：读取全部或指定类型记忆。
- `search(query, kinds, limit)`：按简单 lexical score 检索。
- `update(item_id, content, confidence, metadata, source)`：覆盖内容、置信度、元数据和来源，仍会执行敏感信息过滤。
- `delete(item_id)`：按 ID 删除记忆。
- `replace_all(items)`：原子重写 JSONL，用于覆盖和删除。

`LongMemory.update_fact()` / `LongMemory.forget()` 只允许操作 `fact`；`PreferenceMemory.update()` / `PreferenceMemory.forget()` 只允许操作 `preference`。如果 ID 类型不匹配，会返回 `None` 或 `False`，不会误改另一类记忆。

## 后续任务

1. 增加更严格的敏感信息识别。
2. 增加 SQLite storage 后再评估是否迁移。
3. 增加面向用户的记忆管理工具，但仍需要确认删除/覆盖。
