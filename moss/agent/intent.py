from __future__ import annotations

from dataclasses import dataclass

from moss.vision.vision_trigger import VisionTrigger


@dataclass(frozen=True)
class IntentResult:
    intent_type: str
    confidence: float
    reason: str


class IntentClassifier:
    def __init__(self, vision_trigger: VisionTrigger | None = None):
        self.vision_trigger = vision_trigger or VisionTrigger()

    def classify(self, text: str) -> IntentResult:
        normalized = text.strip()

        if not normalized:
            return IntentResult("unknown", 0.0, "empty_text")

        vision_result = self.vision_trigger.evaluate(normalized)
        if vision_result.should_use_vision:
            return IntentResult("vision", 0.9, f"vision:{vision_result.matched_keyword}")

        if any(keyword in normalized for keyword in ("记一下", "记录", "做个笔记", "写下来")):
            return IntentResult("note", 0.85, "note_keyword")

        if any(keyword in normalized for keyword in ("提醒我", "到时候提醒", "设置提醒")):
            return IntentResult("reminder", 0.85, "reminder_keyword")

        if any(keyword in normalized for keyword in ("天气", "下雨", "气温", "温度")):
            return IntentResult("weather", 0.8, "weather_keyword")

        if any(keyword in normalized for keyword in ("搜索", "查一下", "网上", "最新")):
            return IntentResult("web_search", 0.78, "search_keyword")

        if any(keyword in normalized for keyword in ("系统状态", "运行状态", "健康检查", "状态怎么样")):
            return IntentResult("system_status", 0.85, "system_keyword")

        if normalized.endswith("?") or normalized.endswith("？"):
            return IntentResult("qa", 0.65, "question_mark")

        return IntentResult("chat", 0.55, "fallback_chat")
