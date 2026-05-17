from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class RewardWeights:
    turn_success: float = 1.0
    tool_success: float = 0.4
    tool_failure: float = -0.5
    error: float = -1.0
    latency_penalty_per_second: float = -0.03
    memory_used: float = 0.1

    @classmethod
    def from_config(cls, config: Dict[str, float] | None) -> "RewardWeights":
        config = config or {}
        return cls(
            turn_success=float(config.get("turn_success", 1.0)),
            tool_success=float(config.get("tool_success", 0.4)),
            tool_failure=float(config.get("tool_failure", -0.5)),
            error=float(config.get("error", -1.0)),
            latency_penalty_per_second=float(config.get("latency_penalty_per_second", -0.03)),
            memory_used=float(config.get("memory_used", 0.1)),
        )
