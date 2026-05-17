from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Literal

from moss.utils.ids import new_id


MemoryKind = Literal["fact", "preference", "summary"]
SENSITIVE_KEYWORDS = (
    "api key",
    "api_key",
    "apikey",
    "token",
    "password",
    "密码",
    "密钥",
    "令牌",
    "authorization",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class MemoryItem:
    id: str
    kind: MemoryKind
    content: str
    source: str
    confidence: float = 1.0
    created_at: str = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        kind: MemoryKind,
        content: str,
        source: str,
        confidence: float = 1.0,
        metadata: Dict[str, Any] | None = None,
    ) -> "MemoryItem":
        cleaned = content.strip()
        if is_sensitive_memory(cleaned):
            raise ValueError("疑似敏感内容，默认不写入记忆。")

        return cls(
            id=new_id(),
            kind=kind,
            content=cleaned,
            source=source,
            confidence=confidence,
            metadata=metadata or {},
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryItem":
        return cls(
            id=str(data["id"]),
            kind=data["kind"],
            content=str(data["content"]),
            source=str(data["source"]),
            confidence=float(data.get("confidence", 1.0)),
            created_at=str(data.get("created_at") or utc_now()),
            metadata=dict(data.get("metadata") or {}),
        )


def is_sensitive_memory(content: str) -> bool:
    normalized = content.lower()
    return any(keyword in normalized for keyword in SENSITIVE_KEYWORDS)
