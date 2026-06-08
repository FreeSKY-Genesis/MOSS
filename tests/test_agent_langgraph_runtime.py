import importlib.util
import json

import pytest

from moss.agent.controller import AgentController
from moss.utils.jsonx import load_jsonl


def require_langgraph():
    if importlib.util.find_spec("langgraph") is None:
        pytest.skip("langgraph 未安装，跳过 LangGraph runtime 集成测试")


class ToolPlanningLLM:
    def __init__(self):
        self.calls = 0

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return self.chat("\n\n".join(message["content"] for message in messages))

    def chat(self, user_text, history=None):
        self.calls += 1
        if self.calls == 1:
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
        return "笔记已记录。"


class ConfirmToolPlanningLLM:
    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "tool_call",
          "intent_type": "reminder",
          "risk_level": "medium",
          "tool_name": "reminder",
          "tool_args": {"text": "明天买电池"},
          "clarification_question": null,
          "reason": "用户请求创建提醒"
        }
        """

    def chat(self, user_text, history=None):
        return "需要确认后才能执行。"


class HighRiskToolPlanningLLM:
    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "tool_call",
          "intent_type": "note",
          "risk_level": "high",
          "tool_name": "note",
          "tool_args": {"content": "高风险内容"},
          "clarification_question": null,
          "reason": "模型判断为高风险"
        }
        """

    def chat(self, user_text, history=None):
        return "需要确认后才能执行。"


class DirectAnswerMemoryLLM:
    def __init__(self):
        self.calls = 0

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.calls += 1
        if self.calls == 1:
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
        return """
        {
          "should_write": true,
          "kind": "preference",
          "content": "用户喜欢简短回答。",
          "reason": "用户明确表达偏好"
        }
        """

    def chat(self, user_text, history=None):
        return "好的。"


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


class WeatherToolCallingLLM:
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

    def chat(self, user_text, history=None, policy_arm="default"):
        return "天气查询完成。"


def test_langgraph_uses_llm_planner_for_tool_call(tmp_path):
    require_langgraph()

    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {"enabled": False},
                "style": {"response_length": "balanced", "proactive_level": "low"},
                "tools": {"note": {"path": "data/memory/notes.jsonl"}},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=ToolPlanningLLM(),
    )

    result = controller.handle_turn("帮我记一下明天买电池")

    assert result.decision.reason == "用户要求记录内容"
    assert result.tool_result is not None
    assert result.tool_result.success is False
    assert result.tool_result.error_type == "confirmation_required"
    assert "请回复“确认”" in result.reply
    assert not (tmp_path / "data/memory/notes.jsonl").exists()

    confirmed = controller.handle_turn("确认")

    assert confirmed.tool_result is not None
    assert confirmed.tool_result.success is True
    assert confirmed.tool_result.metadata["executor"] == "langgraph.prebuilt.ToolNode"
    assert (tmp_path / "data/memory/notes.jsonl").exists()
    assert controller.llm.calls == 2


def test_langgraph_requires_confirmation_for_confirmed_tool(tmp_path):
    require_langgraph()

    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {"enabled": False},
                "tools": {"reminder": {"path": "data/memory/reminders.jsonl"}},
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=ConfirmToolPlanningLLM(),
    )
    controller.registry.get("reminder").requires_confirmation = True

    result = controller.handle_turn("提醒我明天买电池")

    assert result.tool_result is not None
    assert result.tool_result.success is False
    assert result.tool_result.error_type == "confirmation_required"
    assert not (tmp_path / "data/memory/reminders.jsonl").exists()

    confirmed = controller.handle_turn("确认")

    assert confirmed.tool_result is not None
    assert confirmed.tool_result.success is True
    assert (tmp_path / "data/memory/reminders.jsonl").exists()


def test_langgraph_requires_confirmation_for_high_risk_tool(tmp_path):
    require_langgraph()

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
        llm=HighRiskToolPlanningLLM(),
    )

    result = controller.handle_turn("记录高风险内容")

    assert result.tool_result is not None
    assert result.tool_result.success is False
    assert result.tool_result.error_type == "confirmation_required"
    assert not (tmp_path / "data/memory/notes.jsonl").exists()


def test_langgraph_writes_memory_on_direct_answer_turn(tmp_path):
    require_langgraph()

    llm = DirectAnswerMemoryLLM()
    controller = AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "planner": {"provider": "llm", "fallback": "none"},
                "memory": {
                    "enabled": True,
                    "path": "data/memory/memory.jsonl",
                    "extractor": {"provider": "llm", "fallback": "none"},
                },
            },
            "vision": {"vision": {"enabled": False}},
        },
        llm=llm,
    )

    result = controller.handle_turn("以后回答短一点")

    assert result.reply == "好的。"
    assert llm.calls == 2
    items = load_jsonl(tmp_path / "data/memory/memory.jsonl")
    assert items[0]["kind"] == "preference"
    assert items[0]["content"] == "用户喜欢简短回答。"


def test_langgraph_converts_planner_error_to_clarify(tmp_path):
    require_langgraph()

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


def test_langgraph_tool_minimal_reroutes_to_clarify_without_tool(tmp_path):
    require_langgraph()

    controller = AgentController(
        project_root=tmp_path,
        config=_tool_minimal_config(),
        llm=WeatherToolCallingLLM(),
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


def _tool_minimal_config():
    return {
        "dev": {"runtime": {"max_turns": 2}},
        "agent": {
            "agent": {"runtime": "langgraph"},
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
