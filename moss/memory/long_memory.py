from __future__ import annotations

from moss.memory.schemas import MemoryItem
from moss.memory.store import JsonlMemoryStore


class LongMemory:
    def __init__(self, store: JsonlMemoryStore):
        self.store = store

    def remember_fact(self, content: str, source: str = "user_explicit") -> MemoryItem:
        item = MemoryItem.create(
            kind="fact",
            content=content,
            source=source,
            confidence=0.85,
        )
        self.store.append(item)
        return item

    def recall(self, query: str = "", limit: int = 5) -> list[MemoryItem]:
        return self.store.search(query=query, kinds=("fact",), limit=limit)
