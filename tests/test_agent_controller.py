from moss.agent.controller import AgentController
from moss.utils.jsonx import load_jsonl


class FakeLLM:
    def __init__(self):
        self.policy_arms = []

    def chat(self, user_text, history=None):
        return "fake reply"

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return "not json"


class PolicyAwareFakeLLM(FakeLLM):
    def chat(self, user_text, history=None, policy_arm="default"):
        self.policy_arms.append(policy_arm)
        return "fake reply"


def test_agent_controller_respects_disabled_vision(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "legacy"},
                "memory": {"enabled": False},
                "planner": {"provider": "hybrid"},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=FakeLLM(),
    )

    result = controller.handle_turn("帮我看看这个")

    assert result.reply == "视觉功能当前未启用，无法打开摄像头。"
    assert result.decision.decision_type == "vision_call"


def test_agent_controller_writes_turn_reward_and_policy(tmp_path):
    llm = PolicyAwareFakeLLM()
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "legacy"},
                "planner": {"provider": "hybrid"},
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
                "explore_policy_order": ["style", "memory", "model"],
                "policies": {
                    "style": {
                        "enabled": True,
                        "contextual": True,
                        "policy_path": "data/memory/policies/style_bandit.json",
                        "epsilon": 0.0,
                        "min_count_before_explore": 1,
                        "default_arm": "balanced",
                        "arms": ["brief", "balanced"],
                    },
                    "memory": {
                        "enabled": True,
                        "contextual": True,
                        "policy_path": "data/memory/policies/memory_bandit.json",
                        "epsilon": 0.0,
                        "min_count_before_explore": 1,
                        "default_arm": "use_all",
                        "arms": ["no_memory", "use_all"],
                    },
                    "model": {
                        "enabled": True,
                        "contextual": True,
                        "policy_path": "data/memory/policies/model_bandit.json",
                        "epsilon": 0.0,
                        "min_count_before_explore": 1,
                        "default_arm": "default",
                        "arms": ["default", "fast"],
                    },
                },
            },
        },
        llm=llm,
    )

    result = controller.handle_turn("你好", session_id="s1", turn_id=1)

    assert result.reply == "fake reply"
    assert result.reward_result is not None
    assert (tmp_path / "data/logs/events/turns.jsonl").exists()
    assert (tmp_path / "data/logs/rewards/rewards.jsonl").exists()
    assert (tmp_path / "data/memory/policies/style_bandit.json").exists()
    assert (tmp_path / "data/memory/policies/memory_bandit.json").exists()
    assert (tmp_path / "data/memory/policies/model_bandit.json").exists()
    assert llm.policy_arms == ["default"]
    turns = load_jsonl(tmp_path / "data/logs/events/turns.jsonl")
    assert turns[0]["session_id"] == "s1"
    assert turns[0]["style_arm"] == "brief"
    assert turns[0]["memory_arm"] == "use_all"
    assert turns[0]["model_arm"] == "default"
    assert "style" in turns[0]["policy_decisions"]


class UnknownToolLLM:
    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "tool_call",
          "intent_type": "unknown",
          "risk_level": "low",
          "tool_name": "missing_tool",
          "tool_args": {},
          "clarification_question": null,
          "reason": "测试未知工具"
        }
        """

    def chat(self, user_text, history=None):
        return "不应调用普通回复。"


def test_agent_controller_legacy_converts_planner_error_to_clarify(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "legacy"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {"enabled": False},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=UnknownToolLLM(),
    )

    result = controller.handle_turn("调用一个不存在的工具")

    assert result.decision.decision_type == "clarify"
    assert result.decision.reason.startswith("planner_error:")
    assert result.reply == "我需要再确认一下你的需求。"
