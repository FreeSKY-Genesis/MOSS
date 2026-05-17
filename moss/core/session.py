from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class Turn:
    turn_id: int
    session_id: str
    created_at: str


@dataclass
class SessionManager:
    session_id: str = field(default_factory=lambda: str(uuid4()))
    turn_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def next_turn(self) -> Turn:
        self.turn_count += 1

        return Turn(
            turn_id=self.turn_count,
            session_id=self.session_id,
            created_at=datetime.now(timezone.utc).isoformat(),
        )