from __future__ import annotations

from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class RouterChatModel(BaseChatModel):
    """
    LangChain ChatModel adapter for MOSS LLMRouter-compatible objects.

    The adapter keeps provider/API-key ownership inside moss.llm while letting
    agent code use LangChain prompt, runnable and parser primitives.
    """

    llm: Any
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None

    @property
    def _llm_type(self) -> str:
        return "moss-router-chat"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        payload = [message_to_dict(message) for message in messages]
        temperature = kwargs.get("temperature", self.temperature)
        max_tokens = kwargs.get("max_tokens", self.max_tokens)

        if hasattr(self.llm, "chat_messages"):
            text = self.llm.chat_messages(
                messages=payload,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        else:
            user_text = "\n\n".join(message["content"] for message in payload)
            text = self.llm.chat(user_text=user_text, history=[])

        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


def message_to_dict(message: BaseMessage) -> Dict[str, str]:
    role = {
        "human": "user",
        "ai": "assistant",
        "system": "system",
        "tool": "tool",
    }.get(message.type, message.type)
    content = message.content if isinstance(message.content, str) else str(message.content)
    return {"role": role, "content": content}
