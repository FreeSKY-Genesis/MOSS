import json

import pytest

from moss.agent.llm_planner import LLMPlanner, PlannerSafetyError, parse_plan_decision
from moss.agent.tools.base import Tool
from moss.agent.tools.registry import ToolRegistry


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply
        self.messages = None
        self.temperature = None
        self.max_tokens = None

    def chat(self, user_text, history=None):
        return self.reply

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.messages = messages
        self.temperature = temperature
        self.max_tokens = max_tokens
        return self.reply


class EchoTool(Tool):
    name: str = "echo"
    description: str = "测试工具。"
    json_args_schema: dict = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def _execute(self, **kwargs):
        return kwargs


class ToolCallingLLM:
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
                    "id": "call_echo",
                    "type": "function",
                    "function": {
                        "name": "echo",
                        "arguments": "{\"text\":\"hi\"}",
                    },
                }
            ],
        }


def test_parse_plan_decision_accepts_json_object():
    decision = parse_plan_decision(
        json.dumps(
            {
                "decision_type": "tool_call",
                "intent_type": "test",
                "risk_level": "low",
                "tool_name": "echo",
                "tool_args": {"text": "hi"},
                "reason": "测试",
            }
        )
    )

    assert decision.decision_type == "tool_call"
    assert decision.tool_name == "echo"
    assert decision.tool_args == {"text": "hi"}


def test_parse_plan_decision_extracts_fenced_json():
    decision = parse_plan_decision(
        """
        ```json
        {
          "decision_type": "direct_answer",
          "intent_type": "chat",
          "risk_level": "low",
          "tool_name": null,
          "tool_args": {},
          "reason": "普通聊天"
        }
        ```
        """
    )

    assert decision.decision_type == "direct_answer"


def test_llm_planner_uses_structured_llm_decision():
    llm = FakeLLM(
        json.dumps(
            {
                "decision_type": "tool_call",
                "intent_type": "test",
                "risk_level": "low",
                "tool_name": "echo",
                "tool_args": {"text": "hi"},
                "reason": "用户需要测试工具",
            }
        )
    )
    planner = LLMPlanner(
        llm=llm,
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "temperature": 0.0, "max_tokens": 256}}},
    )

    decision = planner.plan("echo hi")

    assert decision.decision_type == "tool_call"
    assert decision.tool_name == "echo"
    assert llm.messages[0]["role"] == "system"
    assert llm.temperature == 0.0
    assert llm.max_tokens == 256
    assert planner.chain.input_schema.__name__ == "PlanChainInput"


def test_llm_planner_uses_native_tool_calling_when_available():
    planner = LLMPlanner(
        llm=ToolCallingLLM(),
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "temperature": 0.0, "max_tokens": 256}}},
    )

    decision = planner.plan("echo hi")

    assert decision.decision_type == "tool_call"
    assert decision.tool_name == "echo"
    assert decision.tool_args == {"text": "hi"}
    assert decision.reason == "tool_calling_planner:echo"


def test_llm_planner_keeps_rolling_summary_when_compacting_history():
    llm = FakeLLM(
        json.dumps(
            {
                "decision_type": "direct_answer",
                "intent_type": "chat",
                "risk_level": "low",
                "tool_name": None,
                "tool_args": {},
                "reason": "普通聊天",
            }
        )
    )
    planner = LLMPlanner(
        llm=llm,
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "temperature": 0.0, "max_tokens": 256}}},
    )
    history = [
        {
            "role": "system",
            "content": "以下是当前会话早期内容的滚动摘要，仅用于理解上下文。\n用户在做 MOSS。",
        }
    ]
    history.extend(
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"消息 {index}"}
        for index in range(10)
    )

    planner.plan("继续", history=history)

    human_content = llm.messages[1]["content"]
    assert "用户在做 MOSS" in human_content
    assert "消息 0" not in human_content
    assert "消息 9" in human_content


def test_llm_planner_treats_non_json_non_tool_response_as_direct_answer():
    planner = LLMPlanner(
        llm=FakeLLM("not json"),
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "fallback": "none"}}},
    )

    decision = planner.plan("记一下 明天买电池")

    assert decision.decision_type == "direct_answer"
    assert decision.tool_name is None
    assert decision.reason == "tool_calling_planner:no_tool_call"


def test_llm_planner_rejects_unknown_tool_without_fallback():
    planner = LLMPlanner(
        llm=FakeLLM(
            json.dumps(
                {
                    "decision_type": "tool_call",
                    "intent_type": "test",
                    "risk_level": "low",
                    "tool_name": "missing",
                    "tool_args": {},
                    "reason": "测试",
                }
            )
        ),
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "fallback": "none"}}},
    )

    with pytest.raises(PlannerSafetyError, match="未注册工具"):
        planner.plan("call missing")


def test_llm_planner_rejects_unknown_tool_from_json_response():
    planner = LLMPlanner(
        llm=FakeLLM(
            json.dumps(
                {
                    "decision_type": "tool_call",
                    "intent_type": "test",
                    "risk_level": "low",
                    "tool_name": "missing",
                    "tool_args": {},
                    "reason": "测试",
                }
            )
        ),
        registry=ToolRegistry([EchoTool()]),
        config={"agent": {"planner": {"provider": "llm", "fallback": "none"}}},
    )

    with pytest.raises(PlannerSafetyError, match="未注册工具"):
        planner.plan("call missing")
