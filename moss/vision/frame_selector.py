from __future__ import annotations

from pathlib import Path
from typing import Iterable, Union


class SingleFrameSelector:
    def select(self, frames: Iterable[Union[str, Path]]) -> Path:
        frame_paths = [Path(frame) for frame in frames]

        if not frame_paths:
            raise ValueError("没有可选择的视觉帧")

        return frame_paths[-1]
