import json

from moss.agent.memory_extractor import LLMMemoryExtractor, parse_memory_write_decision


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply
        self.messages = None

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.messages = messages
        return self.reply


class CountingLLM(FakeLLM):
    def __init__(self, reply):
        super().__init__(reply)
        self.calls = 0

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.calls += 1
        return super().chat_messages(messages, temperature=temperature, max_tokens=max_tokens)


def test_parse_memory_write_decision_accepts_fact():
    decision = parse_memory_write_decision(
        json.dumps(
            {
                "should_write": True,
                "kind": "fact",
                "content": "用户使用 Orange Pi Zero 3。",
                "reason": "用户明确陈述设备事实",
            }
        )
    )

    assert decision.should_write is True
    assert decision.kind == "fact"


def test_parse_memory_write_decision_extracts_json_from_text():
    decision = parse_memory_write_decision(
        """
        结果如下：
        {"should_write": false, "kind": null, "content": "", "reason": "不写入"}
        """
    )

    assert decision.should_write is False


def test_parse_memory_write_decision_handles_false_string():
    decision = parse_memory_write_decision(
        json.dumps(
            {
                "should_write": "false",
                "kind": None,
                "content": "",
                "reason": "不写入",
            }
        )
    )

    assert decision.should_write is False


def test_llm_memory_extractor_uses_structured_decision():
    llm = FakeLLM(
        json.dumps(
            {
                "should_write": True,
                "kind": "preference",
                "content": "用户喜欢简短回答。",
                "reason": "用户明确表达回答偏好",
            }
        )
    )
    extractor = LLMMemoryExtractor(
        llm=llm,
        config={"agent": {"memory": {"extractor": {"provider": "llm"}}}},
    )

    decision = extractor.extract("以后回答短一点")

    assert decision.should_write is True
    assert decision.kind == "preference"
    assert llm.messages[0]["role"] == "system"
    assert extractor.chain.input_schema.__name__ == "MemoryExtractChainInput"


def test_llm_memory_extractor_falls_back_to_rule():
    extractor = LLMMemoryExtractor(
        llm=FakeLLM("not json"),
        config={
            "agent": {
                "memory": {
                    "extractor": {"provider": "llm", "fallback": "rule"}
                }
            }
        },
    )

    decision = extractor.extract("请记住 我的设备是 Orange Pi")

    assert decision.should_write is True
    assert decision.kind == "fact"
    assert decision.content == "我的设备是 Orange Pi"


def test_memory_extractor_skips_tool_turn_by_default():
    llm = CountingLLM(
        json.dumps(
            {
                "should_write": True,
                "kind": "fact",
                "content": "不应该写入",
                "reason": "测试",
            }
        )
    )
    extractor = LLMMemoryExtractor(
        llm=llm,
        config={"agent": {"memory": {"extractor": {"provider": "llm"}}}},
    )

    decision = extractor.extract("记一下 买电池", allow_tool_turn=True)

    assert decision.should_write is False
    assert decision.reason == "skip_tool_turn"
    assert llm.calls == 0


def test_memory_extractor_can_write_on_tool_turn_when_enabled():
    llm = CountingLLM(
        json.dumps(
            {
                "should_write": True,
                "kind": "fact",
                "content": "用户使用 Orange Pi Zero 3。",
                "reason": "用户明确说明",
            }
        )
    )
    extractor = LLMMemoryExtractor(
        llm=llm,
        config={
            "agent": {
                "memory": {
                    "extractor": {
                        "provider": "llm",
                        "write_on_tool_turn": True,
                    }
                }
            }
        },
    )

    decision = extractor.extract("记住我的设备是 Orange Pi", allow_tool_turn=True)

    assert decision.should_write is True
    assert llm.calls == 1
