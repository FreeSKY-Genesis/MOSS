from __future__ import annotations


POSITIVE_KEYWORDS = (
    "对",
    "不错",
    "很好",
    "可以",
    "正确",
    "就这样",
    "继续",
)
NEGATIVE_KEYWORDS = (
    "不对",
    "错了",
    "不是这个意思",
    "理解错",
    "答错",
)
TOO_LONG_KEYWORDS = (
    "太长",
    "说重点",
    "简短点",
    "短一点",
    "别展开",
)
NEED_DETAIL_KEYWORDS = (
    "展开",
    "详细",
    "多说",
    "讲清楚",
    "具体点",
)


def classify_explicit_feedback(text: str) -> str:
    normalized = text.strip()
    if not normalized:
        return "none"

    if any(keyword in normalized for keyword in NEGATIVE_KEYWORDS):
        return "negative"
    if any(keyword in normalized for keyword in TOO_LONG_KEYWORDS):
        return "too_long"
    if any(keyword in normalized for keyword in NEED_DETAIL_KEYWORDS):
        return "need_detail"
    if any(keyword in normalized for keyword in POSITIVE_KEYWORDS):
        return "positive"

    return "none"
