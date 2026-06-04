from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class TurnLogEvent:
    schema_version: str
    session_id: str
    turn_id: int
    user_text: str
    reply_text: str
    intent_type: str
    decision_type: str
    tool_name: str | None = None
    tool_success: bool | None = None
    error_type: str | None = None
    latency_ms: int = 0
    style_arm: str = "balanced"
    memory_arm: str = "use_all"
    vision_arm: str = "planner_only"
    model_arm: str = "default"
    tool_arm: str = "planner"
    clarify_arm: str = "planner"
    proactive_arm: str = "low"
    explicit_feedback: str = "none"
    policy_decisions: Dict[str, Any] = field(default_factory=dict)
    memory_used: bool = False
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ToolLogEvent:
    schema_version: str
    session_id: str
    turn_id: int
    tool_name: str
    success: bool
    error_type: str | None = None
    latency_ms: int = 0
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
