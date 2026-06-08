from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any, Dict, List

from moss.agent.executor import ToolExecutor
from moss.agent.graph_runtime import AgentGraphRuntime
from moss.agent.graph_state import AgentGraphState
from moss.agent.guardrails import InputGuardrails
from moss.agent.llm_planner import LLMPlanner
from moss.agent.memory_extractor import LLMMemoryExtractor
from moss.agent.planner import AgentPlanner, PlanDecision
from moss.agent.react_runtime import AgentReActRuntime
from moss.agent.response_builder import ResponseBuilder
from moss.agent.style_policy import StylePolicy
from moss.agent.tools.base import ToolResult
from moss.agent.tools.camera_describe import CameraDescribeTool
from moss.agent.tools.note import NoteTool
from moss.agent.tools.registry import ToolRegistry
from moss.agent.tools.reminder import ReminderTool
from moss.agent.tools.system_status import SystemStatusTool
from moss.agent.tools.weather import WeatherTool
from moss.agent.tools.web_search import WebSearchTool
from moss.evolve.bandit import EpsilonGreedyBandit
from moss.evolve.feedback import classify_explicit_feedback
from moss.evolve.policy_manager import PolicyTurnDecisions, RLPolicyManager
from moss.evolve.reward_engine import RewardEngine, RewardInput, RewardResult
from moss.logging import EventLogger, ToolLogEvent, TurnLogEvent
from moss.llm.router import LLMRouter
from moss.memory.long_memory import LongMemory
from moss.memory.preference_memory import PreferenceMemory
from moss.memory.short_memory import ShortMemory
from moss.memory.store import JsonlMemoryStore
from moss.memory.summarizer import LLMSessionSummarizer, load_session_summary_config
from moss.utils.config import resolve_project_path
from moss.vision.camera import CameraClient
from moss.vision.image_preprocess import ImagePreprocessor
from moss.vision.vlm import VLMClient


@dataclass(frozen=True)
class AgentTurnResult:
    reply: str
    decision: PlanDecision
    tool_result: ToolResult | None = None
    memory_context: str = ""
    reward_result: RewardResult | None = None
    style_arm: str = "balanced"
    policy_decisions: PolicyTurnDecisions | None = None


@dataclass(frozen=True)
class PendingToolConfirmation:
    decision: PlanDecision
    policy_decisions: PolicyTurnDecisions | None
    style_arm: str
    memory_context: str
    created_at: float


class AgentController:
    def __init__(
        self,
        project_root: Path,
        config: Dict[str, Any],
        llm: LLMRouter,
        short_memory: ShortMemory | None = None,
    ):
        self.project_root = Path(project_root)
        self.config = config
        summary_cfg = _summary_config(config)
        self.llm = llm
        self.short_memory = short_memory or ShortMemory(
            max_turns=int(config.get("dev", {}).get("runtime", {}).get("max_turns", 8)),
            summary_enabled=summary_cfg["enabled"],
            summary_trigger_turns=summary_cfg["trigger_turns"],
            summary_trigger_chars=summary_cfg["trigger_chars"],
            summary_keep_recent_turns=summary_cfg["keep_recent_turns"],
            summary_max_chars=summary_cfg["max_chars"],
        )
        self.summary_fail_open = summary_cfg["fail_open"]
        self.summarizer = (
            LLMSessionSummarizer(
                llm=self.llm,
                temperature=summary_cfg["temperature"],
                max_tokens=summary_cfg["max_tokens"],
            )
            if summary_cfg["enabled"]
            else None
        )

        self.rule_planner = AgentPlanner()
        self.planner = self.rule_planner
        self.response_builder = ResponseBuilder()
        self.guardrails = InputGuardrails(config)
        self.style_policy = StylePolicy(**config.get("agent", {}).get("style", {}))
        self.memory_enabled = bool(config.get("agent", {}).get("memory", {}).get("enabled", True))
        self.logger = EventLogger(project_root=self.project_root, config=config)
        self.reward_enabled = bool(config.get("rewards", {}).get("rewards", {}).get("enabled", False))
        self.reward_engine = RewardEngine.from_config(config)
        self.bandit_enabled = bool(config.get("rewards", {}).get("bandit", {}).get("enabled", False))
        self.bandit = EpsilonGreedyBandit.from_config(self.project_root, config)
        self.policy_manager = RLPolicyManager(self.project_root, config)

        memory_cfg = config.get("agent", {}).get("memory", {})
        memory_path = resolve_project_path(
            self.project_root,
            memory_cfg.get("path", "data/memory/memory.jsonl"),
        )
        self.memory_store = JsonlMemoryStore(memory_path)
        self.long_memory = LongMemory(self.memory_store)
        self.preference_memory = PreferenceMemory(self.memory_store)
        self.memory_extractor = LLMMemoryExtractor(llm=self.llm, config=config)

        self.registry = build_default_registry(self.project_root, config)
        self.executor = ToolExecutor(self.registry)
        self.pending_confirmations: dict[str, PendingToolConfirmation] = {}
        self.confirmation_ttl_seconds = int(
            config.get("agent", {}).get("agent", {}).get("confirmation_ttl_seconds", 120)
        )
        self.llm_planner = LLMPlanner(
            llm=self.llm,
            registry=self.registry,
            config=config,
            fallback_planner=self.rule_planner,
        )
        self.runtime = str(config.get("agent", {}).get("agent", {}).get("runtime", "langgraph"))
        self.graph_runtime = AgentGraphRuntime(self) if self.runtime == "langgraph" else None
        self.react_runtime = AgentReActRuntime(self) if self.runtime == "react" else None

    def handle_turn(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        session_id: str = "local",
        turn_id: int = 0,
    ) -> AgentTurnResult:
        active_history = self._history_or_short_memory(history)
        pending_result = self._handle_pending_confirmation(
            user_text=user_text,
            history=active_history,
            session_id=session_id,
            turn_id=turn_id,
        )
        if pending_result is not None:
            return pending_result

        if self.graph_runtime is not None or self.react_runtime is not None:
            return self._handle_turn_runtime(
                user_text=user_text,
                history=active_history,
                session_id=session_id,
                turn_id=turn_id,
            )

        return self._handle_turn_legacy(
            user_text=user_text,
            history=active_history,
            session_id=session_id,
            turn_id=turn_id,
        )

    def _handle_turn_runtime(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        session_id: str = "local",
        turn_id: int = 0,
    ) -> AgentTurnResult:
        state: AgentGraphState = {
            "user_text": user_text,
            "history": history or self.short_memory.history_messages(),
            "session_id": session_id,
            "turn_id": turn_id,
            "start_time": time.monotonic(),
        }
        runtime = self.graph_runtime or self.react_runtime
        assert runtime is not None
        result_state = runtime.invoke(state)

        return AgentTurnResult(
            reply=result_state.get("reply", ""),
            decision=result_state["decision"],
            tool_result=result_state.get("tool_result"),
            memory_context=result_state.get("memory_context", ""),
            reward_result=result_state.get("reward_result"),
            style_arm=result_state.get("style_arm", self.style_policy.response_length),
            policy_decisions=result_state.get("policy_decisions"),
        )

    def _handle_turn_legacy(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        session_id: str = "local",
        turn_id: int = 0,
    ) -> AgentTurnResult:
        start = time.monotonic()
        active_history = history or self.short_memory.history_messages()
        try:
            decision = self._plan_turn(user_text=user_text, history=active_history)
        except Exception as exc:
            decision = PlanDecision(
                decision_type="clarify",
                intent_type="unknown",
                clarification_question="我需要再确认一下你的需求。",
                reason=f"planner_error:{type(exc).__name__}",
            )
        policy_decisions = self._select_policies(
            decision=decision,
            history=active_history,
        )
        self._apply_policy_decisions(policy_decisions)
        decision = self._apply_vision_policy(decision, policy_decisions)
        decision = self._apply_clarify_policy(decision, policy_decisions)
        style_arm = policy_decisions.arm("style", self.style_policy.response_length)

        if decision.decision_type == "vision_call" and not self._vision_enabled():
            reply = "视觉功能当前未启用，无法打开摄像头。"
            self._record_turn(user_text, reply)
            reward_result = self._finalize_turn(
                session_id=session_id,
                turn_id=turn_id,
                user_text=user_text,
                reply=reply,
                decision=decision,
                tool_result=None,
                memory_context="",
                style_arm=style_arm,
                policy_decisions=policy_decisions,
                start=start,
                error_type="vision_disabled",
            )
            return AgentTurnResult(
                reply=reply,
                decision=decision,
                reward_result=reward_result,
                style_arm=style_arm,
                policy_decisions=policy_decisions,
            )

        if decision.decision_type == "clarify":
            reply = self.response_builder.build_clarification(decision)
            self._record_turn(user_text, reply)
            reward_result = self._finalize_turn(
                session_id=session_id,
                turn_id=turn_id,
                user_text=user_text,
                reply=reply,
                decision=decision,
                tool_result=None,
                memory_context="",
                style_arm=style_arm,
                policy_decisions=policy_decisions,
                start=start,
            )
            return AgentTurnResult(
                reply=reply,
                decision=decision,
                reward_result=reward_result,
                style_arm=style_arm,
                policy_decisions=policy_decisions,
            )

        tool_result: ToolResult | None = None
        if decision.needs_tool:
            original_tool_decision = decision
            decision = self._apply_tool_policy(decision, policy_decisions)
            if decision.decision_type == "clarify":
                memory_context = self._build_memory_context(
                    user_text,
                    policy_decisions=policy_decisions,
                )
                self._remember_pending_tool_policy_confirmation(
                    session_id=session_id,
                    decision=original_tool_decision,
                    policy_decisions=policy_decisions,
                    style_arm=style_arm,
                    memory_context=memory_context,
                )
                reply = self.response_builder.build_clarification(decision)
                self._record_turn(user_text, reply)
                reward_result = self._finalize_turn(
                    session_id=session_id,
                    turn_id=turn_id,
                    user_text=user_text,
                    reply=reply,
                    decision=decision,
                    tool_result=None,
                    memory_context="",
                    style_arm=style_arm,
                    policy_decisions=policy_decisions,
                    start=start,
                    error_type="awaiting_confirmation",
                    update_policy=False,
                )
                return AgentTurnResult(
                    reply=reply,
                    decision=decision,
                    memory_context=memory_context,
                    reward_result=reward_result,
                    style_arm=style_arm,
                    policy_decisions=policy_decisions,
                )

            if decision.needs_tool:
                tool_result = self.executor.execute(decision, confirmed=False)
                self._log_tool(session_id=session_id, turn_id=turn_id, tool_result=tool_result)

        memory_context = self._build_memory_context(user_text, policy_decisions=policy_decisions)
        self._remember_pending_confirmation_if_needed(
            session_id=session_id,
            decision=decision,
            tool_result=tool_result,
            policy_decisions=policy_decisions,
            style_arm=style_arm,
            memory_context=memory_context,
        )
        llm_user_text = self._build_llm_user_text(
            user_text=user_text,
            memory_context=memory_context,
            decision=decision,
            tool_result=tool_result,
        )

        if tool_result is not None and tool_result.error_type == "confirmation_required":
            reply = self.response_builder.build_confirmation_request(decision)
        else:
            reply = self._chat_with_policy(
                user_text=llm_user_text,
                history=active_history,
                model_arm=policy_decisions.arm("model", "default"),
            )

        self._maybe_write_memory(
            user_text,
            history=active_history,
            tool_result=tool_result,
        )
        self._record_turn(user_text, reply)
        reward_result = self._finalize_turn(
            session_id=session_id,
            turn_id=turn_id,
            user_text=user_text,
            reply=reply,
            decision=decision,
            tool_result=tool_result,
            memory_context=memory_context,
            style_arm=style_arm,
            policy_decisions=policy_decisions,
            start=start,
        )

        return AgentTurnResult(
            reply=reply,
            decision=decision,
            tool_result=tool_result,
            memory_context=memory_context,
            reward_result=reward_result,
            style_arm=style_arm,
            policy_decisions=policy_decisions,
        )

    def _handle_pending_confirmation(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None,
        session_id: str,
        turn_id: int,
    ) -> AgentTurnResult | None:
        active_history = history or self.short_memory.history_messages()
        pending = self.pending_confirmations.get(session_id)
        if pending is None:
            return None

        if time.monotonic() - pending.created_at > self.confirmation_ttl_seconds:
            self.pending_confirmations.pop(session_id, None)
            if _is_confirmation_text(user_text):
                return self._finalize_pending_message(
                    user_text=user_text,
                    reply="上一个待确认操作已经超时，我没有执行。请重新提出需要执行的操作。",
                    session_id=session_id,
                    turn_id=turn_id,
                    pending=pending,
                    reason="pending_confirmation_expired",
                )
            return None

        if _is_cancel_confirmation_text(user_text):
            self.pending_confirmations.pop(session_id, None)
            return self._finalize_pending_message(
                user_text=user_text,
                reply="已取消上一个待确认操作，不会执行。",
                session_id=session_id,
                turn_id=turn_id,
                pending=pending,
                reason="pending_confirmation_cancelled",
            )

        if not _is_confirmation_text(user_text):
            self.pending_confirmations.pop(session_id, None)
            return None

        self.pending_confirmations.pop(session_id, None)
        start = time.monotonic()
        tool_result = self.executor.execute(pending.decision, confirmed=True)
        self._log_tool(
            session_id=session_id,
            turn_id=turn_id,
            tool_result=tool_result,
        )
        llm_user_text = self._build_llm_user_text(
            user_text=user_text,
            memory_context=pending.memory_context,
            decision=pending.decision,
            tool_result=tool_result,
        )
        reply = self._chat_with_policy(
            user_text=llm_user_text,
            history=active_history,
            model_arm=(pending.policy_decisions or PolicyTurnDecisions()).arm("model", "default"),
        )
        self._maybe_write_memory(
            user_text,
            history=active_history,
            tool_result=tool_result,
        )
        self._record_turn(user_text, reply)
        reward_result = self._finalize_turn(
            session_id=session_id,
            turn_id=turn_id,
            user_text=user_text,
            reply=reply,
            decision=pending.decision,
            tool_result=tool_result,
            memory_context=pending.memory_context,
            style_arm=pending.style_arm,
            policy_decisions=pending.policy_decisions,
            start=start,
        )
        return AgentTurnResult(
            reply=reply,
            decision=pending.decision,
            tool_result=tool_result,
            memory_context=pending.memory_context,
            reward_result=reward_result,
            style_arm=pending.style_arm,
            policy_decisions=pending.policy_decisions,
        )

    def _finalize_pending_message(
        self,
        user_text: str,
        reply: str,
        session_id: str,
        turn_id: int,
        pending: PendingToolConfirmation,
        reason: str,
    ) -> AgentTurnResult:
        start = time.monotonic()
        decision = PlanDecision(
            decision_type="direct_answer",
            intent_type="confirmation",
            risk_level="low",
            reason=reason,
        )
        self._record_turn(user_text, reply)
        reward_result = self._finalize_turn(
            session_id=session_id,
            turn_id=turn_id,
            user_text=user_text,
            reply=reply,
            decision=decision,
            tool_result=None,
            memory_context=pending.memory_context,
            style_arm=pending.style_arm,
            policy_decisions=pending.policy_decisions,
            start=start,
            error_type=reason,
            update_policy=False,
        )
        return AgentTurnResult(
            reply=reply,
            decision=decision,
            reward_result=reward_result,
            style_arm=pending.style_arm,
            policy_decisions=pending.policy_decisions,
        )

    def _remember_pending_confirmation_if_needed(
        self,
        session_id: str,
        decision: PlanDecision,
        tool_result: ToolResult | None,
        policy_decisions: PolicyTurnDecisions | None,
        style_arm: str,
        memory_context: str,
    ) -> None:
        if tool_result is None or tool_result.error_type != "confirmation_required":
            return

        self.pending_confirmations[session_id] = PendingToolConfirmation(
            decision=decision,
            policy_decisions=policy_decisions,
            style_arm=style_arm,
            memory_context=memory_context,
            created_at=time.monotonic(),
        )

    def _remember_pending_tool_policy_confirmation(
        self,
        session_id: str,
        decision: PlanDecision,
        policy_decisions: PolicyTurnDecisions | None,
        style_arm: str,
        memory_context: str,
    ) -> None:
        if not decision.needs_tool:
            return

        self.pending_confirmations[session_id] = PendingToolConfirmation(
            decision=decision,
            policy_decisions=policy_decisions,
            style_arm=style_arm,
            memory_context=memory_context,
            created_at=time.monotonic(),
        )

    def _build_memory_context(
        self,
        user_text: str,
        policy_decisions: PolicyTurnDecisions | None = None,
    ) -> str:
        if not self.memory_enabled:
            return ""

        memory_arm = (policy_decisions or PolicyTurnDecisions()).arm(
            "memory",
            self.policy_manager.default_arm("memory", "use_all"),
        )
        if memory_arm == "no_memory":
            return ""

        include_facts = memory_arm in {"use_facts", "use_all"}
        include_preferences = memory_arm in {"use_preferences", "use_all"}

        facts = self.long_memory.recall(query="", limit=3) if include_facts else []
        preferences = self.preference_memory.recall(query="", limit=3) if include_preferences else []
        lines: list[str] = []

        if facts:
            lines.append("长期事实记忆：")
            lines.extend(f"- {item.content}" for item in facts)

        if preferences:
            lines.append("用户偏好记忆：")
            lines.extend(f"- {item.content}" for item in preferences)

        return "\n".join(lines)

    def _build_llm_user_text(
        self,
        user_text: str,
        memory_context: str,
        decision: PlanDecision,
        tool_result: ToolResult | None,
    ) -> str:
        sections = [
            self.style_policy.instruction(),
        ]

        if memory_context:
            sections.append(
                "以下记忆仅作参考；如果和用户当前明确指令冲突，以当前指令为准。\n"
                f"{memory_context}"
            )

        if tool_result is not None:
            sections.append(self.response_builder.build_tool_context(decision, tool_result))

        sections.append(f"用户当前输入：{user_text}")

        return "\n\n".join(section for section in sections if section)

    def _chat_with_policy(
        self,
        user_text: str,
        history: List[Dict[str, str]],
        model_arm: str,
    ) -> str:
        try:
            return self.llm.chat(
                user_text=user_text,
                history=history,
                policy_arm=model_arm,
            )
        except TypeError as exc:
            if "policy_arm" not in str(exc):
                raise
            return self.llm.chat(user_text=user_text, history=history)

    def _history_or_short_memory(
        self,
        history: List[Dict[str, str]] | None = None,
    ) -> List[Dict[str, str]]:
        if history:
            return history

        return self.short_memory.history_messages()

    def _maybe_write_memory(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        tool_result: ToolResult | None = None,
    ) -> None:
        if not self.memory_enabled:
            return

        try:
            decision = self.memory_extractor.extract(
                user_text,
                history=history or [],
                allow_tool_turn=tool_result is not None,
            )
            if not decision.should_write:
                return

            if decision.kind == "fact":
                self.long_memory.remember_fact(decision.content, source="llm_explicit")
                return

            if decision.kind == "preference":
                self.preference_memory.remember(decision.content, source="llm_explicit")
        except ValueError:
            return

    def _record_turn(self, user_text: str, reply: str) -> None:
        self.short_memory.add_user(user_text)
        self.short_memory.add_assistant(reply)
        self._summarize_short_memory_if_needed()

    def _summarize_short_memory_if_needed(self) -> None:
        if self.summarizer is None or not self.short_memory.should_summarize():
            return

        try:
            self.short_memory.summarize_if_needed(self.summarizer.summarize_messages)
        except Exception:
            if not self.summary_fail_open:
                raise
            self.short_memory.trim_to_recent_window()

    def _vision_enabled(self) -> bool:
        return bool(self.config.get("vision", {}).get("vision", {}).get("enabled", False))

    def _select_policies(
        self,
        decision: PlanDecision,
        history: List[Dict[str, str]] | None = None,
    ) -> PolicyTurnDecisions:
        if self.policy_manager.enabled:
            return self.policy_manager.select_for_turn(
                intent_type=decision.intent_type,
                risk_level=decision.risk_level,
                vision_needed=decision.decision_type == "vision_call",
                history_len=len(history or []),
            )

        style_arm = self._select_style_arm(decision)
        decisions = PolicyTurnDecisions()
        if self.bandit_enabled:
            from moss.evolve.policy_manager import PolicyDecision

            decisions.decisions["style"] = PolicyDecision(
                policy_name="style",
                arm=style_arm,
                reason="legacy_style_bandit",
                values={},
                context_key="global",
                explored=False,
            )
        return decisions

    def _select_style_arm(self, decision: PlanDecision) -> str:
        if not self.bandit_enabled:
            return self.style_policy.response_length

        return self.bandit.select(risk_level=decision.risk_level).arm

    def _apply_policy_decisions(self, decisions: PolicyTurnDecisions) -> None:
        style_arm = decisions.arm("style", self.style_policy.response_length)
        proactive_arm = decisions.arm("proactive", self.style_policy.proactive_level)
        self._set_style_policy(style_arm=style_arm, proactive_level=proactive_arm)

    def _set_style_policy(self, style_arm: str, proactive_level: str) -> None:
        self.style_policy = StylePolicy(
            response_length=style_arm,
            proactive_level=proactive_level,
        )

    def _apply_tool_policy(
        self,
        decision: PlanDecision,
        policy_decisions: PolicyTurnDecisions | None,
    ) -> PlanDecision:
        tool_arm = (policy_decisions or PolicyTurnDecisions()).arm("tool", "planner")
        if tool_arm == "tool_minimal" and decision.tool_name in {
            "weather",
            "web_search",
            "camera_describe",
        }:
            return PlanDecision(
                decision_type="clarify",
                intent_type=decision.intent_type,
                risk_level=decision.risk_level,
                clarification_question="这个请求需要调用外部或感知工具。你希望我现在调用吗？",
                reason=f"tool_policy:{tool_arm}; original:{decision.reason}",
            )

        if tool_arm in {"ask_first", "tool_safe"} and decision.risk_level == "low":
            requires_extra_confirm = tool_arm == "ask_first"
            if tool_arm == "tool_safe" and decision.tool_name:
                try:
                    tool = self.registry.get(decision.tool_name)
                    requires_extra_confirm = bool(getattr(tool, "has_side_effects", False))
                except KeyError:
                    requires_extra_confirm = True

            if not requires_extra_confirm:
                return decision

            return PlanDecision(
                decision_type=decision.decision_type,
                intent_type=decision.intent_type,
                risk_level="high",
                tool_name=decision.tool_name,
                tool_args=decision.tool_args,
                clarification_question=decision.clarification_question,
                reason=f"tool_policy:{tool_arm}; original:{decision.reason}",
            )

        return decision

    def _apply_clarify_policy(
        self,
        decision: PlanDecision,
        policy_decisions: PolicyTurnDecisions | None,
    ) -> PlanDecision:
        clarify_arm = (policy_decisions or PolicyTurnDecisions()).arm("clarify", "planner")
        if clarify_arm == "direct_when_low_risk" and decision.decision_type == "clarify":
            if decision.risk_level == "low":
                return PlanDecision(
                    decision_type="direct_answer",
                    intent_type=decision.intent_type,
                    risk_level=decision.risk_level,
                    reason=f"clarify_policy:{clarify_arm}; original:{decision.reason}",
                )

        if clarify_arm == "ask_when_uncertain" and decision.decision_type == "direct_answer":
            if decision.intent_type in {"unknown", "other"}:
                return PlanDecision(
                    decision_type="clarify",
                    intent_type=decision.intent_type,
                    risk_level=decision.risk_level,
                    clarification_question="我需要再确认一下你的需求。",
                    reason=f"clarify_policy:{clarify_arm}; original:{decision.reason}",
                )

        return decision

    def _apply_vision_policy(
        self,
        decision: PlanDecision,
        policy_decisions: PolicyTurnDecisions | None,
    ) -> PlanDecision:
        if decision.decision_type != "vision_call":
            vision_arm = (policy_decisions or PolicyTurnDecisions()).arm("vision", "planner_only")
            if vision_arm == "prefer_vision" and decision.intent_type == "vision":
                return PlanDecision(
                    decision_type="vision_call",
                    intent_type=decision.intent_type,
                    risk_level=decision.risk_level,
                    tool_name="camera_describe",
                    tool_args={"prompt": "请描述当前摄像头画面。"},
                    reason=f"vision_policy:{vision_arm}; original:{decision.reason}",
                )
            return decision

        vision_arm = (policy_decisions or PolicyTurnDecisions()).arm("vision", "planner_only")
        if vision_arm == "ask_before_vision":
            return PlanDecision(
                decision_type="clarify",
                intent_type=decision.intent_type,
                risk_level=decision.risk_level,
                clarification_question="你希望我现在打开摄像头看一眼吗？",
                reason=f"vision_policy:{vision_arm}; original:{decision.reason}",
            )
        if vision_arm == "no_vision":
            return PlanDecision(
                decision_type="direct_answer",
                intent_type=decision.intent_type,
                risk_level=decision.risk_level,
                reason=f"vision_policy:{vision_arm}; original:{decision.reason}",
            )

        return decision

    def _plan_turn(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        memory_context: str = "",
        style_instruction: str = "",
    ) -> PlanDecision:
        guardrail = self.guardrails.check(user_text)
        if not guardrail.allowed:
            return PlanDecision(
                decision_type="clarify",
                intent_type="blocked",
                risk_level=guardrail.risk_level,
                clarification_question="这个请求可能包含敏感信息，我不能继续处理。请去掉密钥、密码或令牌后再说。",
                reason=f"guardrail:{guardrail.reason}",
            )

        planner_cfg = self.config.get("agent", {}).get("planner", {})
        provider = str(planner_cfg.get("provider", "hybrid"))

        if provider == "rule":
            decision = self.rule_planner.plan(user_text)
        else:
            decision = self.llm_planner.plan(
                user_text=user_text,
                history=history or [],
                memory_context=memory_context,
                style_instruction=style_instruction,
            )

        if guardrail.action == "require_confirmation" and decision.risk_level == "low":
            return PlanDecision(
                decision_type=decision.decision_type,
                intent_type=decision.intent_type,
                risk_level="high",
                tool_name=decision.tool_name,
                tool_args=decision.tool_args,
                clarification_question=decision.clarification_question,
                reason=f"guardrail:{guardrail.reason}; original:{decision.reason}",
            )

        return decision

    def _finalize_turn(
        self,
        session_id: str,
        turn_id: int,
        user_text: str,
        reply: str,
        decision: PlanDecision,
        tool_result: ToolResult | None,
        memory_context: str,
        style_arm: str,
        policy_decisions: PolicyTurnDecisions | None,
        start: float,
        error_type: str | None = None,
        update_policy: bool = True,
    ) -> RewardResult | None:
        latency_ms = int((time.monotonic() - start) * 1000)
        tool_success = tool_result.success if tool_result is not None else None
        awaiting_confirmation = (
            tool_result is not None and tool_result.error_type == "confirmation_required"
        )
        tool_success = None if awaiting_confirmation else tool_success
        final_error_type = error_type or (
            "awaiting_confirmation"
            if awaiting_confirmation
            else tool_result.error_type
            if tool_result and not tool_result.success
            else None
        )
        success = final_error_type is None

        self.logger.log_turn(
            TurnLogEvent(
                schema_version=self.logger.schema_version,
                session_id=session_id,
                turn_id=turn_id,
                user_text=user_text,
                reply_text=reply,
                intent_type=decision.intent_type,
                decision_type=decision.decision_type,
                tool_name=decision.tool_name,
                tool_success=tool_success,
                error_type=final_error_type,
                latency_ms=latency_ms,
                style_arm=style_arm,
                memory_arm=(policy_decisions or PolicyTurnDecisions()).arm("memory", "use_all"),
                vision_arm=(policy_decisions or PolicyTurnDecisions()).arm("vision", "planner_only"),
                model_arm=(policy_decisions or PolicyTurnDecisions()).arm("model", "default"),
                tool_arm=(policy_decisions or PolicyTurnDecisions()).arm("tool", "planner"),
                clarify_arm=(policy_decisions or PolicyTurnDecisions()).arm("clarify", "planner"),
                proactive_arm=(policy_decisions or PolicyTurnDecisions()).arm("proactive", "low"),
                explicit_feedback=classify_explicit_feedback(user_text),
                policy_decisions=(policy_decisions or PolicyTurnDecisions()).to_log_dict(),
                memory_used=bool(memory_context),
            )
        )

        if awaiting_confirmation or not update_policy or not self.reward_enabled:
            return None

        reward_result = self.reward_engine.score(
            RewardInput(
                session_id=session_id,
                turn_id=turn_id,
                success=success,
                latency_ms=latency_ms,
                tool_success=tool_success,
                error_type=final_error_type,
                memory_used=bool(memory_context),
                explicit_feedback=classify_explicit_feedback(user_text),
                style_arm=style_arm,
                memory_arm=(policy_decisions or PolicyTurnDecisions()).arm("memory", "use_all"),
                vision_arm=(policy_decisions or PolicyTurnDecisions()).arm("vision", "planner_only"),
                model_arm=(policy_decisions or PolicyTurnDecisions()).arm("model", "default"),
                tool_arm=(policy_decisions or PolicyTurnDecisions()).arm("tool", "planner"),
                vision_needed=decision.intent_type == "vision",
                tool_used=tool_result is not None,
            )
        )

        self._write_reward(reward_result)

        if self.policy_manager.enabled and policy_decisions is not None:
            self.policy_manager.update(policy_decisions, reward_result.total)
        elif self.bandit_enabled:
            self.bandit.update(style_arm, reward_result.total)

        return reward_result

    def _log_tool(
        self,
        session_id: str,
        turn_id: int,
        tool_result: ToolResult,
    ) -> None:
        self.logger.log_tool(
            ToolLogEvent(
                schema_version=self.logger.schema_version,
                session_id=session_id,
                turn_id=turn_id,
                tool_name=tool_result.tool_name,
                success=tool_result.success,
                error_type=tool_result.error_type,
                latency_ms=tool_result.latency_ms,
            )
        )

    def _write_reward(self, reward_result: RewardResult) -> None:
        reward_cfg = self.config.get("logging", {}).get("logging", {})
        reward_path = resolve_project_path(
            self.project_root,
            reward_cfg.get("reward_log_path", "data/logs/rewards/rewards.jsonl"),
        )
        from moss.utils.jsonx import append_jsonl

        try:
            append_jsonl(reward_result.to_dict(), reward_path)
        except Exception as exc:
            print(f"[Reward] 写 reward 失败：{type(exc).__name__}: {exc}")


def build_default_registry(project_root: Path, config: Dict[str, Any]) -> ToolRegistry:
    project_root = Path(project_root)
    agent_cfg = config.get("agent", {})
    tools_cfg = agent_cfg.get("tools", {})
    vision_cfg = config.get("vision", {}).get("vision", {})

    notes_path = resolve_project_path(
        project_root,
        tools_cfg.get("note", {}).get("path", "data/memory/notes.jsonl"),
    )
    reminders_path = resolve_project_path(
        project_root,
        tools_cfg.get("reminder", {}).get("path", "data/memory/reminders.jsonl"),
    )
    image_cache_dir = resolve_project_path(
        project_root,
        vision_cfg.get("cache_dir", "data/cache/image"),
    )

    camera_tool = CameraDescribeTool(
        camera=CameraClient(vision_cfg.get("camera", {})),
        preprocessor=ImagePreprocessor(vision_cfg.get("image_preprocess", {})),
        vlm=VLMClient(vision_cfg.get("vlm", {})),
        cache_dir=image_cache_dir,
    )

    return ToolRegistry(
        tools=[
            SystemStatusTool(project_root=project_root, config=config),
            NoteTool(notes_path=notes_path),
            ReminderTool(reminders_path=reminders_path),
            WeatherTool(tools_cfg.get("weather", {})),
            WebSearchTool(tools_cfg.get("web_search", {})),
            camera_tool,
        ]
    )


def _summary_config(config: Dict[str, Any]) -> Dict[str, Any]:
    runtime_cfg = config.get("dev", {}).get("runtime", {})
    return load_session_summary_config(runtime_cfg if isinstance(runtime_cfg, dict) else {})


def _is_confirmation_text(text: str) -> bool:
    normalized = _normalize_confirmation_text(text)
    return normalized in {
        "确认",
        "可以",
        "同意",
        "执行",
        "是",
        "是的",
        "好",
        "好的",
        "ok",
        "yes",
        "y",
    } or normalized.startswith("确认执行")


def _is_cancel_confirmation_text(text: str) -> bool:
    normalized = _normalize_confirmation_text(text)
    return normalized in {
        "取消",
        "不要",
        "不执行",
        "别执行",
        "算了",
        "停止",
        "否",
        "no",
        "n",
    }


def _normalize_confirmation_text(text: str) -> str:
    return text.strip().lower().strip("。.!！?？ \t\n\r")
