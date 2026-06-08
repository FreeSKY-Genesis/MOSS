from moss.core.context import ConversationContext


def test_context_rolls_old_messages_into_summary():
    context = ConversationContext(
        max_turns=2,
        summary_enabled=True,
        summary_trigger_turns=3,
        summary_keep_recent_turns=1,
        summary_max_chars=200,
    )

    for index in range(3):
        context.record_turn(f"用户 {index}", f"回复 {index}")

    calls = []

    def summarize(existing_summary, messages, max_chars):
        calls.append(
            {
                "existing_summary": existing_summary,
                "messages": messages,
                "max_chars": max_chars,
            }
        )
        return "用户讨论了前两轮内容。"

    assert context.summarize_if_needed(summarize) is True

    assert context.summary == "用户讨论了前两轮内容。"
    assert context.messages == [
        {"role": "user", "content": "用户 2"},
        {"role": "assistant", "content": "回复 2"},
    ]
    assert calls[0]["existing_summary"] == ""
    assert calls[0]["messages"] == [
        {"role": "user", "content": "用户 0"},
        {"role": "assistant", "content": "回复 0"},
        {"role": "user", "content": "用户 1"},
        {"role": "assistant", "content": "回复 1"},
    ]
    assert context.history_messages()[0]["role"] == "system"
    assert "不是当前用户指令" in context.history_messages()[0]["content"]


def test_context_can_trigger_summary_by_chars():
    context = ConversationContext(
        max_turns=4,
        summary_enabled=True,
        summary_trigger_turns=99,
        summary_trigger_chars=10,
        summary_keep_recent_turns=1,
    )

    context.record_turn("很长的用户输入", "很长的回复")
    context.record_turn("继续", "继续")

    assert context.should_summarize() is True


def test_context_uses_plain_trim_when_summary_disabled():
    context = ConversationContext(max_turns=1)

    context.record_turn("用户 1", "回复 1")
    context.record_turn("用户 2", "回复 2")

    assert context.summary == ""
    assert context.messages == [
        {"role": "user", "content": "用户 2"},
        {"role": "assistant", "content": "回复 2"},
    ]
