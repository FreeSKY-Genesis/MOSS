import os

from moss.agent.tools.weather import WeatherTool
from moss.agent.tools.web_search import WebSearchTool


class FakeResponse:
    def __init__(self, data, url="https://example.test/api?q=moss"):
        self._data = data
        self.url = url

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


def test_weather_disabled_returns_not_configured():
    tool = WeatherTool({"provider": "disabled"})

    result = tool.run(query="北京天气")

    assert result["status"] == "not_configured"
    assert result["query"] == "北京天气"


def test_weather_wttr_in_parses_summary(monkeypatch):
    calls = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        calls["url"] = url
        calls["params"] = params
        calls["timeout"] = timeout
        return FakeResponse(
            {
                "current_condition": [
                    {
                        "temp_C": "21",
                        "FeelsLikeC": "20",
                        "humidity": "55",
                        "lang_zh": [{"value": "多云"}],
                    }
                ]
            },
            url=f"{url}?format=j1",
        )

    monkeypatch.setattr("moss.agent.tools.weather.requests.get", fake_get)

    tool = WeatherTool({"provider": "wttr_in", "timeout_sec": 3})
    result = tool.run(query="上海")

    assert result["status"] == "ok"
    assert result["provider"] == "wttr_in"
    assert result["summary"] == "多云，气温 21°C，体感 20°C，湿度 55%"
    assert calls["timeout"] == 3


def test_weather_http_json_requires_missing_env_without_network(monkeypatch):
    monkeypatch.delenv("MOSS_WEATHER_KEY", raising=False)

    tool = WeatherTool(
        {
            "provider": "http_json",
            "base_url": "https://weather.example.test",
            "api_key_env": "MOSS_WEATHER_KEY",
        }
    )
    result = tool.run(query="深圳")

    assert result["status"] == "not_configured"
    assert result["missing_env"] == "MOSS_WEATHER_KEY"


def test_web_search_disabled_returns_not_configured():
    tool = WebSearchTool({"provider": "disabled"})

    result = tool.run(query="MOSS")

    assert result["status"] == "not_configured"
    assert result["query"] == "MOSS"


def test_web_search_brave_builds_headers_and_results(monkeypatch):
    calls = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        calls["url"] = url
        calls["params"] = params
        calls["headers"] = headers
        calls["timeout"] = timeout
        return FakeResponse(
            {
                "web": {
                    "results": [
                        {
                            "title": "MOSS Agent",
                            "url": "https://example.test/moss",
                            "description": "edge agent",
                        }
                    ]
                }
            }
        )

    monkeypatch.setattr("moss.agent.tools.web_search.requests.get", fake_get)
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")

    tool = WebSearchTool({"provider": "brave", "count": 1, "timeout_sec": 2})
    result = tool.run(query="MOSS agent")

    assert result["status"] == "ok"
    assert result["provider"] == "brave"
    assert result["results"] == [
        {
            "title": "MOSS Agent",
            "url": "https://example.test/moss",
            "description": "edge agent",
        }
    ]
    assert calls["headers"]["X-Subscription-Token"] == os.environ["BRAVE_SEARCH_API_KEY"]
    assert calls["params"]["q"] == "MOSS agent"
    assert calls["timeout"] == 2


def test_web_search_http_json_parses_generic_results(monkeypatch):
    def fake_get(url, params=None, headers=None, timeout=None):
        return FakeResponse(
            {
                "items": [
                    {
                        "name": "LangGraph",
                        "link": "https://langchain-ai.github.io/langgraph/",
                        "snippet": "agent runtime",
                    }
                ]
            }
        )

    monkeypatch.setattr("moss.agent.tools.web_search.requests.get", fake_get)

    tool = WebSearchTool(
        {
            "provider": "http_json",
            "base_url": "https://search.example.test",
            "query_param": "query",
        }
    )
    result = tool.run(query="LangGraph")

    assert result["status"] == "ok"
    assert result["results"][0]["title"] == "LangGraph"
    assert result["results"][0]["url"] == "https://langchain-ai.github.io/langgraph/"
