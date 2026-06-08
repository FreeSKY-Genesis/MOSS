from __future__ import annotations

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

        llm_cfg = models_config.get("llm", {})
        self.provider = llm_cfg.get("provider", "qwen")
        default_cfg = self._llm_config_for_policy("default")
        self.temperature = float(default_cfg.get("temperature", 0.3))
        self.max_tokens = int(default_cfg.get("max_tokens", 1024))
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
        messages: List[Dict[str, Any]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        policy_arm: str = "default",
    ) -> str:
        message = self.chat_messages_response(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            policy_arm=policy_arm,
        )
        content = message.get("content", "")
        return content if isinstance(content, str) else str(content)

    def chat_messages_response(
        self,
        messages: List[Dict[str, Any]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        policy_arm: str = "default",
        tools: List[Dict[str, Any]] | None = None,
        tool_choice: Any = None,
    ) -> Dict[str, Any]:
        llm_cfg = self._llm_config_for_policy(policy_arm)
        return self._get_client(policy_arm=policy_arm).chat_response(
            messages=messages,
            temperature=float(llm_cfg.get("temperature", self.temperature))
            if temperature is None
            else temperature,
            max_tokens=int(llm_cfg.get("max_tokens", self.max_tokens))
            if max_tokens is None
            else max_tokens,
            tools=tools,
            tool_choice=tool_choice,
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

        self._client = self._build_client(self._llm_config_for_policy("default"))
        return self._client

    def _build_client(self, llm_cfg: Dict[str, Any]) -> BaseLLMClient:
        llm_cfg = self._normalize_llm_config(llm_cfg)
        provider = llm_cfg.get("provider", self.provider)

        if provider == "qwen":
            return QwenClient(
                base_url=llm_cfg["base_url"],
                api_key_env=llm_cfg["api_key_env"],
                chat_endpoint=llm_cfg.get("chat_endpoint", "/chat/completions"),
                model=llm_cfg.get("model", "qwen-plus"),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
            )

        if provider in {"local", "ollama", "llama_cpp", "chat_completions"}:
            return ChatCompletionsClient(
                base_url=llm_cfg.get("base_url", "http://127.0.0.1:11434"),
                api_key_env=llm_cfg.get("api_key_env", ""),
                chat_endpoint=llm_cfg.get("chat_endpoint", "/v1/chat/completions"),
                model=llm_cfg.get("model", "llama3.2:3b"),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
                provider_name=provider,
            )

        if provider in {"openai", "chatgpt"}:
            return OpenAIResponsesClient(
                base_url=llm_cfg.get("base_url", "http://38.165.40.237:8080/v1"),
                api_key_env=llm_cfg.get("api_key_env", "OPENAI_API_KEY"),
                responses_endpoint=llm_cfg.get("responses_endpoint", "/responses"),
                model=llm_cfg.get("model", "gpt-5.5"),
                timeout_sec=int(llm_cfg.get("timeout_sec", 60)),
                temperature_supported=bool(llm_cfg.get("temperature_supported", False)),
                reasoning_effort=str(llm_cfg.get("reasoning_effort", "none")),
                text_verbosity=str(llm_cfg.get("text_verbosity", "low")),
                disable_response_storage=bool(llm_cfg.get("disable_response_storage", True)),
            )

        raise ValueError(f"不支持的 LLM provider: {provider}")

    def _llm_config_for_policy(self, policy_arm: str) -> Dict[str, Any]:
        llm_cfg = self._normalize_llm_config(self.models_config.get("llm", {}))
        profile_cfg = self.models_config.get("task_models", {}).get(policy_arm, {})
        policy_cfg = self.models_config.get("model_policies", {}).get(policy_arm, {})
        if isinstance(profile_cfg, dict):
            if "model_policy" in profile_cfg:
                inherited = self.models_config.get("model_policies", {}).get(
                    str(profile_cfg.get("model_policy")),
                    {},
                )
                if isinstance(inherited, dict):
                    llm_cfg.update(inherited)
            if "provider" in profile_cfg:
                llm_cfg = self._normalize_llm_config(profile_cfg)
            llm_cfg.update(profile_cfg)
        if isinstance(policy_cfg, dict):
            if "provider" in policy_cfg:
                llm_cfg = self._normalize_llm_config(policy_cfg)
            llm_cfg.update(policy_cfg)
        return llm_cfg

    def _normalize_llm_config(self, llm_cfg: Dict[str, Any]) -> Dict[str, Any]:
        provider = llm_cfg.get("provider", self.provider)
        provider_cfg = self._provider_config(provider)

        normalized = {"provider": provider}
        normalized.update(provider_cfg)
        normalized.update(llm_cfg)
        return normalized

    def _provider_config(self, provider: str) -> Dict[str, Any]:
        if provider == "chatgpt":
            return dict(self.models_config.get("openai", {}))

        if provider == "chat_completions":
            return dict(
                self.models_config.get("chat_completions")
                or self.models_config.get("local", {})
            )

        return dict(self.models_config.get(provider, {}))
