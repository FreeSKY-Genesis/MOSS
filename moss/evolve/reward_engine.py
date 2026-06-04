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
    explicit_feedback: str = "none"
    style_arm: str = "balanced"
    memory_arm: str = "use_all"
    vision_arm: str = "planner_only"
    model_arm: str = "default"
    tool_arm: str = "planner"
    vision_needed: bool = False
    tool_used: bool = False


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

        feedback_component = self._explicit_feedback_component(reward_input.explicit_feedback)
        if feedback_component is not None:
            key, value = feedback_component
            components[key] = value

        if reward_input.vision_arm == "no_vision" and reward_input.vision_needed:
            components["vision_skipped"] = self.weights.vision_skipped
        elif reward_input.vision_arm in {"prefer_vision", "force_vision_once"} and not reward_input.vision_needed:
            components["unnecessary_vision"] = self.weights.unnecessary_vision
        elif reward_input.success and reward_input.vision_needed and reward_input.vision_arm != "no_vision":
            components["vision_success"] = self.weights.vision_success

        if reward_input.success and reward_input.model_arm == "fast":
            components["model_fast_success"] = self.weights.model_fast_success
        elif reward_input.success and reward_input.model_arm == "strong":
            components["model_strong_success"] = self.weights.model_strong_success

        if reward_input.success and reward_input.tool_used and reward_input.tool_arm in {
            "tool_safe",
            "tool_fast",
            "tool_minimal",
        }:
            components["tool_policy_success"] = self.weights.tool_policy_success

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

    def _explicit_feedback_component(self, feedback: str) -> tuple[str, float] | None:
        normalized = feedback.strip().lower()
        if normalized == "positive":
            return "explicit_positive", self.weights.explicit_positive
        if normalized == "negative":
            return "explicit_negative", self.weights.explicit_negative
        if normalized == "too_long":
            return "explicit_too_long", self.weights.explicit_too_long
        if normalized == "need_detail":
            return "explicit_need_detail", self.weights.explicit_need_detail
        return None
