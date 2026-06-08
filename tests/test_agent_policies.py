from moss.agent.controller import AgentController
from moss.agent.planner import PlanDecision
from moss.evolve.policy_manager import PolicyDecision, PolicyTurnDecisions


class FakeLLM:
    def chat(self, user_text, history=None, policy_arm="default"):
        return "fake reply"

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return "not json"


def make_controller(tmp_path):
    return AgentController(
        project_root=tmp_path,
        config={
            "dev": {"runtime": {"max_turns": 2}},
            "agent": {
                "agent": {"runtime": "langgraph"},
                "memory": {"enabled": False},
                "planner": {"provider": "llm", "fallback": "none"},
                "style": {"response_length": "balanced", "proactive_level": "low"},
            },
            "vision": {"vision": {"enabled": True}},
        },
        llm=FakeLLM(),
    )


def decisions(**arms):
    result = PolicyTurnDecisions()
    for policy_name, arm in arms.items():
        result.decisions[policy_name] = PolicyDecision(
            policy_name=policy_name,
            arm=arm,
            reason="test",
            values={},
            context_key="test|low|text|history_few",
            explored=False,
        )
    return result


def test_proactive_policy_changes_style_instruction(tmp_path):
    controller = make_controller(tmp_path)

    controller._apply_policy_decisions(
        decisions(style="brief", proactive="high")
    )

    instruction = controller.style_policy.instruction()
    assert "请简短回答" in instruction
    assert "主动补充下一步建议" in instruction


def test_tool_ask_first_requires_confirmation(tmp_path):
    controller = make_controller(tmp_path)
    decision = PlanDecision(
        decision_type="tool_call",
        intent_type="system_status",
        risk_level="low",
        tool_name="system_status",
        reason="test",
    )

    updated = controller._apply_tool_policy(
        decision,
        decisions(tool="ask_first"),
    )

    assert updated.risk_level == "high"
    tool_result = controller.executor.execute(updated, confirmed=False)
    assert tool_result.error_type == "confirmation_required"


def test_tool_minimal_turns_optional_external_tool_into_clarify(tmp_path):
    controller = make_controller(tmp_path)
    decision = PlanDecision(
        decision_type="tool_call",
        intent_type="weather",
        risk_level="low",
        tool_name="weather",
        tool_args={"query": "北京天气"},
        reason="test",
    )

    updated = controller._apply_tool_policy(
        decision,
        decisions(tool="tool_minimal"),
    )

    assert updated.decision_type == "clarify"
    assert "需要调用外部或感知工具" in (updated.clarification_question or "")


def test_direct_when_low_risk_clarify_policy_avoids_extra_question(tmp_path):
    controller = make_controller(tmp_path)
    decision = PlanDecision(
        decision_type="clarify",
        intent_type="unknown",
        risk_level="low",
        clarification_question="你想问什么？",
        reason="test",
    )

    updated = controller._apply_clarify_policy(
        decision,
        decisions(clarify="direct_when_low_risk"),
    )

    assert updated.decision_type == "direct_answer"


def test_prefer_vision_can_promote_visual_intent_to_camera_tool(tmp_path):
    controller = make_controller(tmp_path)
    decision = PlanDecision(
        decision_type="direct_answer",
        intent_type="vision",
        risk_level="low",
        reason="test",
    )

    updated = controller._apply_vision_policy(
        decision,
        decisions(vision="prefer_vision"),
    )

    assert updated.decision_type == "vision_call"
    assert updated.tool_name == "camera_describe"
