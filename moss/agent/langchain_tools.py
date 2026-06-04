from __future__ import annotations

from typing import Any, Dict

from langchain_core.tools import BaseTool, StructuredTool

from moss.agent.tools.registry import ToolRegistry


def to_langchain_tools(registry: ToolRegistry) -> list[BaseTool]:
    """
    返回 LangChain 工具列表。

    MOSS 工具已经继承 LangChain BaseTool；保留这个函数用于兼容测试和
    外部调用方。如果注册表中混入普通 callable 工具，可通过
    to_langchain_tool() 统一适配。
    """

    return [to_langchain_tool(registry.get(name)) for name in registry.list_tools()]


def to_langchain_tool(tool: BaseTool) -> BaseTool:
    if isinstance(tool, BaseTool):
        return tool

    def _run(**kwargs: Any) -> Dict[str, Any]:
        return tool.run(**kwargs)

    return StructuredTool.from_function(
        func=_run,
        name=tool.name,
        description=tool.description or tool.name,
        args_schema=getattr(tool, "args_schema", None),
    )
