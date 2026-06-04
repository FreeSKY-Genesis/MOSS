from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict

from moss.evolve.bandit import BanditDecision, EpsilonGreedyBandit


@dataclass(frozen=True)
class PolicyDecision:
    policy_name: str
    arm: str
    reason: str
    values: Dict[str, float]
    context_key: str
    explored: bool
    propensity: float = 1.0
    algorithm: str = "epsilon_greedy"
    enabled: bool = True


@dataclass
class PolicyTurnDecisions:
    decisions: Dict[str, PolicyDecision] = field(default_factory=dict)

    def arm(self, policy_name: str, default: str) -> str:
        decision = self.decisions.get(policy_name)
        return decision.arm if decision else default

    def to_log_dict(self) -> Dict[str, Dict[str, Any]]:
        return {
            name: {
                "arm": decision.arm,
                "reason": decision.reason,
                "context_key": decision.context_key,
                "explored": decision.explored,
                "propensity": decision.propensity,
                "algorithm": decision.algorithm,
                "enabled": decision.enabled,
                "values": decision.values,
            }
            for name, decision in self.decisions.items()
        }


class RLPolicyManager:
    def __init__(self, project_root: Path, config: Dict[str, Any]):
        self.project_root = Path(project_root)
        self.config = config
        rewards_cfg = config.get("rewards", {})
        self.global_bandit_enabled = bool(rewards_cfg.get("bandit", {}).get("enabled", False))
        self.policies_cfg = dict(rewards_cfg.get("policies", {}))
        if self.global_bandit_enabled and "style" not in self.policies_cfg:
            style_cfg = dict(rewards_cfg.get("bandit", {}))
            style_cfg["enabled"] = True
            style_cfg.setdefault("contextual", False)
            self.policies_cfg["style"] = style_cfg
        self.enabled = self.global_bandit_enabled or any(
            bool(policy_cfg.get("enabled", False))
            for policy_cfg in self.policies_cfg.values()
            if isinstance(policy_cfg, dict)
        )
        self.explore_policy_order = list(
            rewards_cfg.get(
                "explore_policy_order",
                ["style", "memory", "vision", "model", "tool", "clarify", "proactive"],
            )
        )
        self.bandits: Dict[str, EpsilonGreedyBandit] = {}

    def select_for_turn(
        self,
        intent_type: str,
        risk_level: str,
        vision_needed: bool,
        history_len: int,
    ) -> PolicyTurnDecisions:
        decisions = PolicyTurnDecisions()
        if not self.enabled:
            return decisions

        explore_policy = None if risk_level == "high" else self._first_enabled_policy()
        context_key = self._context_key(
            intent_type=intent_type,
            risk_level=risk_level,
            vision_needed=vision_needed,
            history_len=history_len,
        )

        for policy_name in self.explore_policy_order:
            policy_cfg = self._policy_cfg(policy_name)
            if not bool(policy_cfg.get("enabled", False)):
                continue

            bandit = self._bandit(policy_name)
            allow_explore = policy_name == explore_policy
            decision = bandit.select(
                risk_level=risk_level,
                context_key=context_key if bool(policy_cfg.get("contextual", True)) else None,
                allow_explore=allow_explore,
            )
            decisions.decisions[policy_name] = self._policy_decision(
                policy_name=policy_name,
                decision=decision,
                context_key=context_key,
                allow_explore=allow_explore,
            )

        return decisions

    def update(self, decisions: PolicyTurnDecisions, reward: float) -> None:
        for policy_name, decision in decisions.decisions.items():
            policy_cfg = self._policy_cfg(policy_name)
            if not bool(policy_cfg.get("enabled", False)):
                continue

            bandit = self._bandit(policy_name)
            bandit.update(
                decision.arm,
                reward,
                context_key=decision.context_key if bool(policy_cfg.get("contextual", True)) else None,
            )

    def default_arm(self, policy_name: str, fallback: str) -> str:
        policy_cfg = self._policy_cfg(policy_name)
        return str(policy_cfg.get("default_arm", fallback))

    def _first_enabled_policy(self) -> str | None:
        for policy_name in self.explore_policy_order:
            if bool(self._policy_cfg(policy_name).get("enabled", False)):
                return policy_name
        return None

    def _policy_cfg(self, policy_name: str) -> Dict[str, Any]:
        policy_cfg = self.policies_cfg.get(policy_name, {})
        if isinstance(policy_cfg, dict):
            return policy_cfg
        return {}

    def _bandit(self, policy_name: str) -> EpsilonGreedyBandit:
        if policy_name not in self.bandits:
            self.bandits[policy_name] = EpsilonGreedyBandit.from_config(
                self.project_root,
                self.config,
                policy_name=policy_name,
            )
        return self.bandits[policy_name]

    @staticmethod
    def _policy_decision(
        policy_name: str,
        decision: BanditDecision,
        context_key: str,
        allow_explore: bool,
    ) -> PolicyDecision:
        return PolicyDecision(
            policy_name=policy_name,
            arm=decision.arm,
            reason=decision.reason,
            values=decision.values,
            context_key=context_key,
            explored=allow_explore and decision.reason in {"cold_start", "epsilon_explore"},
            propensity=decision.propensity,
            algorithm=decision.algorithm,
        )

    @staticmethod
    def _context_key(
        intent_type: str,
        risk_level: str,
        vision_needed: bool,
        history_len: int,
    ) -> str:
        history_bucket = "history_many" if history_len >= 4 else "history_few"
        vision_bucket = "vision" if vision_needed else "text"
        return f"{intent_type or 'other'}|{risk_level or 'low'}|{vision_bucket}|{history_bucket}"
