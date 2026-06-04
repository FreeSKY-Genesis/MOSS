from __future__ import annotations

from typing import Any, Dict

from moss.agent.tools.base import Tool


class WeatherTool(Tool):
    name: str = "weather"
    description: str = "天气查询工具；未配置 provider 时返回 not_configured。"
    json_args_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "用户的天气查询原文或整理后的地点/日期天气需求。",
            }
        },
        "required": ["query"],
    }

    def __init__(self, config: Dict[str, Any] | None = None):
        super().__init__(config=config or {})

    def _execute(self, **kwargs) -> Dict[str, Any]:
        provider = str(self.config.get("provider", "disabled"))

        if provider == "disabled":
            return {
                "status": "not_configured",
                "message": "天气工具尚未配置 provider。",
                "query": kwargs.get("query", ""),
            }

        raise ValueError(f"不支持的 weather provider: {provider}")
