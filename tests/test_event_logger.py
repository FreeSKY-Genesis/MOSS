from moss.logging.log_writer import JsonlLogWriter
from moss.utils.jsonx import load_jsonl


def test_jsonl_log_writer_redacts_sensitive_keys(tmp_path):
    path = tmp_path / "events.jsonl"
    writer = JsonlLogWriter(path)

    writer.write(
        {
            "user_text": "hello",
            "api_key": "secret",
            "long_text": "x" * 600,
        }
    )

    events = load_jsonl(path)
    assert events[0]["api_key"] == "[REDACTED]"
    assert events[0]["user_text"] == "hello"
    assert len(events[0]["long_text"]) == 500
