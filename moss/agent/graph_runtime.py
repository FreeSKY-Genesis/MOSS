from __future__ import annotations

from typing import Any, Literal

from moss.agent.executor import ToolExecutor
from moss.agent.graph_state import AgentGraphState
from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult


RouteName = Literal["clarify", "vision_disabled", "execute_tool", "direct_answer"]
AfterToolRouteName = Literal["clarify", "direct_answer"]


class AgentGraphRuntime:
    """
    LangGraph 编排层。

    它只负责 Agent turn 内部状态流转；音频、STT、TTS 和硬件主循环仍由
    moss.main 管理。
    """

    def __init__(self, host: Any):
        self.host = host
        self.executor = ToolExecutor(host.registry)
        self.graph = self._build_graph()

    def invoke(self, state: AgentGraphState) -> AgentGraphState:
        return self.graph.invoke(state)

    def _build_graph(self) -> Any:
        try:
            from langgraph.graph import END, START, StateGraph
        except ImportError as exc:
            raise RuntimeError(
                "缺少 langgraph 依赖，请先运行 python3 -m pip install -r requirements.txt"
            ) from exc

        graph = StateGraph(AgentGraphState)

        graph.add_node("load_memory", self._load_memory)
        graph.add_node("plan", self._plan)
        graph.add_node("apply_style", self._apply_style)
        graph.add_node("clarify", self._clarify)
        graph.add_node("vision_disabled", self._vision_disabled)
        graph.add_node("execute_tool", self._execute_tool)
        graph.add_node("direct_answer", self._direct_answer)
        graph.add_node("finalize", self._finalize)

        graph.add_edge(START, "plan")
        graph.add_edge("plan", "apply_style")
        graph.add_edge("apply_style", "load_memory")
        graph.add_conditional_edges(
            "load_memory",
            self._route,
            {
                "clarify": "clarify",
                "vision_disabled": "vision_disabled",
                "execute_tool": "execute_tool",
                "direct_answer": "direct_answer",
            },
        )
        graph.add_edge("clarify", "finalize")
        graph.add_edge("vision_disabled", "finalize")
        graph.add_conditional_edges(
            "execute_tool",
            self._route_after_tool,
            {
                "clarify": "clarify",
                "direct_answer": "direct_answer",
            },
        )
        graph.add_edge("direct_answer", "finalize")
        graph.add_edge("finalize", END)

        return graph.compile()

    def _load_memory(self, state: AgentGraphState) -> AgentGraphState:
        user_text = state["user_text"]
        return {
            "memory_context": self.host._build_memory_context(
                user_text,
                policy_decisions=state.get("policy_decisions"),
            ),
        }

    def _plan(self, state: AgentGraphState) -> AgentGraphState:
        try:
            decision = self.host._plan_turn(
                user_text=state["user_text"],
                history=state.get("history", []),
                memory_context=state.get("memory_context", ""),
                style_instruction=self.host.style_policy.instruction(),
            )
        except Exception as exc:
            decision = PlanDecision(
                decision_type="clarify",
                intent_type="unknown",
                clarification_question="我需要再确认一下你的需求。",
                reason=f"planner_error:{type(exc).__name__}",
            )

        return {"decision": decision}

    def _apply_style(self, state: AgentGraphState) -> AgentGraphState:
        decision = state["decision"]
        policy_decisions = self.host._select_policies(
            decision=decision,
            history=state.get("history", []),
        )
        self.host._apply_policy_decisions(policy_decisions)
        decision = self.host._apply_vision_policy(decision, policy_decisions)
        decision = self.host._apply_clarify_policy(decision, policy_decisions)
        style_arm = policy_decisions.arm("style", self.host.style_policy.response_length)

        return {
            "decision": decision,
            "style_arm": style_arm,
            "style_instruction": self.host.style_policy.instruction(),
            "policy_decisions": policy_decisions,
        }

    def _route(self, state: AgentGraphState) -> RouteName:
        decision = state["decision"]

        if decision.decision_type == "clarify":
            return "clarify"

        if decision.decision_type == "vision_call" and not self.host._vision_enabled():
            return "vision_disabled"

        if decision.needs_tool:
            return "execute_tool"

        return "direct_answer"

    def _route_after_tool(self, state: AgentGraphState) -> AfterToolRouteName:
        decision = state["decision"]
        if decision.decision_type == "clarify":
            return "clarify"
        return "direct_answer"

    def _clarify(self, state: AgentGraphState) -> AgentGraphState:
        decision = state["decision"]
        return {
            "reply": self.host.response_builder.build_clarification(decision),
        }

    def _vision_disabled(self, state: AgentGraphState) -> AgentGraphState:
        return {
            "reply": "视觉功能当前未启用，无法打开摄像头。",
            "error_type": "vision_disabled",
        }

    def _execute_tool(self, state: AgentGraphState) -> AgentGraphState:
        decision = self.host._apply_tool_policy(
            state["decision"],
            state.get("policy_decisions") or self.host._select_policies(
                state["decision"],
                history=state.get("history", []),
            ),
        )
        if decision.decision_type == "clarify":
            self.host._remember_pending_tool_policy_confirmation(
                session_id=state.get("session_id", "local"),
                decision=state["decision"],
                policy_decisions=state.get("policy_decisions"),
                style_arm=state.get("style_arm", self.host.style_policy.response_length),
                memory_context=state.get("memory_context", ""),
            )
            return {
                "decision": decision,
                "tool_result": None,
                "error_type": "awaiting_confirmation",
                "update_policy": False,
            }
        if not decision.needs_tool:
            return {"decision": decision, "tool_result": None}

        tool_result = self._execute_langchain_tool(decision)
        self.host._remember_pending_confirmation_if_needed(
            session_id=state.get("session_id", "local"),
            decision=decision,
            tool_result=tool_result,
            policy_decisions=state.get("policy_decisions"),
            style_arm=state.get("style_arm", self.host.style_policy.response_length),
            memory_context=state.get("memory_context", ""),
        )
        self.host._log_tool(
            session_id=state.get("session_id", "local"),
            turn_id=int(state.get("turn_id", 0)),
            tool_result=tool_result,
        )
        return {"decision": decision, "tool_result": tool_result}

    def _execute_langchain_tool(self, decision: Any) -> ToolResult:
        return self.executor.execute(decision, confirmed=False)

    def _direct_answer(self, state: AgentGraphState) -> AgentGraphState:
        llm_user_text = self.host._build_llm_user_text(
            user_text=state["user_text"],
            memory_context=state.get("memory_context", ""),
            decision=state["decision"],
            tool_result=state.get("tool_result"),
        )
        tool_result = state.get("tool_result")
        if isinstance(tool_result, ToolResult) and tool_result.error_type == "confirmation_required":
            return {
                "llm_user_text": llm_user_text,
                "reply": self.host.response_builder.build_confirmation_request(state["decision"]),
            }

        reply = self.host._chat_with_policy(
            user_text=llm_user_text,
            history=state.get("history", []) or self.host.short_memory.history_messages(),
            model_arm=state.get("policy_decisions").arm("model", "default")
            if state.get("policy_decisions")
            else "default",
        )

        return {
            "llm_user_text": llm_user_text,
            "reply": reply,
        }

    def _finalize(self, state: AgentGraphState) -> AgentGraphState:
        reply = state.get("reply", "")
        tool_result = state.get("tool_result")

        self.host._maybe_write_memory(
            state["user_text"],
            history=state.get("history", []),
            tool_result=tool_result if isinstance(tool_result, ToolResult) else None,
        )
        self.host._record_turn(state["user_text"], reply)

        reward_result = self.host._finalize_turn(
            session_id=state.get("session_id", "local"),
            turn_id=int(state.get("turn_id", 0)),
            user_text=state["user_text"],
            reply=reply,
            decision=state["decision"],
            tool_result=tool_result if isinstance(tool_result, ToolResult) else None,
            memory_context=state.get("memory_context", ""),
            style_arm=state.get("style_arm", self.host.style_policy.response_length),
            policy_decisions=state.get("policy_decisions"),
            start=float(state.get("start_time", 0.0)),
            error_type=state.get("error_type"),
            update_policy=bool(state.get("update_policy", True)),
        )

        return {"reward_result": reward_result}
