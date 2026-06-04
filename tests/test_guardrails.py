from moss.agent.guardrails import InputGuardrails


def test_guardrails_block_sensitive_keywords():
    result = InputGuardrails({}).check("我的 api key 是 sk-test")

    assert result.allowed is False
    assert result.action == "block"
    assert result.risk_level == "high"


def test_guardrails_require_confirmation_for_risky_action():
    result = InputGuardrails({}).check("帮我删除这个配置")

    assert result.allowed is True
    assert result.action == "require_confirmation"
    assert result.risk_level == "high"
