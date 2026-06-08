from __future__ import annotations

import time
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from moss.agent.graph_state import AgentGraphState
from moss.agent.llm_planner import parse_plan_decision
from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult
from moss.llm.langchain_adapter import RouterChatModel


class LangGraphReActRuntime:
    """
    LangGraph prebuilt ReAct runtime.

    The prebuilt graph is used for semantic tool-call selection. Tool execution
    still goes through MOSS ToolExecutor so confirmation, timeouts, logs and
    reward boundaries remain deterministic.
    """

    def __init__(self, host: Any):
        self.host = host
        react_cfg = host.config.get("agent", {}).get("react", {})
        self.max_tool_steps = int(react_cfg.get("max_tool_steps", 1))
        self.agent = self._build_agent()

    def invoke(self, state: AgentGraphState) -> AgentGraphState:
        start = float(state.get("start_time", time.monotonic()))
        user_text = state["user_text"]
        history = state.get("history", [])

        decision = self._react_decision(user_text=user_text, history=history)
        policy_decisions = self.host._select_policies(decision=decision, history=history)
        self.host._apply_policy_decisions(policy_decisions)
        decision = self.host._apply_vision_policy(decision, policy_decisions)
        decision = self.host._apply_clarify_policy(decision, policy_decisions)
        style_arm = policy_decisions.arm("style", self.host.style_policy.response_length)
        memory_context = self.host._build_memory_context(
            user_text,
            policy_decisions=policy_decisions,
        )

        tool_result: ToolResult | None = None
        error_type: str | None = None
        update_policy = True

        if decision.decision_type == "vision_call" and not self.host._vision_enabled():
            reply = "视觉功能当前未启用，无法打开摄像头。"
            error_type = "vision_disabled"
        elif decision.decision_type == "clarify":
            reply = self.host.response_builder.build_clarification(decision)
        else:
            if decision.needs_tool and self.max_tool_steps > 0:
                original_tool_decision = decision
                decision = self.host._apply_tool_policy(decision, policy_decisions)
                if decision.decision_type == "clarify":
                    self.host._remember_pending_tool_policy_confirmation(
                        session_id=state.get("session_id", "local"),
                        decision=original_tool_decision,
                        policy_decisions=policy_decisions,
                        style_arm=style_arm,
                        memory_context=memory_context,
                    )
                    error_type = "awaiting_confirmation"
                    update_policy = False
                elif decision.needs_tool:
                    tool_result = self.host.executor.execute(decision, confirmed=False)
                    self.host._remember_pending_confirmation_if_needed(
                        session_id=state.get("session_id", "local"),
                        decision=decision,
                        tool_result=tool_result,
                        policy_decisions=policy_decisions,
                        style_arm=style_arm,
                        memory_context=memory_context,
                    )
                    self.host._log_tool(
                        session_id=state.get("session_id", "local"),
                        turn_id=int(state.get("turn_id", 0)),
                        tool_result=tool_result,
                    )

            if decision.decision_type == "clarify":
                reply = self.host.response_builder.build_clarification(decision)
            elif tool_result is not None and tool_result.error_type == "confirmation_required":
                reply = self.host.response_builder.build_confirmation_request(decision)
            else:
                llm_user_text = self.host._build_llm_user_text(
                    user_text=user_text,
                    memory_context=memory_context,
                    decision=decision,
                    tool_result=tool_result,
                )
                reply = self.host._chat_with_policy(
                    user_text=self._with_react_trace(llm_user_text, decision, tool_result),
                    history=history or self.host.short_memory.history_messages(),
                    model_arm=policy_decisions.arm("model", "default"),
                )

        self.host._maybe_write_memory(user_text, history=history, tool_result=tool_result)
        self.host._record_turn(user_text, reply)
        reward_result = self.host._finalize_turn(
            session_id=state.get("session_id", "local"),
            turn_id=int(state.get("turn_id", 0)),
            user_text=user_text,
            reply=reply,
            decision=decision,
            tool_result=tool_result,
            memory_context=memory_context,
            style_arm=style_arm,
            policy_decisions=policy_decisions,
            start=start,
            error_type=error_type,
            update_policy=update_policy,
        )

        return {
            "decision": decision,
            "style_arm": style_arm,
            "policy_decisions": policy_decisions,
            "memory_context": memory_context,
            "tool_result": tool_result,
            "reply": reply,
            "reward_result": reward_result,
            "error_type": error_type,
            "update_policy": update_policy,
        }

    def _build_agent(self) -> Any:
        try:
            from langgraph.prebuilt import create_react_agent
        except ImportError as exc:
            raise RuntimeError(
                "缺少 langgraph 依赖，请先运行 python3 -m pip install -r requirements.txt"
            ) from exc

        tools = self.host.registry.as_langchain_tools()
        model = RouterChatModel(
            llm=self.host.llm,
            temperature=0.0,
            max_tokens=512,
            policy_arm="planner",
        ).bind_tools(tools)
        return create_react_agent(
            model=model,
            tools=tools,
            prompt=_react_planner_prompt(self.host.registry.list_tools()),
            interrupt_before=["tools"],
            version="v2",
            name="moss_react_planner",
        )

    def _react_decision(self, user_text: str, history: list[dict[str, str]]) -> PlanDecision:
        if self.max_tool_steps <= 0:
            return self.host._plan_turn(user_text=user_text, history=history)

        try:
            state = self.agent.invoke(
                {"messages": _messages_from_history(history, user_text)},
                {"recursion_limit": 3},
            )
            messages = state.get("messages", []) if isinstance(state, dict) else []
            last_ai = next(
                (message for message in reversed(messages) if isinstance(message, AIMessage)),
                None,
            )
            if last_ai and last_ai.tool_calls:
                return self._decision_from_tool_call(last_ai.tool_calls[0], user_text)
            if last_ai and str(last_ai.content).strip():
                try:
                    return self._validate_decision(parse_plan_decision(str(last_ai.content)))
                except Exception:
                    pass
                return PlanDecision(
                    decision_type="direct_answer",
                    intent_type="chat",
                    reason="langgraph_react:no_tool_call",
                )
        except Exception as exc:
            fallback = self.host._plan_turn(user_text=user_text, history=history)
            return PlanDecision(
                decision_type=fallback.decision_type,
                intent_type=fallback.intent_type,
                risk_level=fallback.risk_level,
                tool_name=fallback.tool_name,
                tool_args=fallback.tool_args,
                clarification_question=fallback.clarification_question,
                reason=f"langgraph_react_failed:{type(exc).__name__}; fallback:{fallback.reason}",
            )

        return self.host._plan_turn(user_text=user_text, history=history)

    def _validate_decision(self, decision: PlanDecision) -> PlanDecision:
        if decision.tool_name and not self.host.registry.has(decision.tool_name):
            raise ValueError(f"ReAct 选择了未注册工具: {decision.tool_name}")
        return decision

    def _decision_from_tool_call(self, call: dict[str, Any], user_text: str) -> PlanDecision:
        tool_name = str(call.get("name") or "")
        if not self.host.registry.has(tool_name):
            raise ValueError(f"ReAct 选择了未注册工具: {tool_name}")

        tool = self.host.registry.get(tool_name)
        risk_level = "medium" if getattr(tool, "has_side_effects", False) else "low"
        decision_type = "vision_call" if tool_name == "camera_describe" else "tool_call"
        return PlanDecision(
            decision_type=decision_type,
            intent_type=_intent_from_tool(tool_name),
            risk_level=risk_level,
            tool_name=tool_name,
            tool_args=call.get("args") if isinstance(call.get("args"), dict) else {},
            reason=f"langgraph_react_tool_call:{tool_name}",
        )

    @staticmethod
    def _with_react_trace(
        llm_user_text: str,
        decision: PlanDecision,
        tool_result: ToolResult | None,
    ) -> str:
        lines = [
            "请按 ReAct 风格使用以下结构化轨迹，但最终只给用户自然中文回复。",
            f"Reason: {decision.reason}",
            f"Act: {decision.tool_name or decision.decision_type}",
        ]
        if tool_result is not None:
            lines.append(
                "Observe: "
                f"success={tool_result.success}; "
                f"error_type={tool_result.error_type}; "
                f"result={tool_result.result}"
            )
        lines.append(llm_user_text)
        return "\n\n".join(lines)


def _messages_from_history(history: list[dict[str, str]], user_text: str) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for item in history[-6:]:
        role = item.get("role", "user")
        content = item.get("content", "")
        if role == "system":
            messages.append(SystemMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
        else:
            messages.append(HumanMessage(content=content))
    messages.append(HumanMessage(content=user_text))
    return messages


def _react_planner_prompt(tool_names: list[str]) -> str:
    return "\n".join(
        [
            "你是 MOSS 的 ReAct 工具规划器。",
            "你只负责判断当前用户输入是否需要调用工具；需要工具时返回 tool call，不需要工具时直接输出简短判断。",
            f"可用工具: {', '.join(tool_names)}。",
            "普通聊天、解释类问题不要调用工具。",
            "明确要求看、观察、识别当前画面时调用 camera_describe。",
            "明确要求记录内容时调用 note。",
            "要求提醒时调用 reminder。",
            "实时天气调用 weather。",
            "需要最新信息或联网查询时调用 web_search。",
            "问 MOSS 运行状态时调用 system_status。",
        ]
    )


def _intent_from_tool(tool_name: str) -> str:
    return {
        "camera_describe": "vision",
        "note": "note",
        "reminder": "reminder",
        "weather": "weather",
        "web_search": "web_search",
        "system_status": "system_status",
    }.get(tool_name, "other")
