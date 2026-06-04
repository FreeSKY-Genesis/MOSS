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

    def load(self, context_key: str | None = None) -> Dict[str, PolicyArm]:
        if not self.path.exists():
            return self._default_state()

        data = load_json(self.path)
        if context_key:
            raw_context = data.get("contexts", {}).get(context_key, {})
            return self._state_from_raw(raw_context)

        return self._state_from_raw(data.get("arms", {}))

    def save(self, state: Dict[str, PolicyArm], context_key: str | None = None) -> None:
        data: Dict[str, Any] = {
            "default_arm": self.default_arm,
        }

        if self.path.exists():
            loaded = load_json(self.path)
            if isinstance(loaded, dict):
                data.update(loaded)

        data["default_arm"] = self.default_arm

        if context_key:
            contexts = data.get("contexts", {})
            if not isinstance(contexts, dict):
                contexts = {}
            contexts[context_key] = {name: asdict(arm) for name, arm in state.items()}
            data["contexts"] = contexts
            data.setdefault("arms", {name: asdict(arm) for name, arm in self._default_state().items()})
        else:
            data["arms"] = {name: asdict(arm) for name, arm in state.items()}

        dump_json(data, self.path)

    def _state_from_raw(self, raw_arms: Dict[str, Any]) -> Dict[str, PolicyArm]:
        if not isinstance(raw_arms, dict):
            raw_arms = {}

        state: Dict[str, PolicyArm] = {}

        for arm in self.arms:
            raw = raw_arms.get(arm, {})
            state[arm] = PolicyArm(
                name=arm,
                count=int(raw.get("count", 0)),
                value=float(raw.get("value", 0.0)),
            )

        return state

    def _default_state(self) -> Dict[str, PolicyArm]:
        return {arm: PolicyArm(name=arm) for arm in self.arms}
