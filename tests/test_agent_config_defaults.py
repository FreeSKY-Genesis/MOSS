from moss.utils.config import load_project_config


def test_agent_defaults_use_langgraph_and_llm_without_rule_fallback():
    config = load_project_config("configs")
    agent_cfg = config["agent"]

    assert agent_cfg["agent"]["runtime"] == "langgraph"
    assert agent_cfg["agent"]["confirmation_ttl_seconds"] == 120
    assert agent_cfg["react"]["max_tool_steps"] == 1
    assert agent_cfg["planner"]["provider"] == "llm"
    assert agent_cfg["planner"]["fallback"] == "none"
    assert agent_cfg["memory"]["extractor"]["provider"] == "llm"
    assert agent_cfg["memory"]["extractor"]["fallback"] == "none"
    assert agent_cfg["tools"]["weather"]["provider"] == "disabled"
    assert agent_cfg["tools"]["web_search"]["provider"] == "disabled"
    assert agent_cfg["tools"]["web_search"]["api_key_env"] == ""
