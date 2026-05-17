from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StylePolicy:
    response_length: str = "balanced"
    proactive_level: str = "low"

    def instruction(self) -> str:
        if self.response_length == "brief":
            return "请简短回答，优先给结论。"

        if self.response_length == "detailed":
            return "请回答得更完整，但不要扩展无关内容。"

        return "请用适中的长度回答，必要时给出关键步骤。"
