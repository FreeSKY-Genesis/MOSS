from __future__ import annotations

from moss.core.context import ConversationContext


class ShortMemory(ConversationContext):
    def add(self, role: str, content: str) -> None:
        if role == "user":
            self.add_user_message(content)
            return

        if role == "assistant":
            self.add_assistant_message(content)
            return

        self.messages.append({"role": role, "content": content})
        self._trim()

    def add_user(self, content: str) -> None:
        self.add_user_message(content)

    def add_assistant(self, content: str) -> None:
        self.add_assistant_message(content)
