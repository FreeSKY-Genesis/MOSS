from typing import Any, Dict, List
from typing import Optional

from moss.llm.client_base import BaseLLMClient
from moss.llm.client_chat_completions import ChatCompletionsClient
from moss.llm.client_openai import OpenAIResponsesClient
from moss.llm.client_qwen import QwenClient
from moss.llm.prompts import SYSTEM_PROMPT


class LLMRouter:
    """
    当前只接入一个主模型。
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
        self._policy_clients: Dict[str, BaseLLMClient] = {}

    def chat(
        self,
        user_text: str,
        history: Optional[List[Dict[str, str]]] = None,
        policy_arm: str = "default",
    ) -> str:
        history = history or []
        llm_cfg = self._llm_config_for_policy(policy_arm)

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

        return self._get_client(policy_arm=policy_arm).chat(
            messages=messages,
            temperature=float(llm_cfg.get("temperature", self.temperature)),
            max_tokens=int(llm_cfg.get("max_tokens", self.max_tokens)),
        )

    def chat_messages(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        return self._get_client().chat(
            messages=messages,
            temperature=self.temperature if temperature is None else temperature,
            max_tokens=self.max_tokens if max_tokens is None else max_tokens,
        )

    def _get_client(self, policy_arm: str = "default") -> BaseLLMClient:
        if policy_arm != "default":
            policy_client = self._policy_clients.get(policy_arm)
            if policy_client is not None:
                return policy_client

            policy_cfg = self._llm_config_for_policy(policy_arm)
            client = self._build_client(policy_cfg)
            self._policy_clients[policy_arm] = client
            return client

        if self._client is not None:
            return self._client

        self._client = self._build_client(self.models_config["llm"])
        return self._client

    def _build_client(self, llm_cfg: Dict[str, Any]) -> BaseLLMClient:
        provider = llm_cfg.get("provider", self.provider)

        if provider == "qwen":
            qwen_cfg = self.models_config["qwen"]
            return QwenClient(
                base_url=qwen_cfg["base_url"],
                api_key_env=qwen_cfg["api_key_env"],
                chat_endpoint=qwen_cfg.get("chat_endpoint", "/chat/completions"),
                model=llm_cfg.get("model", "qwen-plus"),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
            )

        if provider in {"local", "ollama", "llama_cpp", "chat_completions"}:
            local_cfg = self.models_config.get(provider, self.models_config.get("local", {}))
            return ChatCompletionsClient(
                base_url=local_cfg.get("base_url", "http://127.0.0.1:11434"),
                api_key_env=local_cfg.get("api_key_env", ""),
                chat_endpoint=local_cfg.get("chat_endpoint", "/v1/chat/completions"),
                model=llm_cfg.get("model", local_cfg.get("model", "llama3.2:3b")),
                timeout_sec=int(llm_cfg.get("timeout_sec", local_cfg.get("timeout_sec", 60))),
                provider_name=provider,
            )

        if provider in {"openai", "chatgpt"}:
            openai_cfg = self.models_config["openai"]
            return OpenAIResponsesClient(
                base_url=openai_cfg.get("base_url", "http://38.165.40.237:8080/v1"),
                api_key_env=openai_cfg.get("api_key_env", "OPENAI_API_KEY"),
                responses_endpoint=openai_cfg.get("responses_endpoint", "/responses"),
                model=llm_cfg.get("model", openai_cfg.get("model", "gpt-5.5")),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
                temperature_supported=bool(openai_cfg.get("temperature_supported", False)),
                reasoning_effort=str(openai_cfg.get("reasoning_effort", "none")),
                text_verbosity=str(openai_cfg.get("text_verbosity", "low")),
                disable_response_storage=bool(openai_cfg.get("disable_response_storage", True)),
            )

        raise ValueError(f"不支持的 LLM provider: {provider}")

    def _llm_config_for_policy(self, policy_arm: str) -> Dict[str, Any]:
        llm_cfg = dict(self.models_config.get("llm", {}))
        policy_cfg = self.models_config.get("model_policies", {}).get(policy_arm, {})
        if isinstance(policy_cfg, dict):
            llm_cfg.update(policy_cfg)
        return llm_cfg
