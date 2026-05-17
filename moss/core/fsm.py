from dataclasses import dataclass
from enum import Enum


class MOSSState(str, Enum):
    IDLE = "IDLE"
    WAITING_WAKE_WORD = "WAITING_WAKE_WORD"
    LISTENING = "LISTENING"
    TRANSCRIBING = "TRANSCRIBING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    ERROR = "ERROR"


@dataclass
class StateMachine:
    state: MOSSState = MOSSState.IDLE

    def set_state(self, state: MOSSState) -> None:
        self.state = state
        print(f"[FSM] -> {self.state.value}")

    def is_speaking(self) -> bool:
        return self.state == MOSSState.SPEAKING

    def is_listening(self) -> bool:
        return self.state == MOSSState.LISTENING