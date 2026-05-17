from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from moss.evolve.policy_store import PolicyArm, PolicyStore
from moss.utils.config import resolve_project_path


@dataclass(frozen=True)
class BanditDecision:
    arm: str
    reason: str
    values: Dict[str, float]


class EpsilonGreedyBandit:
    def __init__(
        self,
        store: PolicyStore,
        epsilon: float = 0.1,
        min_count_before_explore: int = 2,
        rng: random.Random | None = None,
    ):
        self.store = store
        self.epsilon = epsilon
        self.min_count_before_explore = min_count_before_explore
        self.rng = rng or random.Random()

    @classmethod
    def from_config(cls, project_root: Path, config: Dict[str, Any]) -> "EpsilonGreedyBandit":
        bandit_cfg = config.get("rewards", {}).get("bandit", {})
        arms = list(bandit_cfg.get("arms", ["brief", "balanced", "detailed"]))
        default_arm = str(bandit_cfg.get("default_arm", "balanced"))
        policy_path = resolve_project_path(
            project_root,
            bandit_cfg.get("policy_path", "data/memory/policies/style_bandit.json"),
        )
        return cls(
            store=PolicyStore(policy_path, arms=arms, default_arm=default_arm),
            epsilon=float(bandit_cfg.get("epsilon", 0.1)),
            min_count_before_explore=int(bandit_cfg.get("min_count_before_explore", 2)),
        )

    def select(self, risk_level: str = "low") -> BanditDecision:
        state = self.store.load()

        if risk_level == "high":
            return self._decision(self.store.default_arm, "high_risk_default", state)

        cold_arm = self._first_cold_arm(state)
        if cold_arm is not None:
            return self._decision(cold_arm, "cold_start", state)

        if self.rng.random() < self.epsilon:
            return self._decision(self.rng.choice(list(state.keys())), "epsilon_explore", state)

        best_arm = max(state.values(), key=lambda arm: arm.value).name
        return self._decision(best_arm, "best_value", state)

    def update(self, arm_name: str, reward: float) -> None:
        state = self.store.load()

        if arm_name not in state:
            return

        state[arm_name].update(reward)
        self.store.save(state)

    def _first_cold_arm(self, state: Dict[str, PolicyArm]) -> str | None:
        for arm in state.values():
            if arm.count < self.min_count_before_explore:
                return arm.name
        return None

    @staticmethod
    def _decision(arm: str, reason: str, state: Dict[str, PolicyArm]) -> BanditDecision:
        return BanditDecision(
            arm=arm,
            reason=reason,
            values={name: policy_arm.value for name, policy_arm in state.items()},
        )
