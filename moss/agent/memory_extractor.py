from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Optional

from moss.agent.chains import build_memory_extract_chain, invoke_llm_chain


@dataclass(frozen=True)
class MemoryWriteDecision:
    should_write: bool
    kind: Optional[str] = None
    content: str = ""
    reason: str = ""


class LLMMemoryExtractor:
    """
    用 LLM 判断当前用户输入是否应该写入长期事实或偏好记忆。

    只抽取用户明确表达的长期事实/偏好；敏感信息过滤仍由 memory schema 执行。
    """

    def __init__(self, llm: Any, config: Dict[str, Any] | None = None):
        self.llm = llm
        self.config = config or {}
        extractor_cfg = self.config.get("agent", {}).get("memory", {}).get("extractor", {})
        self.chain = build_memory_extract_chain(
            llm=self.llm,
            temperature=float(extractor_cfg.get("temperature", 0.0)),
            max_tokens=int(extractor_cfg.get("max_tokens", 256)),
        )

    def extract(
        self,
        user_text: str,
        history: list[dict[str, str]] | None = None,
        allow_tool_turn: bool = False,
    ) -> MemoryWriteDecision:
        memory_cfg = self.config.get("agent", {}).get("memory", {})
        extractor_cfg = memory_cfg.get("extractor", {})
        provider = str(extractor_cfg.get("provider", "llm"))
        write_on_tool_turn = bool(extractor_cfg.get("write_on_tool_turn", False))

        if allow_tool_turn and not write_on_tool_turn:
            return MemoryWriteDecision(False, None, "", "skip_tool_turn")

        if provider == "rule":
            return rule_memory_extract(user_text)

        try:
            output = invoke_llm_chain(
                self.chain,
                {
                    "user_text": user_text,
                    "history": history or [],
                },
            )
            data = output.model_dump() if hasattr(output, "model_dump") else dict(output)
            return _normalize_memory_decision(data)
        except Exception as exc:
            if str(extractor_cfg.get("fallback", "rule")) == "rule":
                fallback = rule_memory_extract(user_text)
                if fallback.should_write:
                    return MemoryWriteDecision(
                        should_write=True,
                        kind=fallback.kind,
                        content=fallback.content,
                        reason=f"llm_memory_failed:{type(exc).__name__}; fallback:{fallback.reason}",
                    )
                return fallback
            raise


def parse_memory_write_decision(text: str) -> MemoryWriteDecision:
    data = _loads_json_object(text)
    return _normalize_memory_decision(data)


def _normalize_memory_decision(data: dict[str, Any]) -> MemoryWriteDecision:
    should_write = _coerce_bool(data.get("should_write", False))
    kind = _optional_str(data.get("kind"))
    content = str(data.get("content", "")).strip()

    if kind not in {"fact", "preference", None}:
        raise ValueError(f"不支持的 memory kind: {kind}")

    if should_write and (kind is None or not content):
        raise ValueError("记忆写入决策缺少 kind 或 content")

    return MemoryWriteDecision(
        should_write=should_write,
        kind=kind,
        content=content,
        reason=str(data.get("reason", "")).strip(),
    )


def rule_memory_extract(user_text: str) -> MemoryWriteDecision:
    stripped = user_text.strip()

    fact_prefixes = ("记住", "请记住", "以后记得")
    preference_prefixes = ("我喜欢", "我不喜欢", "以后回答", "以后你")

    for prefix in fact_prefixes:
        if stripped.startswith(prefix):
            content = stripped[len(prefix):].strip(" ：:，,。")
            if content:
                return MemoryWriteDecision(True, "fact", content, "rule_fact_prefix")

    if any(stripped.startswith(prefix) for prefix in preference_prefixes):
        return MemoryWriteDecision(True, "preference", stripped, "rule_preference_prefix")

    return MemoryWriteDecision(False, None, "", "rule_no_memory")


def _loads_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end < start:
            raise
        data = json.loads(cleaned[start : end + 1])

    if not isinstance(data, dict):
        raise ValueError("Memory JSON 顶层必须是 object")

    return data


def _optional_str(value: Any) -> Optional[str]:
    if value is None:
        return None

    text = str(value).strip()
    if not text or text.lower() == "null":
        return None

    return text


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0", "", "null"}:
            return False

    return bool(value)
