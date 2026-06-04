import time

from moss.agent.executor import ToolExecutor
from moss.agent.planner import PlanDecision
from moss.agent.tools.base import Tool
from moss.agent.tools.registry import ToolRegistry


class EchoTool(Tool):
    name: str = "echo"
    json_args_schema: dict = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def _execute(self, **kwargs):
        return {"echo": kwargs["text"]}


class ConfirmTool(Tool):
    name: str = "confirm"
    requires_confirmation: bool = True

    def _execute(self, **kwargs):
        return {"ok": True}


class SideEffectTool(Tool):
    name: str = "side_effect"
    has_side_effects: bool = True

    def _execute(self, **kwargs):
        return {"ok": True}


class SlowTool(Tool):
    name: str = "slow"
    timeout_sec: float = 0.001

    def _execute(self, **kwargs):
        time.sleep(0.05)
        return {"ok": True}


def test_executor_returns_success_result():
    executor = ToolExecutor(ToolRegistry([EchoTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="echo",
            tool_args={"text": "hi"},
        )
    )

    assert result.success is True
    assert result.result == {"echo": "hi"}
    assert result.metadata["executor"] == "langgraph.prebuilt.ToolNode"


def test_executor_converts_missing_tool_to_structured_error():
    executor = ToolExecutor(ToolRegistry())

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="missing",
        )
    )

    assert result.success is False
    assert result.error_type == "tool_not_found"


def test_executor_requires_confirmation_for_confirmed_tools():
    executor = ToolExecutor(ToolRegistry([ConfirmTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="confirm",
        )
    )

    assert result.success is False
    assert result.error_type == "confirmation_required"


def test_executor_requires_confirmation_for_high_risk_decision():
    executor = ToolExecutor(ToolRegistry([EchoTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="echo",
            tool_args={"text": "hi"},
            risk_level="high",
        )
    )

    assert result.success is False
    assert result.error_type == "confirmation_required"


def test_executor_requires_confirmation_for_side_effect_tool():
    executor = ToolExecutor(ToolRegistry([SideEffectTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="side_effect",
        )
    )

    assert result.success is False
    assert result.error_type == "confirmation_required"


def test_executor_executes_side_effect_tool_after_confirmation():
    executor = ToolExecutor(ToolRegistry([SideEffectTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="side_effect",
        ),
        confirmed=True,
    )

    assert result.success is True
    assert result.metadata["timeout_scope"] == "tool_internal"


def test_executor_returns_timeout_for_slow_tool():
    executor = ToolExecutor(ToolRegistry([SlowTool()]))

    result = executor.execute(
        PlanDecision(
            decision_type="tool_call",
            intent_type="test",
            tool_name="slow",
        )
    )

    assert result.success is False
    assert result.error_type == "timeout"
    assert result.safe_to_retry is True
    assert result.metadata["timeout_scope"] == "main_thread_wait"
    assert result.metadata["cancellation"] == "best_effort"
