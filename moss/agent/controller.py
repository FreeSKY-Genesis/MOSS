from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any, Dict, List

from moss.agent.executor import ToolExecutor
from moss.agent.planner import AgentPlanner, PlanDecision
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
from moss.evolve.reward_engine import RewardEngine, RewardInput, RewardResult
from moss.logging import EventLogger, ToolLogEvent, TurnLogEvent
from moss.llm.router import LLMRouter
from moss.memory.long_memory import LongMemory
from moss.memory.preference_memory import PreferenceMemory
from moss.memory.short_memory import ShortMemory
from moss.memory.store import JsonlMemoryStore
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
        self.llm = llm
        self.short_memory = short_memory or ShortMemory(
            max_turns=int(config.get("dev", {}).get("runtime", {}).get("max_turns", 8))
        )

        self.planner = AgentPlanner()
        self.response_builder = ResponseBuilder()
        self.style_policy = StylePolicy(**config.get("agent", {}).get("style", {}))
        self.memory_enabled = bool(config.get("agent", {}).get("memory", {}).get("enabled", True))
        self.logger = EventLogger(project_root=self.project_root, config=config)
        self.reward_enabled = bool(config.get("rewards", {}).get("rewards", {}).get("enabled", False))
        self.reward_engine = RewardEngine.from_config(config)
        self.bandit_enabled = bool(config.get("rewards", {}).get("bandit", {}).get("enabled", False))
        self.bandit = EpsilonGreedyBandit.from_config(self.project_root, config)

        memory_cfg = config.get("agent", {}).get("memory", {})
        memory_path = resolve_project_path(
            self.project_root,
            memory_cfg.get("path", "data/memory/memory.jsonl"),
        )
        self.memory_store = JsonlMemoryStore(memory_path)
        self.long_memory = LongMemory(self.memory_store)
        self.preference_memory = PreferenceMemory(self.memory_store)

        self.registry = build_default_registry(self.project_root, config)
        self.executor = ToolExecutor(self.registry)

    def handle_turn(
        self,
        user_text: str,
        history: List[Dict[str, str]] | None = None,
        session_id: str = "local",
        turn_id: int = 0,
    ) -> AgentTurnResult:
        start = time.monotonic()
        decision = self.planner.plan(user_text)
        style_arm = self._select_style_arm(decision)
        self.style_policy = StylePolicy(
            response_length=style_arm,
            proactive_level=self.style_policy.proactive_level,
        )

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
                start=start,
                error_type="vision_disabled",
            )
            return AgentTurnResult(
                reply=reply,
                decision=decision,
                reward_result=reward_result,
                style_arm=style_arm,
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
                start=start,
            )
            return AgentTurnResult(
                reply=reply,
                decision=decision,
                reward_result=reward_result,
                style_arm=style_arm,
            )

        tool_result: ToolResult | None = None
        if decision.needs_tool:
            tool_result = self.executor.execute(decision, confirmed=True)
            self._log_tool(session_id=session_id, turn_id=turn_id, tool_result=tool_result)

        memory_context = self._build_memory_context(user_text)
        llm_user_text = self._build_llm_user_text(
            user_text=user_text,
            memory_context=memory_context,
            decision=decision,
            tool_result=tool_result,
        )

        reply = self.llm.chat(
            user_text=llm_user_text,
            history=history or self.short_memory.messages,
        )

        self._maybe_write_memory(user_text)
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
            start=start,
        )

        return AgentTurnResult(
            reply=reply,
            decision=decision,
            tool_result=tool_result,
            memory_context=memory_context,
            reward_result=reward_result,
            style_arm=style_arm,
        )

    def _build_memory_context(self, user_text: str) -> str:
        if not self.memory_enabled:
            return ""

        facts = self.long_memory.recall(query="", limit=3)
        preferences = self.preference_memory.recall(query="", limit=3)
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

    def _maybe_write_memory(self, user_text: str) -> None:
        if not self.memory_enabled:
            return

        stripped = user_text.strip()

        fact_prefixes = ("记住", "请记住", "以后记得")
        preference_prefixes = ("我喜欢", "我不喜欢", "以后回答", "以后你")

        try:
            for prefix in fact_prefixes:
                if stripped.startswith(prefix):
                    content = stripped[len(prefix):].strip(" ：:，,。")
                    if content:
                        self.long_memory.remember_fact(content)
                    return

            if any(stripped.startswith(prefix) for prefix in preference_prefixes):
                self.preference_memory.remember(stripped)
        except ValueError:
            return

    def _record_turn(self, user_text: str, reply: str) -> None:
        self.short_memory.add_user(user_text)
        self.short_memory.add_assistant(reply)

    def _vision_enabled(self) -> bool:
        return bool(self.config.get("vision", {}).get("vision", {}).get("enabled", False))

    def _select_style_arm(self, decision: PlanDecision) -> str:
        if not self.bandit_enabled:
            return self.style_policy.response_length

        return self.bandit.select(risk_level=decision.risk_level).arm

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
        start: float,
        error_type: str | None = None,
    ) -> RewardResult | None:
        latency_ms = int((time.monotonic() - start) * 1000)
        tool_success = tool_result.success if tool_result is not None else None
        final_error_type = error_type or (tool_result.error_type if tool_result and not tool_result.success else None)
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
                memory_used=bool(memory_context),
            )
        )

        if not self.reward_enabled:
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
            )
        )

        self._write_reward(reward_result)

        if self.bandit_enabled:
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
