from __future__ import annotations

from pathlib import Path
from typing import Any

from moss.utils.jsonx import load_jsonl


def read_events(path: Path) -> list[Any]:
    return load_jsonl(path)
