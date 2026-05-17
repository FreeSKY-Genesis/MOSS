from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict

from moss.agent.intent import IntentClassifier


@dataclass(frozen=True)
class PlanDecision:
    decision_type: str
    intent_type: str
    risk_level: str = "low"
    tool_name: str | None = None
    tool_args: Dict[str, Any] = field(default_factory=dict)
    clarification_question: str | None = None
    reason: str = ""

    @property
    def needs_tool(self) -> bool:
        return self.decision_type in {"tool_call", "vision_call"} and self.tool_name is not None


class AgentPlanner:
    def __init__(self, intent_classifier: IntentClassifier | None = None):
        self.intent_classifier = intent_classifier or IntentClassifier()

    def plan(self, user_text: str) -> PlanDecision:
        intent = self.intent_classifier.classify(user_text)

        if intent.intent_type == "unknown":
            return PlanDecision(
                decision_type="clarify",
                intent_type="unknown",
                clarification_question="我没有听清楚，你可以再说一遍吗？",
                reason=intent.reason,
            )

        if intent.intent_type == "vision":
            return PlanDecision(
                decision_type="vision_call",
                intent_type="vision",
                tool_name="camera_describe",
                tool_args={"prompt": user_text},
                reason=intent.reason,
            )

        if intent.intent_type == "system_status":
            return PlanDecision(
                decision_type="tool_call",
                intent_type="system_status",
                tool_name="system_status",
                reason=intent.reason,
            )

        if intent.intent_type == "note":
            content = self._strip_leading_keywords(
                user_text,
                ("记一下", "记录", "做个笔记", "写下来"),
            )
            return PlanDecision(
                decision_type="tool_call",
                intent_type="note",
                tool_name="note",
                tool_args={"content": content or user_text},
                risk_level="medium",
                reason=intent.reason,
            )

        if intent.intent_type == "reminder":
            return PlanDecision(
                decision_type="tool_call",
                intent_type="reminder",
                tool_name="reminder",
                tool_args={"text": user_text},
                risk_level="medium",
                reason=intent.reason,
            )

        if intent.intent_type == "weather":
            return PlanDecision(
                decision_type="tool_call",
                intent_type="weather",
                tool_name="weather",
                tool_args={"query": user_text},
                reason=intent.reason,
            )

        if intent.intent_type == "web_search":
            return PlanDecision(
                decision_type="tool_call",
                intent_type="web_search",
                tool_name="web_search",
                tool_args={"query": user_text},
                reason=intent.reason,
            )

        return PlanDecision(
            decision_type="direct_answer",
            intent_type=intent.intent_type,
            reason=intent.reason,
        )

    @staticmethod
    def _strip_leading_keywords(text: str, keywords: tuple[str, ...]) -> str:
        stripped = text.strip()

        for keyword in keywords:
            if stripped.startswith(keyword):
                return stripped[len(keyword):].strip(" ：:，,。")

        return stripped
