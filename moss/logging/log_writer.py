from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from moss.utils.jsonx import append_jsonl


SENSITIVE_KEYS = {
    "api_key",
    "authorization",
    "token",
    "password",
    "secret",
}


class JsonlLogWriter:
    def __init__(
        self,
        path: Path,
        redact_text: bool = True,
        max_text_chars: int = 500,
    ):
        self.path = Path(path)
        self.redact_text = redact_text
        self.max_text_chars = max_text_chars

    def write(self, event: Dict[str, Any]) -> None:
        append_jsonl(self._sanitize(event), self.path)

    def _sanitize(self, event: Dict[str, Any]) -> Dict[str, Any]:
        clean: Dict[str, Any] = {}

        for key, value in event.items():
            lowered = key.lower()

            if any(sensitive in lowered for sensitive in SENSITIVE_KEYS):
                clean[key] = "[REDACTED]"
                continue

            if self.redact_text and isinstance(value, str):
                clean[key] = value[: self.max_text_chars]
            else:
                clean[key] = value

        return clean
