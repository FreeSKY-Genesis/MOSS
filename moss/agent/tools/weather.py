from __future__ import annotations

import os
from typing import Any, Dict

import requests

from moss.agent.tools.base import Tool


class WeatherTool(Tool):
    name: str = "weather"
    description: str = (
        "天气查询工具。默认 disabled；可配置 wttr_in 或通用 http_json provider，"
        "返回结构化天气数据和来源。"
    )
    timeout_sec: int = 10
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
        cfg = config or {}
        super().__init__(config=cfg, timeout_sec=int(cfg.get("timeout_sec", 10)))

    def _execute(self, **kwargs) -> Dict[str, Any]:
        query = str(kwargs.get("query", "")).strip()
        provider = str(self.config.get("provider", "disabled")).strip().lower()

        if provider == "disabled":
            return {
                "status": "not_configured",
                "message": "天气工具尚未配置 provider。",
                "query": query,
            }

        if not query:
            return {
                "status": "invalid_request",
                "message": "天气查询缺少 query。",
                "query": query,
            }

        if provider == "wttr_in":
            return self._query_wttr_in(query)

        if provider == "http_json":
            return self._query_http_json(query)

        raise ValueError(f"不支持的 weather provider: {provider}")

    def _query_wttr_in(self, query: str) -> Dict[str, Any]:
        base_url = str(self.config.get("base_url", "https://wttr.in")).rstrip("/")
        url = f"{base_url}/{query}"
        response = requests.get(
            url,
            params={
                "format": str(self.config.get("format", "j1")),
                "lang": str(self.config.get("language", "zh")),
            },
            timeout=self.timeout_sec,
        )
        response.raise_for_status()
        data = response.json()

        return {
            "status": "ok",
            "provider": "wttr_in",
            "query": query,
            "summary": _summarize_wttr_in(data),
            "data": data,
            "source_url": response.url,
        }

    def _query_http_json(self, query: str) -> Dict[str, Any]:
        base_url = str(self.config.get("base_url", "")).strip()
        if not base_url:
            return {
                "status": "not_configured",
                "message": "weather.http_json 缺少 base_url。",
                "query": query,
            }

        headers_or_error = _build_headers(self.config)
        if isinstance(headers_or_error, dict) and headers_or_error.get("status") == "not_configured":
            return {**headers_or_error, "query": query}

        params = dict(self.config.get("params") or {})
        params[str(self.config.get("query_param", "q"))] = query
        response = requests.get(
            base_url,
            params=params,
            headers=headers_or_error,
            timeout=self.timeout_sec,
        )
        response.raise_for_status()
        data = response.json()

        return {
            "status": "ok",
            "provider": "http_json",
            "query": query,
            "summary": str(data.get("summary", "")) if isinstance(data, dict) else "",
            "data": data,
            "source_url": response.url,
        }


def _build_headers(config: Dict[str, Any]) -> Dict[str, str]:
    api_key_env = str(config.get("api_key_env", "")).strip()
    if not api_key_env:
        return {}

    api_key = os.environ.get(api_key_env)
    if not api_key:
        return {
            "status": "not_configured",
            "message": f"缺少环境变量 {api_key_env}，天气工具不会发送请求。",
            "missing_env": api_key_env,
        }

    header_name = str(config.get("api_key_header", "Authorization")).strip() or "Authorization"
    prefix = str(config.get("api_key_prefix", "Bearer "))
    return {header_name: f"{prefix}{api_key}"}


def _summarize_wttr_in(data: Any) -> str:
    if not isinstance(data, dict):
        return ""

    current = _first_dict(data.get("current_condition"))
    if not current:
        return ""

    desc = _first_dict(current.get("lang_zh")) or _first_dict(current.get("weatherDesc"))
    desc_text = str(desc.get("value", "")).strip() if desc else ""
    temp = str(current.get("temp_C", "")).strip()
    feels_like = str(current.get("FeelsLikeC", "")).strip()
    humidity = str(current.get("humidity", "")).strip()

    parts = []
    if desc_text:
        parts.append(desc_text)
    if temp:
        parts.append(f"气温 {temp}°C")
    if feels_like:
        parts.append(f"体感 {feels_like}°C")
    if humidity:
        parts.append(f"湿度 {humidity}%")
    return "，".join(parts)


def _first_dict(value: Any) -> Dict[str, Any]:
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return value[0]
    if isinstance(value, dict):
        return value
    return {}
