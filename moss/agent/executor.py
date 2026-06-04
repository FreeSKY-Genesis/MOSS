from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError
import json
import time
import warnings
from typing import Any, Dict

from langchain_core._api.deprecation import LangChainPendingDeprecationWarning
from langchain_core.messages import ToolMessage

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", category=LangChainPendingDeprecationWarning)
    from langgraph.prebuilt import ToolNode

from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult
from moss.agent.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        self.tool_node = ToolNode(registry.as_langchain_tools())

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

            if (
                getattr(tool, "requires_confirmation", False)
                or getattr(tool, "has_side_effects", False)
                or decision.risk_level == "high"
            ) and not confirmed:
                return ToolResult(
                    success=False,
                    tool_name=tool.name,
                    error_type="confirmation_required",
                    error_message=f"工具 {tool.name} 需要用户确认后才能执行。",
                    latency_ms=self._latency_ms(start),
                    safe_to_retry=True,
                )

            if getattr(tool, "has_side_effects", False):
                tool_message = self._invoke_tool_node(decision)
                timeout_scope = "tool_internal"
            else:
                timeout_sec = max(0.001, float(getattr(tool, "timeout_sec", 10)))
                tool_message = self._invoke_tool_node_with_timeout(decision, timeout_sec)
                timeout_scope = "main_thread_wait"

            if tool_message.status == "error":
                return ToolResult(
                    success=False,
                    tool_name=tool.name,
                    result=None,
                    error_type="tool_error",
                    error_message=str(tool_message.content),
                    latency_ms=self._latency_ms(start),
                    safe_to_retry=True,
                    metadata={
                        "executor": "langgraph.prebuilt.ToolNode",
                        "timeout_scope": timeout_scope,
                    },
                )

            return ToolResult(
                success=True,
                tool_name=tool.name,
                result=_parse_tool_message_content(tool_message.content),
                latency_ms=self._latency_ms(start),
                safe_to_retry=False,
                metadata={
                    "executor": "langgraph.prebuilt.ToolNode",
                    "timeout_scope": timeout_scope,
                },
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
        except TimeoutError:
            return ToolResult(
                success=False,
                tool_name=decision.tool_name,
                error_type="timeout",
                error_message=f"工具 {decision.tool_name} 执行超过 timeout_sec。",
                latency_ms=self._latency_ms(start),
                safe_to_retry=True,
                metadata={
                    "executor": "langgraph.prebuilt.ToolNode",
                    "timeout_scope": "main_thread_wait",
                    "cancellation": "best_effort",
                },
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                tool_name=decision.tool_name,
                error_type=type(exc).__name__,
                error_message=str(exc),
                latency_ms=self._latency_ms(start),
                safe_to_retry=True,
                metadata={"executor": "langgraph.prebuilt.ToolNode"},
            )

    def _invoke_tool_node(self, decision: PlanDecision) -> ToolMessage:
        tool_call = {
            "name": decision.tool_name,
            "args": decision.tool_args or {},
            "id": f"moss_{decision.tool_name}",
            "type": "tool_call",
        }
        result = self.tool_node.invoke([tool_call])
        messages = result.get("messages", []) if isinstance(result, dict) else []
        if not messages:
            raise RuntimeError("LangGraph ToolNode 未返回 ToolMessage")
        return messages[-1]

    def _invoke_tool_node_with_timeout(
        self,
        decision: PlanDecision,
        timeout_sec: float,
    ) -> ToolMessage:
        pool = ThreadPoolExecutor(max_workers=1)
        future = pool.submit(self._invoke_tool_node, decision)
        try:
            return future.result(timeout=timeout_sec)
        except TimeoutError:
            future.cancel()
            pool.shutdown(wait=False, cancel_futures=True)
            raise
        finally:
            if future.done():
                pool.shutdown(wait=False)

    @staticmethod
    def _latency_ms(start: float) -> int:
        return int((time.monotonic() - start) * 1000)


def _parse_tool_message_content(content: Any) -> Dict[str, Any]:
    if isinstance(content, dict):
        return content

    if isinstance(content, str):
        try:
            parsed = json.loads(content)
            return parsed if isinstance(parsed, dict) else {"value": parsed}
        except json.JSONDecodeError:
            return {"value": content}

    return {"value": content}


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
