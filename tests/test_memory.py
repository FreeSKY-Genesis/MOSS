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


def test_memory_store_updates_and_deletes_items(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    item = MemoryItem.create(
        kind="fact",
        content="用户使用旧设备。",
        source="test",
    )
    store.append(item)

    updated = store.update(
        item.id,
        content="用户使用 Orange Pi Zero 3。",
        confidence=0.9,
        metadata={"reason": "correction"},
        source="user_correction",
    )

    assert updated is not None
    assert updated.content == "用户使用 Orange Pi Zero 3。"
    assert updated.confidence == 0.9
    assert updated.metadata == {"reason": "correction"}
    assert store.search("旧设备") == []

    assert store.delete(item.id) is True
    assert store.list_items() == []
    assert store.delete(item.id) is False


def test_memory_update_rejects_sensitive_content(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    item = MemoryItem.create(
        kind="fact",
        content="用户使用 Orange Pi。",
        source="test",
    )
    store.append(item)

    with pytest.raises(ValueError):
        store.update(item.id, content="password 是 secret")

    assert store.list_items()[0].content == "用户使用 Orange Pi。"


def test_long_and_preference_memory_update_only_matching_kind(tmp_path):
    store = JsonlMemoryStore(tmp_path / "memory.jsonl")
    long_memory = LongMemory(store)
    preference_memory = PreferenceMemory(store)

    fact = long_memory.remember_fact("用户使用旧设备。")
    preference = preference_memory.remember("用户喜欢详细回答。")

    assert preference_memory.update(fact.id, "用户喜欢简短回答。") is None
    updated_fact = long_memory.update_fact(fact.id, "用户使用 Orange Pi Zero 3。")
    assert updated_fact is not None
    assert updated_fact.content == "用户使用 Orange Pi Zero 3。"

    assert long_memory.forget(preference.id) is False
    assert preference_memory.forget(preference.id) is True
    assert len(preference_memory.recall(limit=10)) == 0
