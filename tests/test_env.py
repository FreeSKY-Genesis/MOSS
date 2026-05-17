import os

from moss.utils.env import load_env_file


def test_load_env_file_sets_missing_key(tmp_path, monkeypatch):
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    env_path = tmp_path / ".env"
    env_path.write_text("DASHSCOPE_API_KEY=test-key\n", encoding="utf-8")

    load_env_file(env_path)

    assert os.getenv("DASHSCOPE_API_KEY") == "test-key"


def test_load_env_file_does_not_override_existing_key(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "existing-key")
    env_path = tmp_path / ".env"
    env_path.write_text("DASHSCOPE_API_KEY=file-key\n", encoding="utf-8")

    load_env_file(env_path)

    assert os.getenv("DASHSCOPE_API_KEY") == "existing-key"
