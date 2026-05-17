from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


DEFAULT_VISION_KEYWORDS = (
    "看看",
    "看一下",
    "看下",
    "看一眼",
    "拍一下",
    "拍张",
    "摄像头",
    "这是什么",
    "这个是什么",
    "前面有什么",
    "画面",
    "照片",
    "图片",
)


@dataclass(frozen=True)
class VisionTriggerResult:
    should_use_vision: bool
    reason: str
    matched_keyword: str | None = None


class VisionTrigger:
    def __init__(self, keywords: Iterable[str] | None = None):
        self.keywords = tuple(keywords or DEFAULT_VISION_KEYWORDS)

    def evaluate(self, text: str) -> VisionTriggerResult:
        normalized = text.strip()

        if not normalized:
            return VisionTriggerResult(
                should_use_vision=False,
                reason="empty_text",
            )

        for keyword in self.keywords:
            if keyword in normalized:
                return VisionTriggerResult(
                    should_use_vision=True,
                    reason="keyword_match",
                    matched_keyword=keyword,
                )

        return VisionTriggerResult(
            should_use_vision=False,
            reason="no_visual_keyword",
        )


def should_use_vision(text: str, keywords: Iterable[str] | None = None) -> bool:
    return VisionTrigger(keywords=keywords).evaluate(text).should_use_vision
