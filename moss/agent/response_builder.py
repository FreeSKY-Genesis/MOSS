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

        if tool_result.error_type == "confirmation_required":
            return (
                "工具调用正在等待用户确认，请不要说已经完成；"
                "请用中文简短说明将要执行的操作，并询问用户是否确认执行；"
                f"工具={decision.tool_name}; 工具参数={decision.tool_args}; "
                f"提示={tool_result.error_message}"
            )

        return (
            "工具调用失败，请用中文简短说明失败原因，并在可能时给出替代方案；"
            f"工具={decision.tool_name}; 错误类型={tool_result.error_type}; "
            f"错误信息={tool_result.error_message}"
        )

    def build_clarification(self, decision: PlanDecision) -> str:
        return decision.clarification_question or "我需要再确认一下你的需求。"

    def build_confirmation_request(self, decision: PlanDecision) -> str:
        if decision.tool_name == "note":
            content = _preview(decision.tool_args.get("content", ""))
            return f"我准备把「{content}」保存到本地笔记。请回复“确认”执行，或回复“取消”。"

        if decision.tool_name == "reminder":
            text = _preview(decision.tool_args.get("text", ""))
            return f"我准备把「{text}」保存为本地提醒草稿。请回复“确认”执行，或回复“取消”。"

        return f"工具 {decision.tool_name} 需要确认后才能执行。请回复“确认”执行，或回复“取消”。"


def _preview(value: object, limit: int = 80) -> str:
    text = str(value).strip()
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."
