import pytest

from moss.memory.long_memory import LongMemory
from moss.memory.preference_memory import PreferenceMemory
from moss.memory.schemas import MemoryItem
from moss.memory.store import JsonlMemoryStore


def test_memory_store_appends_and_searches_items(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    item = MemoryItem.create(
        kind="fact",
        content="用户使用 Orange Pi Zero 3。",
        source="test",
    )

    store.append(item)

    results = store.search("Orange Pi", kinds=("fact",), limit=3)
    assert len(results) == 1
    assert results[0].content == "用户使用 Orange Pi Zero 3。"


def test_memory_search_ranks_lexical_matches(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    store.append(
        MemoryItem.create(
            kind="fact",
            content="用户喜欢简短回答。",
            source="test",
        )
    )
    store.append(
        MemoryItem.create(
            kind="fact",
            content="用户使用 Orange Pi Zero 3。",
            source="test",
        )
    )

    results = store.search("Orange Pi", kinds=("fact",), limit=1)

    assert results[0].content == "用户使用 Orange Pi Zero 3。"


def test_long_memory_and_preference_memory_are_separate(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    long_memory = LongMemory(store)
    preference_memory = PreferenceMemory(store)

    long_memory.remember_fact("用户的设备是 Orange Pi。")
    preference_memory.remember("用户喜欢简短回答。")

    assert len(long_memory.recall(limit=10)) == 1
    assert len(preference_memory.recall(limit=10)) == 1


def test_sensitive_memory_is_rejected():
    with pytest.raises(ValueError):
        MemoryItem.create(
            kind="fact",
            content="api_key 是 secret",
            source="test",
        )
