from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Optional, Protocol, Union

from moss.audio.vad import EnergyVAD


class RecorderLike(Protocol):
    def record_until_silence(
        self,
        output_path: Union[str, Path],
        vad: EnergyVAD,
    ) -> Path:
        ...


class STTLike(Protocol):
    def transcribe(self, audio_path: Union[str, Path]) -> str:
        ...


def normalize_wake_text(text: str) -> str:
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", text.casefold())


class WakeSession:
    def __init__(self, idle_timeout_seconds: int = 300):
        self.idle_timeout_seconds = max(0, int(idle_timeout_seconds))
        self.active = False

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "WakeSession":
        return cls(
            idle_timeout_seconds=int(
                config.get("session_idle_timeout_seconds", 300)
            )
        )

    def mark_woken(self) -> None:
        self.active = True

    def mark_idle(self) -> None:
        self.active = False

    def should_wait_for_wake(self) -> bool:
        return not self.active

    def listen_wait_seconds(self, default_seconds: int) -> int:
        if not self.active:
            return default_seconds

        return self.idle_timeout_seconds


class WakeWordGate:
    """
    语音唤醒 gate。

    enabled=false:
    - 不等待唤醒，直接开始监听

    enabled=true and mode=voice:
    - 录制一小段唤醒音频
    - 通过当前 STT 后端转写
    - 匹配 moss 或配置里的 aliases 后开始监听

    enabled=true and mode=keyboard:
    - 仅作为显式调试模式，输入指定关键词后开始监听
    """

    def __init__(
        self,
        config: Dict[str, Any],
        recorder: Optional[RecorderLike] = None,
        stt: Optional[STTLike] = None,
        vad: Optional[EnergyVAD] = None,
        audio_path: Optional[Union[str, Path]] = None,
    ):
        self.enabled = bool(config.get("enabled", True))
        self.mode = config.get("mode", "voice")
        self.keyword = str(config.get("keyword", "moss")).strip()
        self.case_sensitive = bool(config.get("case_sensitive", False))
        self.recorder = recorder
        self.stt = stt
        self.vad = vad
        self.audio_path = Path(audio_path) if audio_path is not None else None

        aliases = config.get("aliases", [])
        self.aliases = [self.keyword, *[str(alias) for alias in aliases]]

    def _is_wake_word(self, command: str) -> bool:
        command = command.strip()

        if not command or not self.keyword:
            return False

        if self.case_sensitive:
            return self.keyword in command

        normalized_keyword = normalize_wake_text(self.keyword)
        if not normalized_keyword:
            return False

        return normalized_keyword in normalize_wake_text(command)

    def is_wake_text(self, text: str) -> bool:
        normalized_text = normalize_wake_text(text)

        if not normalized_text:
            return False

        for alias in self.aliases:
            normalized_alias = normalize_wake_text(alias)
            if normalized_alias and normalized_alias in normalized_text:
                return True

        return False

    def wait(self) -> bool:
        if not self.enabled:
            print("[WakeWord] 唤醒已关闭，直接开始监听。")
            return True

        if self.mode == "voice":
            return self._wait_voice()

        if self.mode == "keyboard":
            print(f"请输入唤醒词「{self.keyword}」开始，或输入 q 退出。")
            while True:
                command = input("wake> ").strip()

                if command.lower() in {"q", "quit", "exit"}:
                    return False

                if self._is_wake_word(command):
                    return True

                print("未唤醒。")

        raise ValueError(f"不支持的 wakeword mode: {self.mode}")

    def _wait_voice(self) -> bool:
        if self.recorder is None or self.stt is None or self.vad is None or self.audio_path is None:
            raise ValueError(
                "wakeword.mode=voice 需要 recorder、stt、vad 和 audio_path。"
            )

        print(f"请说唤醒词「{self.keyword}」。按 Ctrl+C 退出。")

        while True:
            self.recorder.record_until_silence(
                output_path=self.audio_path,
                vad=self.vad,
            )
            wake_text = self.stt.transcribe(self.audio_path).strip()

            if self.is_wake_text(wake_text):
                print(f"[WakeWord] 已唤醒：{wake_text}")
                return True

            if wake_text:
                print(f"[WakeWord] 未唤醒，识别结果：{wake_text}")
            else:
                print("[WakeWord] 未识别到唤醒词。")
