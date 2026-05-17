from __future__ import annotations

from typing import Any, Dict, Iterable


def build_preference_pairs(
    turn_events: Iterable[Dict[str, Any]],
    min_reward_gap: float = 0.5,
) -> list[Dict[str, Any]]:
    """
    从 turn 日志构建最小偏好对。

    当前只用同一用户输入下 reward 高低做 chosen/rejected，供未来 DPO/LoRA
    云端训练前人工复核。它不在本地训练模型。
    """

    by_prompt: dict[str, list[Dict[str, Any]]] = {}
    for event in turn_events:
        prompt = str(event.get("user_text", "")).strip()
        reply = str(event.get("reply_text", "")).strip()
        if not prompt or not reply:
            continue
        by_prompt.setdefault(prompt, []).append(event)

    pairs: list[Dict[str, Any]] = []

    for prompt, events in by_prompt.items():
        if len(events) < 2:
            continue

        sorted_events = sorted(events, key=lambda item: float(item.get("reward_total", 0.0)))
        rejected = sorted_events[0]
        chosen = sorted_events[-1]
        gap = float(chosen.get("reward_total", 0.0)) - float(rejected.get("reward_total", 0.0))

        if gap < min_reward_gap:
            continue

        pairs.append(
            {
                "prompt": prompt,
                "chosen": chosen.get("reply_text", ""),
                "rejected": rejected.get("reply_text", ""),
                "metadata": {
                    "chosen_reward": chosen.get("reward_total"),
                    "rejected_reward": rejected.get("reward_total"),
                    "reward_gap": round(gap, 6),
                },
            }
        )

    return pairs
