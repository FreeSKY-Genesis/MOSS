from moss.llm.client_chat_completions import ChatCompletionsClient
from moss.llm.client_openai import OpenAIResponsesClient
from moss.llm.router import LLMRouter


def test_router_initialization_does_not_require_api_key():
    router = LLMRouter(
        {
            "llm": {"provider": "openai", "model": "gpt-5.5"},
            "openai": {"api_key_env": "MISSING_OPENAI_KEY"},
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


def test_openai_client_adds_low_latency_parameters(monkeypatch):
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
        base_url="https://api.openai.com/v1",
        api_key_env="OPENAI_API_KEY",
        model="gpt-5.5",
        reasoning_effort="none",
        text_verbosity="low",
    )

    assert client.chat([{"role": "user", "content": "你好"}]) == "你好"
    assert calls[0]["json"]["reasoning"] == {"effort": "none"}
    assert calls[0]["json"]["text"] == {"verbosity": "low"}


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
                "model": "qwen-plus",
                "temperature": 0.3,
                "max_tokens": 1024,
            },
            "qwen": {
                "base_url": "https://example.com",
                "api_key_env": "MISSING_KEY",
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


def test_router_builds_local_chat_completions_client():
    router = LLMRouter(
        {
            "llm": {
                "provider": "local",
                "model": "llama3.2:3b",
                "temperature": 0.2,
                "max_tokens": 512,
            },
            "local": {
                "base_url": "http://127.0.0.1:11434",
                "api_key_env": "",
                "chat_endpoint": "/v1/chat/completions",
            },
        }
    )

    client = router._build_client(router.models_config["llm"])

    assert client.model == "llama3.2:3b"
    assert client.api_key == ""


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
