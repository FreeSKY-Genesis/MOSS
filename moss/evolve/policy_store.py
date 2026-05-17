from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

from moss.utils.jsonx import dump_json, load_json


@dataclass
class PolicyArm:
    name: str
    count: int = 0
    value: float = 0.0

    def update(self, reward: float) -> None:
        self.count += 1
        self.value += (reward - self.value) / self.count


class PolicyStore:
    def __init__(self, path: Path, arms: list[str], default_arm: str):
        self.path = Path(path)
        self.arms = arms
        self.default_arm = default_arm

    def load(self) -> Dict[str, PolicyArm]:
        if not self.path.exists():
            return self._default_state()

        data = load_json(self.path)
        state: Dict[str, PolicyArm] = {}

        for arm in self.arms:
            raw = data.get("arms", {}).get(arm, {})
            state[arm] = PolicyArm(
                name=arm,
                count=int(raw.get("count", 0)),
                value=float(raw.get("value", 0.0)),
            )

        return state

    def save(self, state: Dict[str, PolicyArm]) -> None:
        dump_json(
            {
                "default_arm": self.default_arm,
                "arms": {name: asdict(arm) for name, arm in state.items()},
            },
            self.path,
        )

    def _default_state(self) -> Dict[str, PolicyArm]:
        return {arm: PolicyArm(name=arm) for arm in self.arms}
