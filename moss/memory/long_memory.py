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

    def update_fact(
        self,
        item_id: str,
        content: str,
        *,
        confidence: float | None = None,
        source: str = "user_correction",
    ) -> MemoryItem | None:
        existing = next((entry for entry in self.store.list_items() if entry.id == item_id), None)
        if existing is None or existing.kind != "fact":
            return None

        item = self.store.update(
            item_id,
            content=content,
            confidence=confidence,
            source=source,
        )
        return item

    def forget(self, item_id: str) -> bool:
        item = next((entry for entry in self.store.list_items() if entry.id == item_id), None)
        if item is None or item.kind != "fact":
            return False
        return self.store.delete(item_id)
