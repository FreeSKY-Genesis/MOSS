from __future__ import annotations

from typing import Any, Dict

from moss.agent.tools.base import Tool


class WebSearchTool(Tool):
    name = "web_search"
    description = "网络搜索工具；未配置 provider 时返回 not_configured。"

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}

    def run(self, **kwargs) -> Dict[str, Any]:
        provider = str(self.config.get("provider", "disabled"))

        if provider == "disabled":
            return {
                "status": "not_configured",
                "message": "网络搜索工具尚未配置 provider。",
                "query": kwargs.get("query", ""),
            }

        raise ValueError(f"不支持的 web_search provider: {provider}")
