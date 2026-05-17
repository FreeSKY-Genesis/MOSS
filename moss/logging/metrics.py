from __future__ import annotations

from typing import Any, Dict, Iterable


def summarize_turns(events: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    items = list(events)
    total = len(items)
    errors = sum(1 for item in items if item.get("error_type"))
    tool_calls = sum(1 for item in items if item.get("tool_name"))

    return {
        "total_turns": total,
        "error_turns": errors,
        "tool_call_turns": tool_calls,
    }
