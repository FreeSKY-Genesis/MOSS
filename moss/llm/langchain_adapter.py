from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import BaseTool


class RouterChatModel(BaseChatModel):
    """
    LangChain ChatModel adapter for MOSS LLMRouter-compatible objects.

    The adapter keeps provider/API-key ownership inside moss.llm while letting
    agent code use LangChain prompt, runnable and parser primitives.
    """

    llm: Any
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    policy_arm: str = "default"
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Any = None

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

        if self.tools and hasattr(self.llm, "chat_messages_response"):
            response = self.llm.chat_messages_response(
                messages=payload,
                temperature=temperature,
                max_tokens=max_tokens,
                policy_arm=self.policy_arm,
                tools=self.tools,
                tool_choice=self.tool_choice,
            )
            message = response_to_ai_message(response)
        elif hasattr(self.llm, "chat_messages"):
            try:
                text = self.llm.chat_messages(
                    messages=payload,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    policy_arm=self.policy_arm,
                )
            except TypeError as exc:
                if "policy_arm" not in str(exc):
                    raise
                text = self.llm.chat_messages(
                    messages=payload,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            message = AIMessage(content=text)
        else:
            user_text = "\n\n".join(message["content"] for message in payload)
            text = self.llm.chat(user_text=user_text, history=[])
            message = AIMessage(content=text)

        return ChatResult(generations=[ChatGeneration(message=message)])

    def bind_tools(
        self,
        tools: Sequence[Dict[str, Any] | type | BaseTool | Any],
        *,
        tool_choice: Optional[str] = None,
        **kwargs: Any,
    ) -> "RouterChatModel":
        return self.model_copy(
            update={
                "tools": [tool_to_openai_schema(tool) for tool in tools],
                "tool_choice": tool_choice or kwargs.get("tool_choice"),
            }
        )


def message_to_dict(message: BaseMessage) -> Dict[str, Any]:
    role = {
        "human": "user",
        "ai": "assistant",
        "system": "system",
        "tool": "tool",
    }.get(message.type, message.type)
    payload: Dict[str, Any] = {"role": role}
    payload["content"] = message.content if isinstance(message.content, str) else str(message.content)

    if isinstance(message, AIMessage) and message.tool_calls:
        payload["tool_calls"] = [_tool_call_to_provider(call) for call in message.tool_calls]

    tool_call_id = getattr(message, "tool_call_id", None)
    if tool_call_id:
        payload["tool_call_id"] = tool_call_id

    return payload


def tool_to_openai_schema(tool: Dict[str, Any] | BaseTool | Any) -> Dict[str, Any]:
    if isinstance(tool, dict):
        if tool.get("type") == "function":
            return tool
        return {"type": "function", "function": tool}

    if isinstance(tool, BaseTool):
        schema = tool.tool_call_schema
        if hasattr(schema, "model_json_schema"):
            parameters = schema.model_json_schema()
        else:
            parameters = dict(schema)
        parameters.pop("title", None)
        parameters.pop("description", None)
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": parameters,
            },
        }

    raise TypeError(f"不支持的 tool schema: {type(tool).__name__}")


def response_to_ai_message(response: Dict[str, Any]) -> AIMessage:
    content = response.get("content") or ""
    return AIMessage(
        content=content if isinstance(content, str) else str(content),
        tool_calls=[_provider_tool_call_to_langchain(call) for call in response.get("tool_calls", []) or []],
        additional_kwargs={
            key: value
            for key, value in response.items()
            if key not in {"role", "content", "tool_calls"}
        },
    )


def _provider_tool_call_to_langchain(call: Dict[str, Any]) -> Dict[str, Any]:
    function = call.get("function", {}) if isinstance(call, dict) else {}
    raw_args = function.get("arguments", {}) if isinstance(function, dict) else {}
    if isinstance(raw_args, str):
        try:
            args = json.loads(raw_args) if raw_args.strip() else {}
        except json.JSONDecodeError:
            args = {"__raw_arguments": raw_args}
    elif isinstance(raw_args, dict):
        args = raw_args
    else:
        args = {}

    return {
        "name": str(function.get("name") or call.get("name") or ""),
        "args": args,
        "id": str(call.get("id") or f"moss_{function.get('name', 'tool')}"),
    }


def _tool_call_to_provider(call: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": call.get("id"),
        "type": "function",
        "function": {
            "name": call.get("name"),
            "arguments": json.dumps(call.get("args", {}), ensure_ascii=False),
        },
    }
