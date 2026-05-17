from moss.agent.planner import AgentPlanner


def test_planner_routes_vision_request_to_camera_tool():
    decision = AgentPlanner().plan("帮我看看这个是什么")

    assert decision.decision_type == "vision_call"
    assert decision.tool_name == "camera_describe"
    assert decision.tool_args["prompt"] == "帮我看看这个是什么"


def test_planner_routes_note_request_to_note_tool():
    decision = AgentPlanner().plan("记一下 明天买电池")

    assert decision.decision_type == "tool_call"
    assert decision.intent_type == "note"
    assert decision.tool_name == "note"
    assert decision.tool_args["content"] == "明天买电池"


def test_planner_uses_direct_answer_for_normal_chat():
    decision = AgentPlanner().plan("你好")

    assert decision.decision_type == "direct_answer"
    assert decision.tool_name is None
