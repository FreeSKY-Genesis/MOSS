from pathlib import Path

import yaml

from moss.llm.client_chat_completions import ChatCompletionsClient
from moss.llm.client_openai import OpenAIResponsesClient
from moss.llm.router import LLMRouter


def test_router_initialization_does_not_require_api_key():
    router = LLMRouter(
        {
            "llm": {"provider": "openai"},
            "openai": {"api_key_env": "MISSING_OPENAI_KEY", "model": "gpt-5.5"},
        }
    )

    assert router.provider == "openai"


def test_openai_client_converts_messages_to_responses_input():
    items = OpenAIResponsesClient._to_responses_input(
        [
            {"role": "system", "content": "你是 MOSS。"},
            {"role": "user", "content": "你好"},
        ]
    )

    assert items[0]["role"] == "developer"
    assert items[0]["content"][0]["type"] == "input_text"
    assert items[1]["role"] == "user"


def test_openai_client_extracts_output_text():
    text = OpenAIResponsesClient._extract_text({"output_text": "你好"})

    assert text == "你好"


def test_openai_client_extracts_nested_output_text():
    text = OpenAIResponsesClient._extract_text(
        {
            "output": [
                {
                    "content": [
                        {
                            "text": "你好",
                        }
                    ]
                }
            ]
        }
    )

    assert text == "你好"


def test_openai_client_adds_configured_responses_parameters(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    calls = []

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"output_text": "你好"}

    def fake_post(url, headers, json, timeout):
        calls.append(
            {
                "url": url,
                "headers": headers,
                "json": json,
                "timeout": timeout,
            }
        )
        return FakeResponse()

    monkeypatch.setattr("moss.llm.client_openai.requests.post", fake_post)

    client = OpenAIResponsesClient(
        base_url="http://38.165.40.237:8080/v1",
        api_key_env="OPENAI_API_KEY",
        model="gpt-5.5",
        reasoning_effort="xhigh",
        text_verbosity="low",
        disable_response_storage=True,
    )

    assert client.chat([{"role": "user", "content": "你好"}]) == "你好"
    assert calls[0]["url"] == "http://38.165.40.237:8080/v1/responses"
    assert calls[0]["json"]["store"] is False
    assert calls[0]["json"]["reasoning"] == {"effort": "xhigh"}
    assert calls[0]["json"]["text"] == {"verbosity": "low"}


def test_models_config_openai_uses_proxy_responses_defaults():
    config_path = Path(__file__).resolve().parents[1] / "configs" / "models.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    assert config["openai"]["base_url"] == "http://38.165.40.237:8080/v1"
    assert config["openai"]["model"] == "gpt-5.5"
    assert config["openai"]["reasoning_effort"] == "xhigh"
    assert config["openai"]["disable_response_storage"] is True


def test_models_config_llm_only_selects_provider():
    config_path = Path(__file__).resolve().parents[1] / "configs" / "models.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    assert config["llm"]["provider"] in {"qwen", "openai", "chatgpt", "local", "ollama", "llama_cpp", "chat_completions"}
    assert config["qwen"]["model"] == "qwen-plus"
    assert config["qwen"]["temperature"] == 0.3
    assert config["qwen"]["max_tokens"] == 1024
    assert config["qwen"]["timeout_sec"] == 60


def test_router_openai_fallback_base_url_uses_proxy(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    router = LLMRouter(
        {
            "llm": {
                "provider": "openai",
            },
            "openai": {
                "api_key_env": "OPENAI_API_KEY",
                "model": "gpt-5.5",
            },
        }
    )

    client = router._build_client(router.models_config["llm"])

    assert client.base_url == "http://38.165.40.237:8080/v1"


def test_router_applies_model_policy_profile():
    class FakeClient:
        def __init__(self):
            self.calls = []

        def chat(self, messages, temperature, max_tokens):
            self.calls.append({"temperature": temperature, "max_tokens": max_tokens})
            return "ok"

    router = LLMRouter(
        {
            "llm": {
                "provider": "qwen",
            },
            "qwen": {
                "base_url": "https://example.com",
                "api_key_env": "MISSING_KEY",
                "model": "qwen-plus",
                "temperature": 0.3,
                "max_tokens": 1024,
            },
            "model_policies": {
                "fast": {
                    "temperature": 0.1,
                    "max_tokens": 128,
                }
            },
        }
    )
    fake_client = FakeClient()
    router._build_client = lambda llm_cfg: fake_client

    assert router.chat("你好", policy_arm="fast") == "ok"
    assert fake_client.calls[0] == {"temperature": 0.1, "max_tokens": 128}


def test_router_applies_task_model_profile():
    class FakeClient:
        def __init__(self):
            self.calls = []

        def chat_response(self, messages, temperature, max_tokens, tools=None, tool_choice=None):
            self.calls.append({"temperature": temperature, "max_tokens": max_tokens})
            return {"role": "assistant", "content": "ok"}

    router = LLMRouter(
        {
            "llm": {"provider": "qwen"},
            "qwen": {
                "base_url": "https://example.com",
                "api_key_env": "MISSING_KEY",
                "model": "qwen-plus",
                "temperature": 0.3,
                "max_tokens": 1024,
            },
            "model_policies": {"fast": {"temperature": 0.1, "max_tokens": 128}},
            "task_models": {"memory_extractor": {"model_policy": "fast", "max_tokens": 256}},
        }
    )
    fake_client = FakeClient()
    router._build_client = lambda llm_cfg: fake_client

    assert router.chat_messages([{"role": "user", "content": "你好"}], policy_arm="memory_extractor") == "ok"
    assert fake_client.calls[0] == {"temperature": 0.1, "max_tokens": 256}


def test_router_builds_local_chat_completions_client():
    router = LLMRouter(
        {
            "llm": {
                "provider": "local",
            },
            "local": {
                "base_url": "http://127.0.0.1:11434",
                "api_key_env": "",
                "chat_endpoint": "/v1/chat/completions",
                "model": "llama3.2:3b",
                "temperature": 0.2,
                "max_tokens": 512,
            },
        }
    )

    client = router._build_client(router.models_config["llm"])

    assert client.model == "llama3.2:3b"
    assert client.api_key == ""


def test_model_policy_provider_inherits_target_provider_config():
    router = LLMRouter(
        {
            "llm": {
                "provider": "qwen",
            },
            "qwen": {
                "base_url": "https://qwen.example.test",
                "api_key_env": "MISSING_KEY",
                "model": "qwen-plus",
                "temperature": 0.3,
                "max_tokens": 1024,
            },
            "local": {
                "base_url": "http://127.0.0.1:11434",
                "api_key_env": "",
                "chat_endpoint": "/v1/chat/completions",
                "model": "llama3.2:3b",
                "temperature": 0.2,
                "max_tokens": 512,
            },
            "model_policies": {
                "local": {
                    "provider": "local",
                }
            },
        }
    )

    config = router._llm_config_for_policy("local")

    assert config["provider"] == "local"
    assert config["base_url"] == "http://127.0.0.1:11434"
    assert config["model"] == "llama3.2:3b"
    assert config["temperature"] == 0.2
    assert config["max_tokens"] == 512


def test_chat_completions_client_omits_authorization_without_api_key(monkeypatch):
    calls = []

    class FakeResponse:
        status_code = 200
        text = "ok"

        @staticmethod
        def json():
            return {"choices": [{"message": {"content": "本地回复"}}]}

    def fake_post(url, headers, json, timeout):
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return FakeResponse()

    monkeypatch.setattr("moss.llm.client_chat_completions.requests.post", fake_post)

    client = ChatCompletionsClient(
        base_url="http://127.0.0.1:11434",
        model="llama3.2:3b",
        api_key_env="",
    )

    assert client.chat([{"role": "user", "content": "你好"}]) == "本地回复"
    assert "Authorization" not in calls[0]["headers"]
    assert calls[0]["json"]["stream"] is False


def test_chat_completions_client_extracts_list_content():
    text = ChatCompletionsClient._extract_text(
        {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "text", "text": "你"},
                            {"content": "好"},
                        ]
                    }
                }
            ]
        }
    )

    assert text == "你好"


def test_chat_completions_client_returns_tool_calls(monkeypatch):
    calls = []

    class FakeResponse:
        status_code = 200
        text = "ok"

        @staticmethod
        def json():
            return {
                "choices": [
                    {
                        "message": {
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "weather",
                                        "arguments": "{\"query\":\"北京天气\"}",
                                    },
                                }
                            ],
                        }
                    }
                ]
            }

    def fake_post(url, headers, json, timeout):
        calls.append(json)
        return FakeResponse()

    monkeypatch.setattr("moss.llm.client_chat_completions.requests.post", fake_post)

    client = ChatCompletionsClient(
        base_url="http://127.0.0.1:11434",
        model="llama3.2:3b",
        api_key_env="",
    )
    response = client.chat_response(
        [{"role": "user", "content": "北京天气"}],
        tools=[{"type": "function", "function": {"name": "weather", "parameters": {}}}],
    )

    assert calls[0]["tools"][0]["function"]["name"] == "weather"
    assert response["tool_calls"][0]["function"]["name"] == "weather"
