from __future__ import annotations

from typing import Dict, Iterable


class SimpleSummarizer:
    def summarize_messages(self, messages: Iterable[Dict[str, str]], max_chars: int = 500) -> str:
        parts: list[str] = []

        for message in messages:
            role = message.get("role", "unknown")
            content = message.get("content", "").strip()
            if content:
                parts.append(f"{role}: {content}")

        summary = " | ".join(parts)

        if len(summary) <= max_chars:
            return summary

        return summary[: max_chars - 3] + "..."
