from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolPolicy:
    name: str = "stable"
    allow_network_tools: bool = False
    allow_vision: bool = True
    require_confirmation_for_side_effects: bool = True
