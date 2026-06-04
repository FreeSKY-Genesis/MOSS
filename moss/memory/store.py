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
        query_terms = _terms(normalized)
        allowed = set(kinds or ())
        scored: list[tuple[float, int, MemoryItem]] = []

        for index, item in enumerate(self.list_items()):
            if allowed and item.kind not in allowed:
                continue

            score = _score(query_terms, normalized, item.content)
            if score > 0:
                scored.append((score, index, item))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item for _, _, item in scored[:limit]]


def _terms(text: str) -> set[str]:
    return {term for term in text.replace("，", " ").replace("。", " ").split() if term}


def _score(query_terms: set[str], normalized_query: str, content: str) -> float:
    normalized_content = content.lower()
    if not normalized_query:
        return 1.0

    score = 0.0
    if normalized_query in normalized_content:
        score += 2.0

    if query_terms:
        content_terms = _terms(normalized_content)
        score += len(query_terms & content_terms) / max(len(query_terms), 1)

    return score
