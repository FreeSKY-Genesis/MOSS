from moss.agent.controller import AgentController
from moss.utils.jsonx import load_jsonl


class FakeLLM:
    def chat(self, user_text, history=None):
        return "fake reply"


def test_agent_controller_respects_disabled_vision(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {"memory": {"enabled": False}},
            "vision": {"vision": {"enabled": False}},
        },
        llm=FakeLLM(),
    )

    result = controller.handle_turn("帮我看看这个")

    assert result.reply == "视觉功能当前未启用，无法打开摄像头。"
    assert result.decision.decision_type == "vision_call"


def test_agent_controller_writes_turn_reward_and_policy(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "memory": {"enabled": False},
                "style": {"response_length": "balanced", "proactive_level": "low"},
            },
            "vision": {"vision": {"enabled": False}},
            "logging": {
                "logging": {
                    "enabled": True,
                    "schema_version": "1.0",
                    "turn_log_path": "data/logs/events/turns.jsonl",
                    "tool_log_path": "data/logs/events/tools.jsonl",
                    "reward_log_path": "data/logs/rewards/rewards.jsonl",
                    "redact_text": True,
                    "max_text_chars": 500,
                }
            },
            "rewards": {
                "rewards": {
                    "enabled": True,
                    "weights": {"turn_success": 1.0},
                },
                "bandit": {
                    "enabled": True,
                    "policy_path": "data/memory/policies/style_bandit.json",
                    "epsilon": 0.0,
                    "min_count_before_explore": 1,
                    "default_arm": "balanced",
                    "arms": ["brief", "balanced"],
                },
            },
        },
        llm=FakeLLM(),
    )

    result = controller.handle_turn("你好", session_id="s1", turn_id=1)

    assert result.reply == "fake reply"
    assert result.reward_result is not None
    assert (tmp_path / "data/logs/events/turns.jsonl").exists()
    assert (tmp_path / "data/logs/rewards/rewards.jsonl").exists()
    assert (tmp_path / "data/memory/policies/style_bandit.json").exists()
    turns = load_jsonl(tmp_path / "data/logs/events/turns.jsonl")
    assert turns[0]["session_id"] == "s1"
