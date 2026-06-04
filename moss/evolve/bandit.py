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
    propensity: float = 1.0
    algorithm: str = "epsilon_greedy"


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
    def from_config(
        cls,
        project_root: Path,
        config: Dict[str, Any],
        policy_name: str = "style",
    ) -> "EpsilonGreedyBandit":
        bandit_cfg = _policy_config(config, policy_name)
        arms = list(bandit_cfg.get("arms", ["brief", "balanced", "detailed"]))
        default_arm = str(bandit_cfg.get("default_arm", arms[0] if arms else "balanced"))
        policy_path = resolve_project_path(
            project_root,
            bandit_cfg.get("policy_path", "data/memory/policies/style_bandit.json"),
        )
        return cls(
            store=PolicyStore(policy_path, arms=arms, default_arm=default_arm),
            epsilon=float(bandit_cfg.get("epsilon", 0.1)),
            min_count_before_explore=int(bandit_cfg.get("min_count_before_explore", 2)),
        )

    def select(
        self,
        risk_level: str = "low",
        context_key: str | None = None,
        allow_explore: bool = True,
    ) -> BanditDecision:
        state = self.store.load(context_key=context_key)

        if risk_level == "high":
            return self._decision(self.store.default_arm, "high_risk_default", state, propensity=1.0)

        cold_arm = self._first_cold_arm(state)
        if allow_explore and cold_arm is not None:
            return self._decision(cold_arm, "cold_start", state, propensity=1.0)

        if not allow_explore and not any(arm.count > 0 for arm in state.values()):
            return self._decision(self.store.default_arm, "cold_start_default", state, propensity=1.0)

        arm_count = max(len(state), 1)
        if allow_explore and self.rng.random() < self.epsilon:
            selected = self.rng.choice(list(state.keys()))
            best_arm = max(state.values(), key=lambda arm: arm.value).name
            propensity = self._epsilon_greedy_propensity(selected, best_arm, arm_count)
            return self._decision(selected, "epsilon_explore", state, propensity=propensity)

        best_arm = max(state.values(), key=lambda arm: arm.value).name
        propensity = self._epsilon_greedy_propensity(best_arm, best_arm, arm_count) if allow_explore else 1.0
        return self._decision(best_arm, "best_value", state, propensity=propensity)

    def update(
        self,
        arm_name: str,
        reward: float,
        context_key: str | None = None,
    ) -> None:
        state = self.store.load(context_key=context_key)

        if arm_name not in state:
            return

        state[arm_name].update(reward)
        self.store.save(state, context_key=context_key)

    def _first_cold_arm(self, state: Dict[str, PolicyArm]) -> str | None:
        for arm in state.values():
            if arm.count < self.min_count_before_explore:
                return arm.name
        return None

    @staticmethod
    def _decision(
        arm: str,
        reason: str,
        state: Dict[str, PolicyArm],
        propensity: float,
    ) -> BanditDecision:
        return BanditDecision(
            arm=arm,
            reason=reason,
            values={name: policy_arm.value for name, policy_arm in state.items()},
            propensity=round(propensity, 6),
        )

    def _epsilon_greedy_propensity(self, selected_arm: str, best_arm: str, arm_count: int) -> float:
        explore_probability = self.epsilon / arm_count
        if selected_arm == best_arm:
            return (1.0 - self.epsilon) + explore_probability
        return explore_probability


def _policy_config(config: Dict[str, Any], policy_name: str) -> Dict[str, Any]:
    rewards_cfg = config.get("rewards", {})
    policies_cfg = rewards_cfg.get("policies", {})

    if policy_name in policies_cfg:
        merged = dict(rewards_cfg.get("bandit", {}))
        merged.update(policies_cfg.get(policy_name, {}))
        return merged

    return rewards_cfg.get("bandit", {})
