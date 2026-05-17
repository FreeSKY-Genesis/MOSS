from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional, Union

import sounddevice as sd
import soundfile as sf


class AudioPlayer:
    def play_file(self, path: Union[str, Path]) -> None:
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"音频文件不存在: {path}")

        data, sample_rate = sf.read(str(path), dtype="float32")

        sd.play(data, sample_rate)
        sd.wait()

    def play_file_interruptible(
        self,
        path: Union[str, Path],
        stop_event: Optional[threading.Event] = None,
        chunk_ms: int = 80,
    ) -> bool:
        """
        分块播放音频。
        如果 stop_event 被设置，则立即停止播放。

        返回：
        - True: 被打断
        - False: 正常播放完成
        """

        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"音频文件不存在: {path}")

        data, sample_rate = sf.read(str(path), dtype="float32")

        chunk_size = max(1, int(sample_rate * chunk_ms / 1000))

        interrupted = False

        with sd.OutputStream(
            samplerate=sample_rate,
            channels=1 if data.ndim == 1 else data.shape[1],
            dtype="float32",
        ) as stream:
            start = 0

            while start < len(data):
                if stop_event is not None and stop_event.is_set():
                    interrupted = True
                    break

                end = min(start + chunk_size, len(data))
                stream.write(data[start:end])
                start = end

        return interrupted