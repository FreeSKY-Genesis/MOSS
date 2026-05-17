from __future__ import annotations

from typing import Dict, Iterable

from moss.agent.tools.base import Tool


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool] | None = None):
        self._tools: Dict[str, Tool] = {}

        for tool in tools or ():
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if not tool.name or tool.name == "base":
            raise ValueError("工具必须定义稳定 name")

        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"工具未注册: {name}")

        return self._tools[name]

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())

    def has(self, name: str) -> bool:
        return name in self._tools
