import json

from moss.agent.controller import AgentController
from moss.utils.jsonx import load_jsonl


class FakeLLM:
    def __init__(self):
        self.policy_arms = []

    def chat(self, user_text, history=None):
        return "fake reply"

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return "not json"


class ToolCallLLM(FakeLLM):
    def __init__(self, tool_name, args):
        super().__init__()
        self.tool_name = tool_name
        self.args = args

    def chat_messages_response(
        self,
        messages,
        temperature=None,
        max_tokens=None,
        policy_arm="default",
        tools=None,
        tool_choice=None,
    ):
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{self.tool_name}",
                    "type": "function",
                    "function": {
                        "name": self.tool_name,
                        "arguments": json.dumps(self.args, ensure_ascii=False),
                    },
                }
            ],
        }


class PolicyAwareFakeLLM(FakeLLM):
    def chat(self, user_text, history=None, policy_arm="default"):
        self.policy_arms.append(policy_arm)
        return "fake reply"


class SummaryAwareFakeLLM(FakeLLM):
    def __init__(self):
        self.summary_calls = 0

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        if messages and "会话摘要器" in messages[0]["content"]:
            self.summary_calls += 1
            return "用户前面一直在测试滚动摘要。"
        return """
        {
          "decision_type": "direct_answer",
          "intent_type": "chat",
          "risk_level": "low",
          "tool_name": null,
          "tool_args": {},
          "reason": "普通聊天"
        }
        """


def test_agent_controller_respects_disabled_vision(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {"agent": {"runtime": "langgraph"}, "memory": {"enabled": False}},
            "vision": {"vision": {"enabled": False}},
        },
        llm=ToolCallLLM("camera_describe", {"prompt": "帮我看看这个"}),
    )

    result = controller.handle_turn("帮我看看这个")

    assert result.reply == "视觉功能当前未启用，无法打开摄像头。"
    assert result.decision.decision_type == "vision_call"


def test_agent_controller_summarizes_short_memory_after_threshold(tmp_path):
    llm = SummaryAwareFakeLLM()
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {
                "runtime": {
                    "max_turns": 4,
                    "summary": {
                        "enabled": True,
                        "trigger_turns": 3,
                        "keep_recent_turns": 1,
                        "max_chars": 200,
                    },
                }
            },
            "agent": {
                "agent": {"runtime": "langgraph"},
                "memory": {"enabled": False},
                "planner": {"provider": "llm", "fallback": "none"},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=llm,
    )

    for index in range(3):
        controller.handle_turn(f"你好 {index}", session_id="s1", turn_id=index + 1)

    assert llm.summary_calls == 1
    assert controller.short_memory.summary == "用户前面一直在测试滚动摘要。"
    assert controller.short_memory.messages == [
        {"role": "user", "content": "你好 2"},
        {"role": "assistant", "content": "fake reply"},
    ]
    assert "滚动摘要" in controller.short_memory.history_messages()[0]["content"]


def test_agent_controller_writes_turn_reward_and_policy(tmp_path):
    llm = PolicyAwareFakeLLM()
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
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
    assert llm.policy_arms == ["responder"]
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


def test_agent_controller_converts_planner_error_to_clarify(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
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


class ConfirmLLM:
    def __init__(self):
        self.replies = []

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "tool_call",
          "intent_type": "note",
          "risk_level": "medium",
          "tool_name": "note",
          "tool_args": {"content": "明天买电池"},
          "clarification_question": null,
          "reason": "用户要求记录内容"
        }
        """

    def chat(self, user_text, history=None, policy_arm="default"):
        self.replies.append(user_text)
        return "笔记已记录。"


def test_agent_controller_pending_confirmation_executes_after_confirm(tmp_path):
    llm = ConfirmLLM()
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {"enabled": False},
                "tools": {"note": {"path": "data/memory/notes.jsonl"}},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=llm,
    )

    result = controller.handle_turn("帮我记一下明天买电池", session_id="s1", turn_id=1)

    assert result.tool_result is not None
    assert result.tool_result.error_type == "confirmation_required"
    assert "请回复“确认”" in result.reply
    assert not (tmp_path / "data/memory/notes.jsonl").exists()

    confirmed = controller.handle_turn("确认", session_id="s1", turn_id=2)

    assert confirmed.tool_result is not None
    assert confirmed.tool_result.success is True
    assert confirmed.reply == "笔记已记录。"
    assert (tmp_path / "data/memory/notes.jsonl").exists()


def test_agent_controller_pending_confirmation_can_cancel(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {"enabled": False},
                "tools": {"note": {"path": "data/memory/notes.jsonl"}},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=ConfirmLLM(),
    )

    controller.handle_turn("帮我记一下明天买电池", session_id="s1", turn_id=1)
    result = controller.handle_turn("取消", session_id="s1", turn_id=2)

    assert result.reply == "已取消上一个待确认操作，不会执行。"
    assert result.tool_result is None
    assert not (tmp_path / "data/memory/notes.jsonl").exists()


def test_agent_controller_tool_minimal_reroutes_to_clarify_without_tool(tmp_path):
    controller = AgentController(
        project_root=tmp_path,
        config=_tool_minimal_config(runtime="langgraph"),
        llm=ToolCallLLM("weather", {"query": "北京天气"}),
    )

    result = controller.handle_turn("北京天气", session_id="s1", turn_id=1)

    assert result.decision.decision_type == "clarify"
    assert result.tool_result is None
    assert "需要调用外部或感知工具" in result.reply
    assert not (tmp_path / "data/logs/events/tools.jsonl").exists()

    confirmed = controller.handle_turn("确认", session_id="s1", turn_id=2)

    assert confirmed.tool_result is not None
    assert confirmed.tool_result.tool_name == "weather"
    assert confirmed.tool_result.success is True


def test_pending_confirmation_wait_turn_does_not_update_reward_or_policy(tmp_path):
    llm = ConfirmLLM()
    controller = AgentController(
        project_root=tmp_path,
        config=_confirmation_reward_config(),
        llm=llm,
    )

    waiting = controller.handle_turn("帮我记一下明天买电池", session_id="s1", turn_id=1)

    assert waiting.reward_result is None
    assert waiting.tool_result is not None
    assert waiting.tool_result.error_type == "confirmation_required"
    assert not (tmp_path / "data/logs/rewards/rewards.jsonl").exists()
    assert not (tmp_path / "data/memory/policies/tool_bandit.json").exists()
    turns = load_jsonl(tmp_path / "data/logs/events/turns.jsonl")
    assert turns[0]["error_type"] == "awaiting_confirmation"
    assert turns[0]["tool_success"] is None

    confirmed = controller.handle_turn("确认", session_id="s1", turn_id=2)

    assert confirmed.reward_result is not None
    rewards = load_jsonl(tmp_path / "data/logs/rewards/rewards.jsonl")
    assert len(rewards) == 1
    assert rewards[0]["turn_id"] == 2
    assert (tmp_path / "data/memory/policies/tool_bandit.json").exists()


def _tool_minimal_config(runtime: str):
    return {
        "dev": {"runtime": {"max_turns": 2}},
        "agent": {
            "agent": {"runtime": runtime},
            "planner": {"provider": "llm", "fallback": "none"},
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
            "rewards": {"enabled": False},
            "bandit": {"enabled": False},
            "explore_policy_order": ["tool"],
            "policies": {
                "tool": {
                    "enabled": True,
                    "contextual": True,
                    "policy_path": "data/memory/policies/tool_bandit.json",
                    "epsilon": 0.0,
                    "min_count_before_explore": 1,
                    "default_arm": "tool_minimal",
                    "arms": ["tool_minimal"],
                },
            },
        },
    }


def _confirmation_reward_config():
    config = _tool_minimal_config(runtime="langgraph")
    config["agent"]["planner"] = {"provider": "llm", "fallback": "none"}
    config["agent"]["tools"] = {"note": {"path": "data/memory/notes.jsonl"}}
    config["rewards"]["rewards"] = {
        "enabled": True,
        "weights": {"turn_success": 1.0, "tool_success": 1.0},
    }
    config["rewards"]["policies"]["tool"] = {
        "enabled": True,
        "contextual": True,
        "policy_path": "data/memory/policies/tool_bandit.json",
        "epsilon": 0.0,
        "min_count_before_explore": 1,
        "default_arm": "planner",
        "arms": ["planner"],
    }
    return config
