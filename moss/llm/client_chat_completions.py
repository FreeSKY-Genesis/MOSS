from __future__ import annotations

import os
from typing import Any, Dict, List

import requests

from moss.llm.client_base import BaseLLMClient


class ChatCompletionsClient(BaseLLMClient):
    """
    OpenAI-compatible chat/completions client.

    用于本地 Ollama、llama.cpp server、vLLM 或其它兼容服务。api_key_env
    可以为空；为空时不发送 Authorization header。
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key_env: str = "",
        chat_endpoint: str = "/v1/chat/completions",
        timeout_sec: int = 60,
        provider_name: str = "chat_completions",
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.chat_endpoint = chat_endpoint
        self.timeout_sec = timeout_sec
        self.provider_name = provider_name
        self.api_key = os.getenv(api_key_env) if api_key_env else ""

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> str:
        return self._extract_text(
            self.chat_response(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        )

    def chat_response(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.3,
        max_tokens: int = 1024,
        tools: List[Dict[str, Any]] | None = None,
        tool_choice: Any = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{self.chat_endpoint}"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=self.timeout_sec,
        )

        if response.status_code >= 400:
            raise RuntimeError(
                f"{self.provider_name} 请求失败：status={response.status_code}, body={response.text}"
            )

        data = response.json()
        return self._extract_message(data)

    @staticmethod
    def _extract_message(data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"chat/completions 返回格式异常：{data}") from exc

        if not isinstance(message, dict):
            raise RuntimeError(f"chat/completions message 格式异常：{data}")

        return message

    @staticmethod
    def _extract_text(data: Dict[str, Any]) -> str:
        message = data
        if "choices" in data:
            message = ChatCompletionsClient._extract_message(data)

        content = message.get("content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text") or item.get("content")
                    if text:
                        parts.append(str(text))
                else:
                    parts.append(str(item))
            return "".join(parts)

        return str(content)
