from __future__ import annotations

import time
from typing import Any, Dict

from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult
from moss.agent.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def execute(
        self,
        decision: PlanDecision,
        confirmed: bool = False,
    ) -> ToolResult:
        if not decision.tool_name:
            return ToolResult(
                success=False,
                tool_name="",
                error_type="no_tool",
                error_message="Planner 没有指定工具。",
            )

        start = time.monotonic()

        try:
            tool = self.registry.get(decision.tool_name)

            if tool.requires_confirmation and not confirmed:
                return ToolResult(
                    success=False,
                    tool_name=tool.name,
                    error_type="confirmation_required",
                    error_message=f"工具 {tool.name} 需要用户确认后才能执行。",
                    latency_ms=self._latency_ms(start),
                    safe_to_retry=True,
                )

            result = tool.run(**decision.tool_args)

            return ToolResult(
                success=True,
                tool_name=tool.name,
                result=result,
                latency_ms=self._latency_ms(start),
                safe_to_retry=False,
            )
        except KeyError as exc:
            return ToolResult(
                success=False,
                tool_name=decision.tool_name,
                error_type="tool_not_found",
                error_message=str(exc),
                latency_ms=self._latency_ms(start),
                safe_to_retry=False,
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                tool_name=decision.tool_name,
                error_type=type(exc).__name__,
                error_message=str(exc),
                latency_ms=self._latency_ms(start),
                safe_to_retry=True,
            )

    @staticmethod
    def _latency_ms(start: float) -> int:
        return int((time.monotonic() - start) * 1000)


def result_to_context(result: ToolResult) -> Dict[str, Any]:
    return {
        "success": result.success,
        "tool_name": result.tool_name,
        "result": result.result,
        "error_type": result.error_type,
        "error_message": result.error_message,
        "latency_ms": result.latency_ms,
        "safe_to_retry": result.safe_to_retry,
    }
