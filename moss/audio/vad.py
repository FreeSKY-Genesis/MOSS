from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np
import sounddevice as sd


@dataclass
class EnergyVAD:
    """
    第二阶段使用的轻量能量阈值 VAD。

    优点：
    - 无模型依赖
    - 延迟低
    - 在 Orange Pi Zero 3 上也容易跑

    缺点：
    - 抗噪能力一般
    - TTS 外放时可能误触发，所以 interrupt_vad 阈值要更高
    """

    threshold: float = 0.012
    chunk_ms: int = 30
    min_speech_ms: int = 180
    silence_ms: int = 900
    pre_roll_ms: int = 300
    max_record_seconds: int = 20
    max_wait_seconds: int = 30

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "EnergyVAD":
        return cls(
            threshold=float(config.get("threshold", 0.012)),
            chunk_ms=int(config.get("chunk_ms", 30)),
            min_speech_ms=int(config.get("min_speech_ms", 180)),
            silence_ms=int(config.get("silence_ms", 900)),
            pre_roll_ms=int(config.get("pre_roll_ms", 300)),
            max_record_seconds=int(config.get("max_record_seconds", 20)),
            max_wait_seconds=int(config.get("max_wait_seconds", 30)),
        )

    def rms(self, audio: np.ndarray) -> float:
        if audio is None or audio.size == 0:
            return 0.0

        arr = audio.astype(np.float32)

        if np.issubdtype(audio.dtype, np.integer):
            arr = arr / 32768.0

        if arr.ndim == 2:
            arr = arr.mean(axis=1)

        return float(np.sqrt(np.mean(np.square(arr)) + 1e-12))

    def is_speech(self, audio: np.ndarray) -> bool:
        return self.rms(audio) >= self.threshold

    @property
    def min_speech_chunks(self) -> int:
        return max(1, int(self.min_speech_ms / self.chunk_ms))

    @property
    def silence_chunks(self) -> int:
        return max(1, int(self.silence_ms / self.chunk_ms))

    @property
    def pre_roll_chunks(self) -> int:
        return max(0, int(self.pre_roll_ms / self.chunk_ms))


class SpeechInterruptMonitor:
    """
    播放 TTS 时的打断监听器。

    它会在后台开一个 InputStream。
    如果连续检测到用户说话，就设置 stop_event。
    """

    def __init__(
        self,
        vad: EnergyVAD,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "int16",
    ):
        self.vad = vad
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype

        self.stop_event = threading.Event()
        self._stream: Optional[sd.InputStream] = None
        self._speech_count = 0
        self._lock = threading.Lock()

        self.chunk_samples = int(self.sample_rate * self.vad.chunk_ms / 1000)

    def _callback(self, indata, frames, time_info, status):
        if status:
            return

        is_speech = self.vad.is_speech(indata.copy())

        with self._lock:
            if is_speech:
                self._speech_count += 1
            else:
                self._speech_count = 0

            if self._speech_count >= self.vad.min_speech_chunks:
                self.stop_event.set()

    def start(self) -> None:
        self.stop_event.clear()
        self._speech_count = 0

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            blocksize=self.chunk_samples,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def __enter__(self) -> "SpeechInterruptMonitor":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()