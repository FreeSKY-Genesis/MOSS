from moss.memory.summarizer import LLMSessionSummarizer, load_session_summary_config


class FakeSummaryLLM:
    def __init__(self, reply):
        self.reply = reply
        self.messages = None
        self.temperature = None
        self.max_tokens = None

    def chat_messages(self, messages, temperature=None, max_tokens=None):
        self.messages = messages
        self.temperature = temperature
        self.max_tokens = max_tokens
        return self.reply


def test_llm_session_summarizer_uses_langchain_chat_model():
    llm = FakeSummaryLLM("旧目标和新决定已合并。")
    summarizer = LLMSessionSummarizer(llm=llm, temperature=0.0, max_tokens=128)

    summary = summarizer.summarize_messages(
        existing_summary="用户正在做 MOSS。",
        messages=[
            {"role": "user", "content": "要用滚动摘要"},
            {"role": "assistant", "content": "已确认方案"},
        ],
        max_chars=80,
    )

    assert summary == "旧目标和新决定已合并。"
    assert llm.temperature == 0.0
    assert llm.max_tokens == 128
    assert llm.messages[0]["role"] == "system"
    assert "会话摘要器" in llm.messages[0]["content"]
    assert "用户正在做 MOSS" in llm.messages[1]["content"]
    assert "滚动摘要" in llm.messages[1]["content"]


def test_llm_session_summarizer_limits_output_chars():
    llm = FakeSummaryLLM("一" * 20)
    summarizer = LLMSessionSummarizer(llm=llm)

    summary = summarizer.summarize_messages("", [{"role": "user", "content": "x"}], max_chars=8)

    assert summary == "一" * 5 + "..."


def test_load_session_summary_config_supports_nested_and_legacy_keys():
    nested = load_session_summary_config(
        {
            "summary": {
                "enabled": True,
                "provider": "llm",
                "trigger_turns": 5,
                "keep_recent_turns": 2,
            }
        }
    )
    legacy = load_session_summary_config(
        {
            "summary_enabled": True,
            "summary_trigger_turns": 7,
            "summary_keep_recent_turns": 3,
        }
    )

    assert nested["enabled"] is True
    assert nested["trigger_turns"] == 5
    assert nested["keep_recent_turns"] == 2
    assert legacy["enabled"] is True
    assert legacy["trigger_turns"] == 7
    assert legacy["keep_recent_turns"] == 3
