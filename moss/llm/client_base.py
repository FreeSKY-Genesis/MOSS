from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseLLMClient(ABC):
    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> str:
        raise NotImplementedError

    def chat_response(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.3,
        max_tokens: int = 1024,
        tools: List[Dict[str, Any]] | None = None,
        tool_choice: Any = None,
    ) -> Dict[str, Any]:
        if tools:
            raise NotImplementedError(f"{type(self).__name__} 不支持 tool calling。")

        return {
            "role": "assistant",
            "content": self.chat(
                messages=[_text_message(message) for message in messages],
                temperature=temperature,
                max_tokens=max_tokens,
            ),
        }


def _text_message(message: Dict[str, Any]) -> Dict[str, str]:
    content = message.get("content", "")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        text = "".join(
            str(item.get("text") or item.get("content") or item)
            if isinstance(item, dict)
            else str(item)
            for item in content
        )
    else:
        text = str(content)

    return {
        "role": str(message.get("role", "user")),
        "content": text,
    }
