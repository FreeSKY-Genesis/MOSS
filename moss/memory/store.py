from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from typing import Iterable

from moss.memory.schemas import MemoryItem, is_sensitive_memory
from moss.utils.jsonx import append_jsonl, load_jsonl


class JsonlMemoryStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def append(self, item: MemoryItem) -> None:
        append_jsonl(item.to_dict(), self.path)

    def replace_all(self, items: Iterable[MemoryItem]) -> None:
        items = list(items)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(f"{self.path.suffix}.tmp")

        with tmp_path.open("w", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item.to_dict(), ensure_ascii=False))
                f.write("\n")

        tmp_path.replace(self.path)

    def list_items(self, kind: str | None = None) -> list[MemoryItem]:
        items = [MemoryItem.from_dict(raw) for raw in load_jsonl(self.path)]

        if kind is None:
            return items

        return [item for item in items if item.kind == kind]

    def delete(self, item_id: str) -> bool:
        items = self.list_items()
        kept = [item for item in items if item.id != item_id]
        if len(kept) == len(items):
            return False

        self.replace_all(kept)
        return True

    def update(
        self,
        item_id: str,
        *,
        content: str | None = None,
        confidence: float | None = None,
        metadata: dict | None = None,
        source: str | None = None,
    ) -> MemoryItem | None:
        items = self.list_items()
        updated_item: MemoryItem | None = None
        rewritten: list[MemoryItem] = []

        for item in items:
            if item.id != item_id:
                rewritten.append(item)
                continue

            new_content = item.content if content is None else content.strip()
            if is_sensitive_memory(new_content):
                raise ValueError("疑似敏感内容，默认不写入记忆。")

            updated_item = replace(
                item,
                content=new_content,
                confidence=item.confidence if confidence is None else float(confidence),
                metadata=dict(item.metadata if metadata is None else metadata),
                source=item.source if source is None else source,
            )
            rewritten.append(updated_item)

        if updated_item is None:
            return None

        self.replace_all(rewritten)
        return updated_item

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
