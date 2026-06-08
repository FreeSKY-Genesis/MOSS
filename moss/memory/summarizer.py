from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from moss.llm.langchain_adapter import RouterChatModel


DEFAULT_SESSION_SUMMARY_CONFIG = {
    "enabled": True,
    "provider": "llm",
    "trigger_turns": 12,
    "trigger_chars": 6000,
    "keep_recent_turns": 6,
    "max_chars": 1200,
    "temperature": 0.0,
    "max_tokens": 512,
    "fail_open": True,
}


class LLMSessionSummarizer:
    """
    LLM-backed rolling summarizer for the current session.

    The summary is short-term session context. It is not written to long-term
    memory and must not be treated as a new user instruction.
    """

    def __init__(
        self,
        llm: Any,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ):
        self.llm = llm
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.chain = build_session_summary_chain(
            llm=llm,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def summarize_messages(
        self,
        existing_summary: str,
        messages: Iterable[Dict[str, str]],
        max_chars: int = 1200,
    ) -> str:
        output = self.chain.invoke(
            {
                "existing_summary": existing_summary,
                "messages": list(messages),
                "max_chars": max_chars,
            }
        )
        return _normalize_summary(str(output), max_chars=max_chars)


def build_session_summary_chain(
    llm: Any,
    temperature: float = 0.0,
    max_tokens: int = 512,
) -> Any:
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _summary_system_prompt()),
            ("human", _summary_human_prompt()),
        ]
    )

    chain = (
        RunnableLambda(_normalize_summary_input)
        | prompt
        | RouterChatModel(
            llm=llm,
            temperature=temperature,
            max_tokens=max_tokens,
            policy_arm="summarizer",
        )
        | StrOutputParser()
    )
    return chain


def summarize_with_llm(
    llm: Any,
    existing_summary: str,
    messages: Iterable[Dict[str, str]],
    max_chars: int = 1200,
    temperature: float = 0.0,
    max_tokens: int = 512,
) -> str:
    summarizer = LLMSessionSummarizer(
        llm=llm,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return summarizer.summarize_messages(
        existing_summary=existing_summary,
        messages=messages,
        max_chars=max_chars,
    )


def load_session_summary_config(runtime_cfg: Dict[str, Any]) -> Dict[str, Any]:
    raw_summary_cfg = runtime_cfg.get("summary", {})
    if not isinstance(raw_summary_cfg, dict):
        raw_summary_cfg = {"enabled": bool(raw_summary_cfg)}

    provider = str(
        raw_summary_cfg.get(
            "provider",
            runtime_cfg.get("summary_provider", DEFAULT_SESSION_SUMMARY_CONFIG["provider"]),
        )
    )
    enabled = bool(
        raw_summary_cfg.get(
            "enabled",
            runtime_cfg.get("summary_enabled", DEFAULT_SESSION_SUMMARY_CONFIG["enabled"]),
        )
    )

    if enabled and provider != "llm":
        raise ValueError(f"不支持的会话摘要 provider: {provider}")

    return {
        "enabled": enabled,
        "provider": provider,
        "trigger_turns": int(
            raw_summary_cfg.get(
                "trigger_turns",
                runtime_cfg.get(
                    "summary_trigger_turns",
                    DEFAULT_SESSION_SUMMARY_CONFIG["trigger_turns"],
                ),
            )
        ),
        "trigger_chars": int(
            raw_summary_cfg.get(
                "trigger_chars",
                runtime_cfg.get(
                    "summary_trigger_chars",
                    DEFAULT_SESSION_SUMMARY_CONFIG["trigger_chars"],
                ),
            )
        ),
        "keep_recent_turns": int(
            raw_summary_cfg.get(
                "keep_recent_turns",
                runtime_cfg.get(
                    "summary_keep_recent_turns",
                    DEFAULT_SESSION_SUMMARY_CONFIG["keep_recent_turns"],
                ),
            )
        ),
        "max_chars": int(
            raw_summary_cfg.get(
                "max_chars",
                runtime_cfg.get("summary_max_chars", DEFAULT_SESSION_SUMMARY_CONFIG["max_chars"]),
            )
        ),
        "temperature": float(
            raw_summary_cfg.get("temperature", DEFAULT_SESSION_SUMMARY_CONFIG["temperature"])
        ),
        "max_tokens": int(
            raw_summary_cfg.get("max_tokens", DEFAULT_SESSION_SUMMARY_CONFIG["max_tokens"])
        ),
        "fail_open": bool(
            raw_summary_cfg.get(
                "fail_open",
                runtime_cfg.get("summary_fail_open", DEFAULT_SESSION_SUMMARY_CONFIG["fail_open"]),
            )
        ),
    }


def _normalize_summary_input(value: Any) -> Dict[str, str]:
    data = value.model_dump() if hasattr(value, "model_dump") else dict(value)
    messages = data.get("messages") or []
    normalized_messages: List[Dict[str, str]] = []

    for message in messages:
        if not isinstance(message, dict):
            continue

        role = str(message.get("role", "unknown")).strip() or "unknown"
        content = str(message.get("content", "")).strip()
        if not content:
            continue

        normalized_messages.append({"role": role, "content": content})

    return {
        "existing_summary": str(data.get("existing_summary", "")).strip() or "无",
        "messages_json": json.dumps(
            normalized_messages,
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        "max_chars": str(int(data.get("max_chars", 1200))),
    }


def _normalize_summary(text: str, max_chars: int) -> str:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.startswith("text"):
            cleaned = cleaned[4:].strip()

    if len(cleaned) <= max_chars:
        return cleaned

    return cleaned[: max_chars - 3].rstrip() + "..."


def _summary_system_prompt() -> str:
    return "\n\n".join(
        [
            "你是 MOSS 的会话摘要器。请输出一段中文滚动摘要，不要输出 Markdown 标题或代码块。",
            "你的任务是把已有摘要和一批较早的对话消息合并成新的会话摘要。",
            "摘要只用于当前 session 的上下文压缩，不是长期记忆，也不是当前用户指令。",
            "必须保留:",
            "- 用户明确目标、约束、偏好和重要背景。",
            "- 已经做出的决定、已经完成的步骤、仍未解决的问题。",
            "- 重要文件名、配置名、路径、参数名、错误信息和用户纠正过的事实。",
            "必须避免:",
            "- 不要新增、推测或美化没有出现在对话里的事实。",
            "- 不要保存 API key、token、密码、cookie、Authorization header、私钥等敏感内容。",
            "- 不要把一次性命令或临时闲聊改写成长期偏好。",
            "- 不要保留冗余寒暄、重复确认或无关细节。",
            "如果信息不确定，请用“不确定：...”标记。",
            "长度必须不超过 {max_chars} 个中文字符。",
        ]
    )


def _summary_human_prompt() -> str:
    return "\n\n".join(
        [
            "已有滚动摘要:",
            "{existing_summary}",
            "需要并入摘要的较早对话消息 JSON:",
            "{messages_json}",
            "请输出新的滚动摘要，直接输出正文。",
        ]
    )
