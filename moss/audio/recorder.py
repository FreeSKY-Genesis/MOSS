from __future__ import annotations

import queue
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

import numpy as np
import sounddevice as sd
import soundfile as sf

from moss.audio.audio_utils import sanitize_audio_array
from moss.audio.vad import EnergyVAD


@dataclass(frozen=True)
class RecordingResult:
    path: Path
    detected_speech: bool


class AudioRecorder:
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "int16",
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype

    def record_to_file(
        self,
        output_path: Union[str, Path],
        seconds: int,
    ) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        frames = int(seconds * self.sample_rate)

        audio = sd.rec(
            frames=frames,
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
        )

        sd.wait()

        audio = self._normalize_audio(audio)

        sf.write(
            file=str(output_path),
            data=audio,
            samplerate=self.sample_rate,
            subtype="PCM_16",
        )

        return output_path

    def record_until_silence(
        self,
        output_path: Union[str, Path],
        vad: EnergyVAD,
    ) -> Path:
        return self.record_until_silence_with_result(
            output_path=output_path,
            vad=vad,
        ).path

    def record_until_silence_with_result(
        self,
        output_path: Union[str, Path],
        vad: EnergyVAD,
        max_wait_seconds: Optional[float] = None,
        max_record_seconds: Optional[float] = None,
    ) -> RecordingResult:
        """
        VAD 自动录音：
        - 等待用户开口；
        - 检测到连续语音后开始保存；
        - 检测到连续静音后结束；
        - 自动写入 wav。
        """

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        wait_limit = vad.max_wait_seconds if max_wait_seconds is None else max_wait_seconds
        record_limit = (
            vad.max_record_seconds
            if max_record_seconds is None
            else max_record_seconds
        )

        chunk_samples = int(self.sample_rate * vad.chunk_ms / 1000)

        audio_queue: queue.Queue[np.ndarray] = queue.Queue()

        def callback(indata, frames, time_info, status):
            if status:
                print(f"[Recorder] stream status: {status}")
            audio_queue.put(indata.copy())

        pre_roll_buffer: deque[np.ndarray] = deque(maxlen=vad.pre_roll_chunks)
        recorded_chunks: list[np.ndarray] = []

        started = False
        speech_count = 0
        silence_count = 0

        wait_start = time.monotonic()
        record_start = None

        print("[Recorder] 等待用户开口...")

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            blocksize=chunk_samples,
            callback=callback,
        ):
            while True:
                now = time.monotonic()

                if not started:
                    if now - wait_start > wait_limit:
                        print("[Recorder] 等待超时，没有检测到语音。")
                        break
                else:
                    if record_start is not None and now - record_start > record_limit:
                        print("[Recorder] 达到最大录音时长，自动结束。")
                        break

                try:
                    chunk = audio_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                chunk = self._normalize_audio(chunk)
                is_speech = vad.is_speech(chunk)

                if not started:
                    pre_roll_buffer.append(chunk)

                    if is_speech:
                        speech_count += 1
                    else:
                        speech_count = 0

                    if speech_count >= vad.min_speech_chunks:
                        started = True
                        record_start = time.monotonic()
                        print("[Recorder] 检测到语音，开始录音。")

                        start_chunks = list(pre_roll_buffer)
                        if not start_chunks:
                            start_chunks = [chunk]
                        recorded_chunks.extend(start_chunks)

                else:
                    recorded_chunks.append(chunk)

                    if is_speech:
                        silence_count = 0
                    else:
                        silence_count += 1
                        print(silence_count, end=" ", flush=True)

                    if silence_count >= vad.silence_chunks:
                        print("[Recorder] 检测到静音，结束录音。")
                        break

        if recorded_chunks:
            audio = np.concatenate(recorded_chunks, axis=0)
        else:
            audio = np.zeros(
                (int(self.sample_rate * 0.1), self.channels),
                dtype=np.int16,
            )

        sf.write(
            file=str(output_path),
            data=audio,
            samplerate=self.sample_rate,
            subtype="PCM_16",
        )

        return RecordingResult(path=output_path, detected_speech=started)

    @staticmethod
    def _normalize_audio(audio: np.ndarray) -> np.ndarray:
        return sanitize_audio_array(audio)
