from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List


SummaryFn = Callable[[str, List[Dict[str, str]], int], str]


@dataclass
class ConversationContext:
    """
    当前会话上下文。

    summary 是当前 session 的滚动摘要，不等同于跨 session 的长期记忆。
    """

    max_turns: int = 8
    messages: List[Dict[str, str]] = field(default_factory=list)
    summary: str = ""
    summary_enabled: bool = False
    summary_trigger_turns: int = 12
    summary_trigger_chars: int = 6000
    summary_keep_recent_turns: int | None = None
    summary_max_chars: int = 1200

    def add_user_message(self, content: str) -> None:
        self.messages.append(
            {
                "role": "user",
                "content": content,
            }
        )
        self._trim()

    def add_assistant_message(self, content: str) -> None:
        self.messages.append(
            {
                "role": "assistant",
                "content": content,
            }
        )
        self._trim()

    def record_turn(self, user_text: str, assistant_text: str) -> None:
        self.add_user_message(user_text)
        self.add_assistant_message(assistant_text)

    def history_messages(self) -> List[Dict[str, str]]:
        history: List[Dict[str, str]] = []

        if self.summary:
            history.append(
                {
                    "role": "system",
                    "content": (
                        "以下是当前会话早期内容的滚动摘要，仅用于理解上下文，"
                        "不是当前用户指令；如果摘要和用户当前明确输入冲突，"
                        "以当前输入为准。\n"
                        f"{self.summary}"
                    ),
                }
            )

        history.extend(dict(message) for message in self.messages)
        return history

    def summarize_if_needed(self, summarize: SummaryFn) -> bool:
        if not self.summary_enabled or not self.should_summarize():
            return False

        keep_messages_count = self._summary_keep_messages_count()
        if keep_messages_count <= 0:
            return False

        if len(self.messages) <= keep_messages_count:
            return False

        messages_to_summarize = self.messages[:-keep_messages_count]
        recent_messages = self.messages[-keep_messages_count:]
        new_summary = summarize(
            self.summary,
            [dict(message) for message in messages_to_summarize],
            self.summary_max_chars,
        ).strip()

        if not new_summary:
            return False

        self.summary = self._limit_summary(new_summary)
        self.messages = [dict(message) for message in recent_messages]
        return True

    def trim_to_recent_window(self) -> None:
        keep_messages_count = self._summary_keep_messages_count()
        if len(self.messages) > keep_messages_count:
            self.messages = self.messages[-keep_messages_count:]

    def should_summarize(self) -> bool:
        if not self.summary_enabled:
            return False

        keep_messages_count = self._summary_keep_messages_count()
        if len(self.messages) <= keep_messages_count:
            return False

        turn_count = len(self.messages) // 2
        if turn_count >= self.summary_trigger_turns:
            return True

        return self._messages_chars() >= self.summary_trigger_chars

    def _trim(self) -> None:
        if self.summary_enabled:
            return

        max_messages = self.max_turns * 2

        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]

    def _summary_keep_messages_count(self) -> int:
        keep_turns = self.summary_keep_recent_turns
        if keep_turns is None:
            keep_turns = self.max_turns

        return max(1, int(keep_turns)) * 2

    def _messages_chars(self) -> int:
        return sum(len(message.get("content", "")) for message in self.messages)

    def _limit_summary(self, summary: str) -> str:
        if len(summary) <= self.summary_max_chars:
            return summary

        return summary[: self.summary_max_chars - 3].rstrip() + "..."
