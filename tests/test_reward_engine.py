from moss.evolve.reward_engine import RewardEngine, RewardInput
from moss.evolve.reward_rules import RewardWeights


def test_reward_engine_scores_successful_tool_turn():
    engine = RewardEngine(
        RewardWeights(
            turn_success=1.0,
            tool_success=0.5,
            latency_penalty_per_second=-0.1,
            memory_used=0.2,
        )
    )

    result = engine.score(
        RewardInput(
            session_id="s1",
            turn_id=1,
            success=True,
            latency_ms=1000,
            tool_success=True,
            memory_used=True,
        )
    )

    assert result.components["turn_success"] == 1.0
    assert result.components["tool_success"] == 0.5
    assert result.components["memory_used"] == 0.2
    assert result.components["latency_penalty"] == -0.1
    assert result.total == 1.6


def test_reward_engine_scores_explicit_feedback_and_policy_components():
    engine = RewardEngine()

    positive = engine.score(
        RewardInput(
            session_id="s1",
            turn_id=2,
            success=True,
            explicit_feedback="positive",
            model_arm="fast",
        )
    )
    negative = engine.score(
        RewardInput(
            session_id="s1",
            turn_id=3,
            success=True,
            explicit_feedback="negative",
            vision_arm="prefer_vision",
            vision_needed=False,
        )
    )
    skipped = engine.score(
        RewardInput(
            session_id="s1",
            turn_id=4,
            success=True,
            vision_arm="no_vision",
            vision_needed=True,
        )
    )

    assert positive.components["explicit_positive"] > 0
    assert positive.components["model_fast_success"] > 0
    assert negative.components["explicit_negative"] < 0
    assert negative.components["unnecessary_vision"] < 0
    assert skipped.components["vision_skipped"] < 0
