from __future__ import annotations

from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult


class ResponseBuilder:
    def build_tool_context(
        self,
        decision: PlanDecision,
        tool_result: ToolResult | None,
    ) -> str:
        if tool_result is None:
            return ""

        if tool_result.success:
            return (
                "以下是工具调用结果，请基于结果用中文自然回复用户；"
                f"工具={tool_result.tool_name}; 结果={tool_result.result}"
            )

        return (
            "工具调用失败，请用中文简短说明失败原因，并在可能时给出替代方案；"
            f"工具={decision.tool_name}; 错误类型={tool_result.error_type}; "
            f"错误信息={tool_result.error_message}"
        )

    def build_clarification(self, decision: PlanDecision) -> str:
        return decision.clarification_question or "我需要再确认一下你的需求。"
