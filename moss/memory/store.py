from __future__ import annotations

from pathlib import Path
from typing import Iterable

from moss.memory.schemas import MemoryItem
from moss.utils.jsonx import append_jsonl, load_jsonl


class JsonlMemoryStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def append(self, item: MemoryItem) -> None:
        append_jsonl(item.to_dict(), self.path)

    def list_items(self, kind: str | None = None) -> list[MemoryItem]:
        items = [MemoryItem.from_dict(raw) for raw in load_jsonl(self.path)]

        if kind is None:
            return items

        return [item for item in items if item.kind == kind]

    def search(
        self,
        query: str,
        kinds: Iterable[str] | None = None,
        limit: int = 5,
    ) -> list[MemoryItem]:
        normalized = query.strip().lower()
        allowed = set(kinds or ())
        results: list[MemoryItem] = []

        for item in reversed(self.list_items()):
            if allowed and item.kind not in allowed:
                continue

            if not normalized or normalized in item.content.lower():
                results.append(item)

            if len(results) >= limit:
                break

        return results
