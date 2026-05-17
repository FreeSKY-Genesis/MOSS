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
