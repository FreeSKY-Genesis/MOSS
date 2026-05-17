from typing import Any, Dict, List
from typing import Optional

from moss.llm.client_base import BaseLLMClient
from moss.llm.client_openai import OpenAIResponsesClient
from moss.llm.client_qwen import QwenClient
from moss.llm.prompts import SYSTEM_PROMPT


class LLMRouter:
    """
    第一阶段只接入一个主模型。
    后续会在这里扩展：
    - DeepSeek
    - VLM
    - 本地小模型
    - 工具路由
    """

    def __init__(self, models_config: Dict[str, Any]):
        self.models_config = models_config

        llm_cfg = models_config["llm"]
        self.provider = llm_cfg.get("provider", "qwen")
        self.temperature = float(llm_cfg.get("temperature", 0.3))
        self.max_tokens = int(llm_cfg.get("max_tokens", 1024))
        self._client: BaseLLMClient | None = None

    def chat(
        self,
        user_text: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        history = history or []

        messages: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            }
        ]

        messages.extend(history)

        if not history or history[-1].get("content") != user_text:
            messages.append(
                {
                    "role": "user",
                    "content": user_text,
                }
            )

        return self._get_client().chat(
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

    def _get_client(self) -> BaseLLMClient:
        if self._client is not None:
            return self._client

        llm_cfg = self.models_config["llm"]

        if self.provider == "qwen":
            qwen_cfg = self.models_config["qwen"]
            self._client = QwenClient(
                base_url=qwen_cfg["base_url"],
                api_key_env=qwen_cfg["api_key_env"],
                chat_endpoint=qwen_cfg.get("chat_endpoint", "/chat/completions"),
                model=llm_cfg.get("model", "qwen-plus"),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
            )
            return self._client

        if self.provider in {"openai", "chatgpt"}:
            openai_cfg = self.models_config["openai"]
            self._client = OpenAIResponsesClient(
                base_url=openai_cfg.get("base_url", "https://api.openai.com/v1"),
                api_key_env=openai_cfg.get("api_key_env", "OPENAI_API_KEY"),
                responses_endpoint=openai_cfg.get("responses_endpoint", "/responses"),
                model=llm_cfg.get("model", openai_cfg.get("model", "gpt-5.5")),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
                temperature_supported=bool(openai_cfg.get("temperature_supported", False)),
                reasoning_effort=str(openai_cfg.get("reasoning_effort", "none")),
                text_verbosity=str(openai_cfg.get("text_verbosity", "low")),
            )
            return self._client

        raise ValueError(f"不支持的 LLM provider: {self.provider}")
