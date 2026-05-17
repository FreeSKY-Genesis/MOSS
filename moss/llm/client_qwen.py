import os
from typing import Any, Dict, List

import requests

from moss.llm.client_base import BaseLLMClient


class QwenClient(BaseLLMClient):
    """
    Qwen OpenAI-Compatible API 客户端。

    需要在 .env 中配置：
    DASHSCOPE_API_KEY=xxx
    """

    def __init__(
        self,
        base_url: str,
        api_key_env: str,
        chat_endpoint: str = "/chat/completions",
        model: str = "qwen-plus",
        timeout_sec: int = 60,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key_env = api_key_env
        self.chat_endpoint = chat_endpoint
        self.model = model
        self.timeout_sec = timeout_sec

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
        url = f"{self.base_url}{self.chat_endpoint}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=self.timeout_sec,
        )

        if response.status_code >= 400:
            raise RuntimeError(
                f"Qwen API 请求失败：status={response.status_code}, body={response.text}"
            )

        data = response.json()

        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Qwen API 返回格式异常：{data}") from exc