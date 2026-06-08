import json

from moss.agent.controller import AgentController
from moss.utils.jsonx import load_jsonl


class ReActToolLLM:
    def __init__(self):
        self.calls = 0
        self.last_user_text = ""

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.calls += 1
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
        self.calls += 1
        self.last_user_text = user_text
        return "笔记已记录。"


class ReActDirectLLM:
    def __init__(self):
        self.last_user_text = ""

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "direct_answer",
          "intent_type": "chat",
          "risk_level": "low",
          "tool_name": null,
          "tool_args": {},
          "clarification_question": null,
          "reason": "普通聊天"
        }
        """

    def chat(self, user_text, history=None, policy_arm="default"):
        self.last_user_text = user_text
        return "你好。"


class ReActWeatherLLM(ReActDirectLLM):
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
                    "id": "call_weather",
                    "type": "function",
                    "function": {
                        "name": "weather",
                        "arguments": json.dumps({"query": "北京天气"}, ensure_ascii=False),
                    },
                }
            ],
        }


def test_react_runtime_executes_tool_and_writes_logs(tmp_path):
    llm = ReActToolLLM()
    controller = AgentController(
        project_root=tmp_path,
        config=_config(runtime="react"),
        llm=llm,
    )

    result = controller.handle_turn("帮我记一下明天买电池", session_id="s1", turn_id=1)

    assert result.tool_result is not None
    assert result.tool_result.success is False
    assert result.tool_result.error_type == "confirmation_required"
    assert "请回复“确认”" in result.reply
    assert not (tmp_path / "data/memory/notes.jsonl").exists()

    confirmed = controller.handle_turn("确认", session_id="s1", turn_id=2)

    assert confirmed.reply == "笔记已记录。"
    assert confirmed.tool_result is not None
    assert confirmed.tool_result.success is True
    assert (tmp_path / "data/memory/notes.jsonl").exists()
    turns = load_jsonl(tmp_path / "data/logs/events/turns.jsonl")
    assert turns[0]["session_id"] == "s1"


def test_react_runtime_direct_answer_uses_react_trace(tmp_path):
    llm = ReActDirectLLM()
    controller = AgentController(
        project_root=tmp_path,
        config=_config(runtime="react"),
        llm=llm,
    )

    result = controller.handle_turn("你好", session_id="s1", turn_id=1)

    assert result.reply == "你好。"
    assert result.tool_result is None
    assert "Reason: 普通聊天" in llm.last_user_text
    assert "Act: direct_answer" in llm.last_user_text


def test_react_tool_minimal_reroutes_to_clarify_without_tool(tmp_path):
    llm = ReActWeatherLLM()
    controller = AgentController(
        project_root=tmp_path,
        config=_tool_minimal_config(),
        llm=llm,
    )

    result = controller.handle_turn("北京天气", session_id="s1", turn_id=1)

    assert result.decision.decision_type == "clarify"
    assert result.tool_result is None
    assert "需要调用外部或感知工具" in result.reply
    assert not (tmp_path / "data/logs/events/tools.jsonl").exists()
    assert llm.last_user_text == ""

    confirmed = controller.handle_turn("确认", session_id="s1", turn_id=2)

    assert confirmed.tool_result is not None
    assert confirmed.tool_result.tool_name == "weather"
    assert confirmed.tool_result.success is True


def _config(runtime: str):
    return {
        "dev": {"runtime": {"max_turns": 2}},
        "agent": {
            "agent": {"runtime": runtime},
            "react": {"max_tool_steps": 1},
            "planner": {"provider": "llm", "fallback": "none"},
            "memory": {"enabled": False},
            "style": {"response_length": "balanced", "proactive_level": "low"},
            "tools": {"note": {"path": "data/memory/notes.jsonl"}},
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
            "rewards": {"enabled": True},
            "bandit": {"enabled": False},
            "policies": {},
        },
    }


def _tool_minimal_config():
    config = _config(runtime="react")
    config["rewards"] = {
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
    }
    return config
