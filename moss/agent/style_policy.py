from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StylePolicy:
    response_length: str = "balanced"
    proactive_level: str = "low"

    def instruction(self) -> str:
        parts: list[str] = []
        if self.response_length == "brief":
            parts.append("请简短回答，优先给结论。")
        elif self.response_length == "detailed":
            parts.append("请回答得更完整，但不要扩展无关内容。")
        else:
            parts.append("请用适中的长度回答，必要时给出关键步骤。")

        if self.proactive_level == "medium":
            parts.append("如果有明显下一步，可以在结尾给一个简短建议。")
        elif self.proactive_level == "high":
            parts.append("在不替用户做高风险决定的前提下，主动补充下一步建议或可选行动。")

        return "".join(parts)
