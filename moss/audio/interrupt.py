from __future__ import annotations

import select
import sys
import threading
from typing import Optional, TextIO


class KeyboardInterruptMonitor:
    """
    播放 TTS 时的手动打断监听器。

    默认按回车触发 stop_event。它只依赖 stdin，适合开发机和终端调试；
    真正的硬件按键可以后续实现成同样暴露 stop_event 的 monitor。
    """

    def __init__(
        self,
        stop_event: Optional[threading.Event] = None,
        prompt: str = "interrupt> ",
        stream: Optional[TextIO] = None,
        prompt_stream: Optional[TextIO] = None,
        poll_interval_sec: float = 0.05,
    ):
        self.stop_event = stop_event or threading.Event()
        self.prompt = prompt
        self.stream = stream or sys.stdin
        self.prompt_stream = prompt_stream or sys.stdout
        self.poll_interval_sec = poll_interval_sec

        self._closed = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._closed.clear()

        self._thread = threading.Thread(
            target=self._run,
            name="moss-keyboard-interrupt",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._closed.set()

    def _run(self) -> None:
        if self.prompt:
            print(self.prompt, end="", flush=True, file=self.prompt_stream)

        try:
            self.stream.fileno()
        except (AttributeError, OSError):
            self.stream.readline()
            if not self._closed.is_set():
                self.stop_event.set()
            return

        while not self._closed.is_set():
            try:
                readable, _, _ = select.select(
                    [self.stream],
                    [],
                    [],
                    self.poll_interval_sec,
                )
            except (OSError, ValueError):
                return

            if readable:
                self.stream.readline()
                if not self._closed.is_set():
                    self.stop_event.set()
                return

    def __enter__(self) -> "KeyboardInterruptMonitor":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()


class CombinedStopEvent:
    """
    把多个 threading.Event 暴露成一个最小 stop_event 接口。
    """

    def __init__(self, *events: threading.Event):
        self.events = events

    def is_set(self) -> bool:
        return any(event.is_set() for event in self.events)
