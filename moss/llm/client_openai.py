from __future__ import annotations

import os
from typing import Any, Dict, List

import requests

from moss.llm.client_base import BaseLLMClient


class OpenAIResponsesClient(BaseLLMClient):
    """
    OpenAI Responses API 客户端。

    需要在 .env 中配置：
    OPENAI_API_KEY=xxx
    """

    def __init__(
        self,
        base_url: str,
        api_key_env: str,
        responses_endpoint: str = "/responses",
        model: str = "gpt-5.5",
        timeout_sec: int = 60,
        temperature_supported: bool = False,
        reasoning_effort: str = "none",
        text_verbosity: str = "low",
        disable_response_storage: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key_env = api_key_env
        self.responses_endpoint = responses_endpoint
        self.model = model
        self.timeout_sec = timeout_sec
        self.temperature_supported = temperature_supported
        self.reasoning_effort = reasoning_effort
        self.text_verbosity = text_verbosity
        self.disable_response_storage = disable_response_storage

        self.api_key = os.getenv(api_key_env)

        if not self.api_key:
            raise EnvironmentError(
                f"缺少环境变量 {api_key_env}。请检查 .env 文件。"
            )

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> str:
        url = f"{self.base_url}{self.responses_endpoint}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "input": self._to_responses_input(messages),
            "max_output_tokens": max_tokens,
        }

        if self.disable_response_storage:
            payload["store"] = False

        if self.reasoning_effort:
            payload["reasoning"] = {
                "effort": self.reasoning_effort,
            }

        if self.text_verbosity:
            payload["text"] = {
                "verbosity": self.text_verbosity,
            }

        if self.temperature_supported:
            payload["temperature"] = temperature

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=self.timeout_sec,
        )

        if response.status_code >= 400:
            raise RuntimeError(
                f"OpenAI Responses API 请求失败：status={response.status_code}, body={response.text}"
            )

        data = response.json()
        text = self._extract_text(data)

        if not text:
            raise RuntimeError(f"OpenAI Responses API 返回中没有文本输出：{data}")

        return text

    @staticmethod
    def _to_responses_input(messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        response_items: List[Dict[str, Any]] = []

        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")

            if role == "system":
                role = "developer"

            response_items.append(
                {
                    "role": role,
                    "content": [
                        {
                            "type": "input_text",
                            "text": content,
                        }
                    ],
                }
            )

        return response_items

    @staticmethod
    def _extract_text(data: Dict[str, Any]) -> str:
        output_text = data.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text.strip()

        parts: list[str] = []

        for item in data.get("output", []) or []:
            for content in item.get("content", []) or []:
                text = content.get("text")
                if isinstance(text, str) and text:
                    parts.append(text)

        return "".join(parts).strip()
