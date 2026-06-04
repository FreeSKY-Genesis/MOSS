from __future__ import annotations

import json
from typing import Any, Dict

from moss.agent.chains import build_plan_chain, invoke_llm_chain
from moss.agent.planner import AgentPlanner, PlanDecision
from moss.agent.tools.registry import ToolRegistry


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
        fallback_planner: AgentPlanner | None = None,
    ):
        self.llm = llm
        self.registry = registry
        self.config = config or {}
        self.fallback_planner = fallback_planner or AgentPlanner()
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
        planner_cfg = self.config.get("agent", {}).get("planner", {})
        provider = str(planner_cfg.get("provider", "hybrid"))

        if provider == "rule":
            return self.fallback_planner.plan(user_text)

        try:
            decision = self._call_chain(
                user_text=user_text,
                history=history or [],
                memory_context=memory_context,
                style_instruction=style_instruction,
            )
            return self._normalize_decision(decision)
        except Exception as exc:
            if isinstance(exc, PlannerSafetyError):
                raise

            if str(planner_cfg.get("fallback", "rule")) == "rule" or provider == "hybrid":
                fallback = self.fallback_planner.plan(user_text)
                return PlanDecision(
                    decision_type=fallback.decision_type,
                    intent_type=fallback.intent_type,
                    risk_level=fallback.risk_level,
                    tool_name=fallback.tool_name,
                    tool_args=fallback.tool_args,
                    clarification_question=fallback.clarification_question,
                    reason=f"llm_planner_failed:{type(exc).__name__}; fallback:{fallback.reason}",
                )

            raise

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
