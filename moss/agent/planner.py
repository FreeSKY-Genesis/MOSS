from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(frozen=True)
class PlanDecision:
    decision_type: str
    intent_type: str
    risk_level: str = "low"
    tool_name: str | None = None
    tool_args: Dict[str, Any] = field(default_factory=dict)
    clarification_question: str | None = None
    reason: str = ""

    @property
    def needs_tool(self) -> bool:
        return self.decision_type in {"tool_call", "vision_call"} and self.tool_name is not None
