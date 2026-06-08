from __future__ import annotations

import time
from typing import Any

from moss.agent.graph_state import AgentGraphState
from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult


class AgentReActRuntime:
    """
    ReAct-style Agent runtime.

    当前实现采用受控的 Reason -> Act -> Observe -> Final 形态：
    - Reason: 复用 LLMPlanner 输出结构化 PlanDecision。
    - Act: 最多执行一个受 guard 保护的工具调用。
    - Observe: 将 ToolResult 写回 LLM 上下文。
    - Final: 生成最终回复并复用日志、reward、policy 更新。

    它不是开放式无限 ReAct 循环，避免端侧主链路不可控。
    """

    def __init__(self, host: Any):
        self.host = host
        react_cfg = host.config.get("agent", {}).get("react", {})
        self.max_tool_steps = int(react_cfg.get("max_tool_steps", 1))

    def invoke(self, state: AgentGraphState) -> AgentGraphState:
        start = float(state.get("start_time", time.monotonic()))
        user_text = state["user_text"]
        history = state.get("history", [])

        try:
            decision = self.host._plan_turn(
                user_text=user_text,
                history=history,
                style_instruction=self.host.style_policy.instruction(),
            )
        except Exception as exc:
            decision = PlanDecision(
                decision_type="clarify",
                intent_type="unknown",
                clarification_question="我需要再确认一下你的需求。",
                reason=f"react_planner_error:{type(exc).__name__}",
            )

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

        self.host._maybe_write_memory(
            user_text,
            history=history,
            tool_result=tool_result,
        )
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
