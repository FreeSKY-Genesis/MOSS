import random

from moss.evolve.bandit import EpsilonGreedyBandit
from moss.evolve.policy_manager import RLPolicyManager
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
    assert decision.propensity == 1.0

    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.2)

    decision = bandit.select()
    assert decision.arm == "brief"
    assert decision.reason == "best_value"
    assert decision.algorithm == "epsilon_greedy"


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


def test_policy_store_keeps_context_values_separate(tmp_path):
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

    bandit.update("brief", 1.0, context_key="chat|low")
    bandit.update("balanced", 0.2, context_key="qa|low")

    assert store.load(context_key="chat|low")["brief"].value == 1.0
    assert store.load(context_key="chat|low")["balanced"].value == 0.0
    assert store.load(context_key="qa|low")["balanced"].value == 0.2


def test_policy_manager_allows_only_first_policy_to_explore(tmp_path):
    manager = RLPolicyManager(
        project_root=tmp_path,
        config={
            "rewards": {
                "explore_policy_order": ["style", "memory"],
                "policies": {
                    "style": {
                        "enabled": True,
                        "policy_path": "style.json",
                        "arms": ["brief", "balanced"],
                        "default_arm": "balanced",
                        "epsilon": 1.0,
                        "min_count_before_explore": 1,
                    },
                    "memory": {
                        "enabled": True,
                        "policy_path": "memory.json",
                        "arms": ["no_memory", "use_all"],
                        "default_arm": "use_all",
                        "epsilon": 1.0,
                        "min_count_before_explore": 1,
                    },
                },
            }
        },
    )

    decisions = manager.select_for_turn(
        intent_type="chat",
        risk_level="low",
        vision_needed=False,
        history_len=0,
    )

    assert decisions.decisions["style"].explored is True
    assert decisions.decisions["memory"].explored is False
    assert decisions.decisions["style"].propensity == 1.0
    assert decisions.decisions["memory"].propensity == 1.0


def test_bandit_records_epsilon_greedy_propensity(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        epsilon=0.2,
        min_count_before_explore=0,
        rng=random.Random(2),
    )
    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.0)

    decision = bandit.select()

    assert decision.arm == "brief"
    assert decision.reason == "best_value"
    assert decision.propensity == 0.9


def test_bandit_records_exploration_propensity(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        epsilon=1.0,
        min_count_before_explore=0,
        rng=random.Random(1),
    )
    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.0)

    decision = bandit.select()

    assert decision.reason == "epsilon_explore"
    assert decision.propensity == 0.5


def test_bandit_supports_ucb1(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        algorithm="ucb1",
        min_count_before_explore=0,
    )
    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.2)

    decision = bandit.select()

    assert decision.algorithm == "ucb1"
    assert decision.reason == "ucb1"


def test_bandit_supports_softmax(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        algorithm="softmax",
        temperature=0.5,
        min_count_before_explore=0,
        rng=random.Random(1),
    )
    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.0)

    decision = bandit.select()

    assert decision.algorithm == "softmax"
    assert decision.reason == "softmax_sample"
    assert 0 < decision.propensity <= 1


def test_bandit_supports_thompson(tmp_path):
    store = PolicyStore(
        tmp_path / "policy.json",
        arms=["brief", "balanced"],
        default_arm="balanced",
    )
    bandit = EpsilonGreedyBandit(
        store=store,
        algorithm="thompson",
        min_count_before_explore=0,
        rng=random.Random(1),
    )
    bandit.update("brief", 1.0)
    bandit.update("balanced", 0.0)

    decision = bandit.select()

    assert decision.algorithm == "thompson"
    assert decision.reason == "thompson_sample"
