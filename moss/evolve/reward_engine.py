from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict

from moss.evolve.reward_rules import RewardWeights


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class RewardInput:
    session_id: str
    turn_id: int
    success: bool
    latency_ms: int = 0
    tool_success: bool | None = None
    error_type: str | None = None
    memory_used: bool = False


@dataclass(frozen=True)
class RewardResult:
    session_id: str
    turn_id: int
    total: float
    components: Dict[str, float]
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RewardEngine:
    def __init__(self, weights: RewardWeights | None = None):
        self.weights = weights or RewardWeights()

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "RewardEngine":
        rewards_cfg = config.get("rewards", {}).get("rewards", {})
        return cls(weights=RewardWeights.from_config(rewards_cfg.get("weights", {})))

    def score(self, reward_input: RewardInput) -> RewardResult:
        components: Dict[str, float] = {}

        if reward_input.success:
            components["turn_success"] = self.weights.turn_success
        else:
            components["error"] = self.weights.error

        if reward_input.tool_success is True:
            components["tool_success"] = self.weights.tool_success
        elif reward_input.tool_success is False:
            components["tool_failure"] = self.weights.tool_failure

        if reward_input.memory_used:
            components["memory_used"] = self.weights.memory_used

        if reward_input.latency_ms > 0:
            seconds = reward_input.latency_ms / 1000
            components["latency_penalty"] = seconds * self.weights.latency_penalty_per_second

        total = round(sum(components.values()), 6)

        return RewardResult(
            session_id=reward_input.session_id,
            turn_id=reward_input.turn_id,
            total=total,
            components=components,
        )
