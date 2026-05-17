from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ConversationContext:
    """
    第一阶段短期上下文。
    后续 memory 模块会接管长期记忆。
    """

    max_turns: int = 8
    messages: List[Dict[str, str]] = field(default_factory=list)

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

    def _trim(self) -> None:
        max_messages = self.max_turns * 2

        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]