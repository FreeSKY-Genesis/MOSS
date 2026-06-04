from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable

from moss.agent.controller import AgentController
from moss.utils.jsonx import dump_json, load_jsonl


@dataclass(frozen=True)
class AgentEvalCase:
    name: str
    user_text: str
    expected_decision_type: str | None = None
    expected_intent_type: str | None = None
    expected_tool_name: str | None = None
    expected_reply_contains: str | None = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentEvalCase":
        return cls(
            name=str(data.get("name") or data.get("id") or "case"),
            user_text=str(data["user_text"]),
            expected_decision_type=_optional_str(data.get("expected_decision_type")),
            expected_intent_type=_optional_str(data.get("expected_intent_type")),
            expected_tool_name=_optional_str(data.get("expected_tool_name")),
            expected_reply_contains=_optional_str(data.get("expected_reply_contains")),
        )


@dataclass(frozen=True)
class AgentEvalResult:
    name: str
    passed: bool
    checks: Dict[str, bool]
    actual: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def load_eval_cases(path: Path) -> list[AgentEvalCase]:
    return [AgentEvalCase.from_dict(item) for item in load_jsonl(path)]


def run_agent_eval(
    controller: AgentController,
    cases: Iterable[AgentEvalCase],
    output_path: Path | None = None,
) -> Dict[str, Any]:
    results = [_run_case(controller, case) for case in cases]
    passed = sum(1 for result in results if result.passed)
    summary = {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / len(results), 6) if results else 0.0,
        "results": [result.to_dict() for result in results],
    }

    if output_path is not None:
        dump_json(summary, output_path)

    return summary


def _run_case(controller: AgentController, case: AgentEvalCase) -> AgentEvalResult:
    result = controller.handle_turn(case.user_text, session_id="eval", turn_id=0)
    checks: Dict[str, bool] = {}

    if case.expected_decision_type is not None:
        checks["decision_type"] = result.decision.decision_type == case.expected_decision_type
    if case.expected_intent_type is not None:
        checks["intent_type"] = result.decision.intent_type == case.expected_intent_type
    if case.expected_tool_name is not None:
        checks["tool_name"] = result.decision.tool_name == case.expected_tool_name
    if case.expected_reply_contains is not None:
        checks["reply_contains"] = case.expected_reply_contains in result.reply

    return AgentEvalResult(
        name=case.name,
        passed=all(checks.values()) if checks else True,
        checks=checks,
        actual={
            "reply": result.reply,
            "decision_type": result.decision.decision_type,
            "intent_type": result.decision.intent_type,
            "tool_name": result.decision.tool_name,
            "reason": result.decision.reason,
        },
    )


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
