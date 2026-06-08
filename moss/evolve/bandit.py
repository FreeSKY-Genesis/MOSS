from __future__ import annotations

import math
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
        algorithm: str = "epsilon_greedy",
        temperature: float = 0.2,
        ucb_confidence: float = 1.4,
        rng: random.Random | None = None,
    ):
        self.store = store
        self.epsilon = epsilon
        self.min_count_before_explore = min_count_before_explore
        self.algorithm = algorithm
        self.temperature = max(temperature, 1e-6)
        self.ucb_confidence = ucb_confidence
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
            algorithm=str(bandit_cfg.get("algorithm", "epsilon_greedy")),
            temperature=float(bandit_cfg.get("temperature", 0.2)),
            ucb_confidence=float(bandit_cfg.get("ucb_confidence", 1.4)),
        )

    def select(
        self,
        risk_level: str = "low",
        context_key: str | None = None,
        allow_explore: bool = True,
    ) -> BanditDecision:
        state = self.store.load(context_key=context_key)

        if risk_level == "high":
            return self._decision(
                self.store.default_arm,
                "high_risk_default",
                state,
                propensity=1.0,
            )

        cold_arm = self._first_cold_arm(state)
        if allow_explore and cold_arm is not None:
            return self._decision(cold_arm, "cold_start", state, propensity=1.0)

        if not allow_explore and not any(arm.count > 0 for arm in state.values()):
            return self._decision(self.store.default_arm, "cold_start_default", state, propensity=1.0)

        if self.algorithm == "ucb1":
            return self._select_ucb1(state, allow_explore=allow_explore)

        if self.algorithm == "softmax":
            return self._select_softmax(state, allow_explore=allow_explore)

        if self.algorithm == "thompson":
            return self._select_thompson(state, allow_explore=allow_explore)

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

    def _select_ucb1(
        self,
        state: Dict[str, PolicyArm],
        allow_explore: bool,
    ) -> BanditDecision:
        if not allow_explore:
            selected = max(state.values(), key=lambda arm: arm.value).name
            return self._decision(
                selected,
                "best_value",
                state,
                propensity=1.0,
                algorithm="ucb1",
            )

        total_count = max(sum(arm.count for arm in state.values()), 1)
        scores = {
            name: arm.value
            + self.ucb_confidence * math.sqrt(math.log(total_count + 1) / max(arm.count, 1))
            for name, arm in state.items()
        }
        selected = max(scores, key=scores.get)
        return self._decision(
            selected,
            "ucb1",
            state,
            propensity=1.0,
            algorithm="ucb1",
        )

    def _select_softmax(
        self,
        state: Dict[str, PolicyArm],
        allow_explore: bool,
    ) -> BanditDecision:
        if not allow_explore:
            selected = max(state.values(), key=lambda arm: arm.value).name
            return self._decision(
                selected,
                "best_value",
                state,
                propensity=1.0,
                algorithm="softmax",
            )

        probabilities = self._softmax_probabilities(
            {name: arm.value for name, arm in state.items()}
        )
        selected = self._weighted_choice(probabilities)
        return self._decision(
            selected,
            "softmax_sample",
            state,
            propensity=probabilities[selected],
            algorithm="softmax",
        )

    def _select_thompson(
        self,
        state: Dict[str, PolicyArm],
        allow_explore: bool,
    ) -> BanditDecision:
        if not allow_explore:
            selected = max(state.values(), key=lambda arm: arm.value).name
            return self._decision(
                selected,
                "best_value",
                state,
                propensity=1.0,
                algorithm="thompson",
            )

        samples = {
            name: self.rng.gauss(arm.value, 1.0 / math.sqrt(max(arm.count, 1)))
            for name, arm in state.items()
        }
        selected = max(samples, key=samples.get)
        return self._decision(
            selected,
            "thompson_sample",
            state,
            propensity=1.0,
            algorithm="thompson",
        )

    @staticmethod
    def _decision(
        arm: str,
        reason: str,
        state: Dict[str, PolicyArm],
        propensity: float,
        algorithm: str = "epsilon_greedy",
    ) -> BanditDecision:
        return BanditDecision(
            arm=arm,
            reason=reason,
            values={name: policy_arm.value for name, policy_arm in state.items()},
            propensity=round(propensity, 6),
            algorithm=algorithm,
        )

    def _epsilon_greedy_propensity(self, selected_arm: str, best_arm: str, arm_count: int) -> float:
        explore_probability = self.epsilon / arm_count
        if selected_arm == best_arm:
            return (1.0 - self.epsilon) + explore_probability
        return explore_probability

    def _softmax_probabilities(self, values: Dict[str, float]) -> Dict[str, float]:
        max_value = max(values.values()) if values else 0.0
        exp_values = {
            name: math.exp((value - max_value) / self.temperature)
            for name, value in values.items()
        }
        total = sum(exp_values.values()) or 1.0
        return {name: value / total for name, value in exp_values.items()}

    def _weighted_choice(self, probabilities: Dict[str, float]) -> str:
        threshold = self.rng.random()
        cumulative = 0.0
        last = next(iter(probabilities))
        for name, probability in probabilities.items():
            cumulative += probability
            last = name
            if threshold <= cumulative:
                return name
        return last


def _policy_config(config: Dict[str, Any], policy_name: str) -> Dict[str, Any]:
    rewards_cfg = config.get("rewards", {})
    policies_cfg = rewards_cfg.get("policies", {})

    if policy_name in policies_cfg:
        merged = dict(rewards_cfg.get("bandit", {}))
        merged.update(policies_cfg.get(policy_name, {}))
        return merged

    return rewards_cfg.get("bandit", {})
