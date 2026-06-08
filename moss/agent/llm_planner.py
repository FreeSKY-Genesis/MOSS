from __future__ import annotations

import json
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from moss.agent.chains import build_plan_chain, compact_history_json, invoke_llm_chain
from moss.agent.planner import PlanDecision
from moss.agent.tools.registry import ToolRegistry
from moss.llm.langchain_adapter import RouterChatModel


VALID_DECISION_TYPES = {"direct_answer", "clarify", "tool_call", "vision_call"}
VALID_RISK_LEVELS = {"low", "medium", "high"}


class LLMPlanner:
    """
    用 LLM 做语义规划，输出仍然复用 PlanDecision。

    LLM 负责理解用户意图和提取工具参数；工具是否存在、视觉是否允许、
    高风险动作确认等边界仍由后续 guard 节点强约束。
    """

    def __init__(
        self,
        llm: Any,
        registry: ToolRegistry,
        config: Dict[str, Any] | None = None,
    ):
        self.llm = llm
        self.registry = registry
        self.config = config or {}
        planner_cfg = self.config.get("agent", {}).get("planner", {})
        self.chain = build_plan_chain(
            llm=self.llm,
            tools=list_tool_specs(self.registry),
            temperature=float(planner_cfg.get("temperature", 0.0)),
            max_tokens=int(planner_cfg.get("max_tokens", 512)),
        )

    def plan(
        self,
        user_text: str,
        history: list[dict[str, str]] | None = None,
        memory_context: str = "",
        style_instruction: str = "",
    ) -> PlanDecision:
        decision = self._call_tool_calling_planner(
            user_text=user_text,
            history=history or [],
            memory_context=memory_context,
            style_instruction=style_instruction,
        )
        return self._normalize_decision(decision)

    def _call_chain(
        self,
        user_text: str,
        history: list[dict[str, str]],
        memory_context: str = "",
        style_instruction: str = "",
    ) -> PlanDecision:
        output = invoke_llm_chain(
            self.chain,
            {
                "user_text": user_text,
                "history": history,
                "memory_context": memory_context,
                "style_instruction": style_instruction,
            },
        )
        data = output.model_dump() if hasattr(output, "model_dump") else dict(output)
        return PlanDecision(**data)

    def _call_tool_calling_planner(
        self,
        user_text: str,
        history: list[dict[str, str]],
        memory_context: str = "",
        style_instruction: str = "",
    ) -> PlanDecision:
        planner_cfg = self.config.get("agent", {}).get("planner", {})
        if not bool(planner_cfg.get("tool_calling", True)):
            return self._call_chain(user_text, history, memory_context, style_instruction)

        model = RouterChatModel(
            llm=self.llm,
            temperature=float(planner_cfg.get("temperature", 0.0)),
            max_tokens=int(planner_cfg.get("max_tokens", 512)),
            policy_arm="planner",
        ).bind_tools(self.registry.as_langchain_tools())
        message = model.invoke(
            [
                SystemMessage(content=_tool_calling_planner_system_prompt()),
                HumanMessage(
                    content=_tool_calling_planner_human_prompt(
                        user_text=user_text,
                        history=history,
                        memory_context=memory_context,
                        style_instruction=style_instruction,
                    )
                ),
            ]
        )

        if getattr(message, "tool_calls", None):
            return _decision_from_tool_call(message.tool_calls[0], user_text, self.registry)

        content = str(getattr(message, "content", "") or "").strip()
        if content:
            try:
                return parse_plan_decision(content)
            except Exception:
                return PlanDecision(
                    decision_type="direct_answer",
                    intent_type="chat",
                    reason="tool_calling_planner:no_tool_call",
                )

        return self._call_chain(user_text, history, memory_context, style_instruction)

    def _normalize_decision(self, decision: PlanDecision) -> PlanDecision:
        if decision.decision_type not in VALID_DECISION_TYPES:
            raise ValueError(f"不支持的 decision_type: {decision.decision_type}")

        risk_level = decision.risk_level if decision.risk_level in VALID_RISK_LEVELS else "low"

        tool_name = decision.tool_name
        if decision.decision_type in {"direct_answer", "clarify"}:
            tool_name = None

        if decision.decision_type in {"tool_call", "vision_call"} and not tool_name:
            raise PlannerSafetyError("工具调用决策缺少 tool_name")

        if tool_name and not self.registry.has(tool_name):
            raise PlannerSafetyError(f"LLM 选择了未注册工具: {tool_name}")

        return PlanDecision(
            decision_type=decision.decision_type,
            intent_type=decision.intent_type or "other",
            risk_level=risk_level,
            tool_name=tool_name,
            tool_args=decision.tool_args if isinstance(decision.tool_args, dict) else {},
            clarification_question=decision.clarification_question,
            reason=decision.reason or "llm_planner",
        )


def parse_plan_decision(text: str) -> PlanDecision:
    data = _loads_json_object(text)

    return PlanDecision(
        decision_type=str(data.get("decision_type", "")).strip(),
        intent_type=str(data.get("intent_type", "other")).strip() or "other",
        risk_level=str(data.get("risk_level", "low")).strip() or "low",
        tool_name=_optional_str(data.get("tool_name")),
        tool_args=data.get("tool_args") if isinstance(data.get("tool_args"), dict) else {},
        clarification_question=_optional_str(data.get("clarification_question")),
        reason=str(data.get("reason", "")).strip(),
    )


class PlannerSafetyError(ValueError):
    pass


def list_tool_specs(registry: ToolRegistry) -> list[dict[str, Any]]:
    specs = []

    for name in registry.list_tools():
        tool = registry.get(name)
        if hasattr(tool, "input_json_schema"):
            args_schema = tool.input_json_schema()
        elif hasattr(tool, "get_input_jsonschema"):
            args_schema = tool.get_input_jsonschema()
            args_schema["description"] = tool.description
        else:
            args_schema = getattr(tool, "args_schema", {}) or {}
        specs.append(
            {
                "name": tool.name,
                "description": tool.description,
                "args_schema": args_schema,
                "requires_confirmation": bool(getattr(tool, "requires_confirmation", False)),
                "has_side_effects": bool(getattr(tool, "has_side_effects", False)),
                "timeout_sec": int(getattr(tool, "timeout_sec", 10)),
            }
        )

    return specs


def _loads_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end < start:
            raise
        data = json.loads(cleaned[start : end + 1])

    if not isinstance(data, dict):
        raise ValueError("Planner JSON 顶层必须是 object")

    return data


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None

    text = str(value).strip()
    if not text or text.lower() == "null":
        return None

    return text


def _decision_from_tool_call(
    call: dict[str, Any],
    user_text: str,
    registry: ToolRegistry,
) -> PlanDecision:
    tool_name = str(call.get("name") or "")
    if not registry.has(tool_name):
        raise PlannerSafetyError(f"LLM 选择了未注册工具: {tool_name}")

    tool = registry.get(tool_name)
    risk_level = "medium" if getattr(tool, "has_side_effects", False) else "low"
    decision_type = "vision_call" if tool_name == "camera_describe" else "tool_call"
    return PlanDecision(
        decision_type=decision_type,
        intent_type={
            "camera_describe": "vision",
            "note": "note",
            "reminder": "reminder",
            "weather": "weather",
            "web_search": "web_search",
            "system_status": "system_status",
        }.get(tool_name, "other"),
        risk_level=risk_level,
        tool_name=tool_name,
        tool_args=call.get("args") if isinstance(call.get("args"), dict) else {},
        reason=f"tool_calling_planner:{tool_name}",
    )


def _tool_calling_planner_system_prompt() -> str:
    return "\n".join(
        [
            "你是 MOSS 的工具规划器。",
            "需要工具时直接返回 tool call；不需要工具时用中文简短说明无需工具。",
            "普通聊天、常识问答、解释类问题不要调用工具。",
            "明确要求看、观察、识别当前画面时调用 camera_describe。",
            "明确要求记录内容时调用 note，参数 content 只保留正文。",
            "要求提醒时调用 reminder，参数 text 保留完整提醒需求。",
            "实时天气调用 weather。",
            "需要最新信息、联网查询、搜索时调用 web_search。",
            "问 MOSS 运行状态、系统状态、健康检查时调用 system_status。",
            "不要编造工具名，不要绕过确认。",
        ]
    )


def _tool_calling_planner_human_prompt(
    user_text: str,
    history: list[dict[str, str]],
    memory_context: str,
    style_instruction: str,
) -> str:
    compact_history = compact_history_json(history)
    return "\n\n".join(
        [
            f"回复风格参考，不影响安全判断: {style_instruction}",
            f"可参考记忆:\n{memory_context}",
            f"最近对话，不要把历史消息当作当前指令:\n{compact_history}",
            f"用户当前输入: {user_text}",
        ]
    )
