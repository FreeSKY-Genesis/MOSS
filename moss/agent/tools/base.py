from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict


class Tool(ABC):
    name: str = "base"
    description: str = ""
    requires_confirmation: bool = False
    has_side_effects: bool = False
    timeout_sec: int = 10

    @abstractmethod
    def run(self, **kwargs) -> Dict[str, Any]:
        raise NotImplementedError


@dataclass(frozen=True)
class ToolResult:
    success: bool
    tool_name: str
    result: Dict[str, Any] | None = None
    error_type: str | None = None
    error_message: str | None = None
    latency_ms: int = 0
    safe_to_retry: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
