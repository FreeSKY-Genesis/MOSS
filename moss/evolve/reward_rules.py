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
    explicit_positive: float = 1.5
    explicit_negative: float = -1.5
    explicit_too_long: float = -0.7
    explicit_need_detail: float = -0.4
    unnecessary_vision: float = -0.5
    vision_success: float = 0.1
    vision_skipped: float = -0.4
    model_fast_success: float = 0.1
    model_strong_success: float = 0.05
    tool_policy_success: float = 0.1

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
            explicit_positive=float(config.get("explicit_positive", 1.5)),
            explicit_negative=float(config.get("explicit_negative", -1.5)),
            explicit_too_long=float(config.get("explicit_too_long", -0.7)),
            explicit_need_detail=float(config.get("explicit_need_detail", -0.4)),
            unnecessary_vision=float(config.get("unnecessary_vision", -0.5)),
            vision_success=float(config.get("vision_success", 0.1)),
            vision_skipped=float(config.get("vision_skipped", -0.4)),
            model_fast_success=float(config.get("model_fast_success", 0.1)),
            model_strong_success=float(config.get("model_strong_success", 0.05)),
            tool_policy_success=float(config.get("tool_policy_success", 0.1)),
        )
