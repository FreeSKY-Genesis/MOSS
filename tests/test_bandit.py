import random

from moss.evolve.bandit import EpsilonGreedyBandit
from moss.evolve.policy_store import PolicyStore


def test_bandit_uses_cold_start_then_updates_policy(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        epsilon=0.0,
        min_count_before_explore=1,
        rng=random.Random(1),
    )

    decision = bandit.select()
    assert decision.arm == "brief"
    assert decision.reason == "cold_start"

    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.2)

    decision = bandit.select()
    assert decision.arm == "brief"
    assert decision.reason == "best_value"


def test_bandit_uses_default_for_high_risk(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(store=store)

    decision = bandit.select(risk_level="high")

    assert decision.arm == "balanced"
    assert decision.reason == "high_risk_default"
