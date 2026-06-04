from __future__ import annotations

import os
from typing import Any, Dict

import requests

from moss.agent.tools.base import Tool


class WebSearchTool(Tool):
    name: str = "web_search"
    description: str = (
        "网络搜索工具。默认 disabled；可配置 Brave Search API 或通用 http_json provider，"
        "返回结构化搜索结果。"
    )
    timeout_sec: int = 10
    json_args_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "需要联网搜索的查询内容。",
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
                "message": "网络搜索工具尚未配置 provider。",
                "query": query,
            }

        if not query:
            return {
                "status": "invalid_request",
                "message": "网络搜索缺少 query。",
                "query": query,
            }

        if provider == "brave":
            return self._query_brave(query)

        if provider == "http_json":
            return self._query_http_json(query)

        raise ValueError(f"不支持的 web_search provider: {provider}")

    def _query_brave(self, query: str) -> Dict[str, Any]:
        base_url = str(
            self.config.get("base_url", "https://api.search.brave.com/res/v1/web/search")
        ).strip()
        api_key_env = str(self.config.get("api_key_env") or "BRAVE_SEARCH_API_KEY").strip()
        api_key = os.environ.get(api_key_env)
        if not api_key:
            return {
                "status": "not_configured",
                "message": f"缺少环境变量 {api_key_env}，网络搜索工具不会发送请求。",
                "missing_env": api_key_env,
                "query": query,
            }

        params = {
            "q": query,
            "count": int(self.config.get("count", 5)),
            "search_lang": str(self.config.get("search_lang", "zh-hans")),
        }
        response = requests.get(
            base_url,
            params=params,
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": api_key,
            },
            timeout=self.timeout_sec,
        )
        response.raise_for_status()
        data = response.json()

        return {
            "status": "ok",
            "provider": "brave",
            "query": query,
            "results": _parse_brave_results(data, limit=int(self.config.get("count", 5))),
            "data": data,
            "source_url": response.url,
        }

    def _query_http_json(self, query: str) -> Dict[str, Any]:
        base_url = str(self.config.get("base_url", "")).strip()
        if not base_url:
            return {
                "status": "not_configured",
                "message": "web_search.http_json 缺少 base_url。",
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
            "results": _parse_generic_results(data),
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
            "message": f"缺少环境变量 {api_key_env}，网络搜索工具不会发送请求。",
            "missing_env": api_key_env,
        }

    header_name = str(config.get("api_key_header", "Authorization")).strip() or "Authorization"
    prefix = str(config.get("api_key_prefix", "Bearer "))
    return {header_name: f"{prefix}{api_key}"}


def _parse_brave_results(data: Any, limit: int) -> list[Dict[str, str]]:
    if not isinstance(data, dict):
        return []

    web = data.get("web") if isinstance(data.get("web"), dict) else {}
    raw_results = web.get("results") if isinstance(web, dict) else []
    if not isinstance(raw_results, list):
        return []

    results: list[Dict[str, str]] = []
    for item in raw_results[:limit]:
        if not isinstance(item, dict):
            continue
        results.append(
            {
                "title": str(item.get("title", "")),
                "url": str(item.get("url", "")),
                "description": str(item.get("description", "")),
            }
        )
    return results


def _parse_generic_results(data: Any) -> list[Dict[str, str]]:
    if not isinstance(data, dict):
        return []

    candidates = data.get("results") or data.get("items") or []
    if not isinstance(candidates, list):
        return []

    results: list[Dict[str, str]] = []
    for item in candidates:
        if not isinstance(item, dict):
            continue
        results.append(
            {
                "title": str(item.get("title", item.get("name", ""))),
                "url": str(item.get("url", item.get("link", ""))),
                "description": str(item.get("description", item.get("snippet", ""))),
            }
        )
    return results
