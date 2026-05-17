from __future__ import annotations

from pathlib import Path
from typing import Union

import numpy as np


def ensure_audio_path(path: Union[str, Path]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_audio_array(
    audio: np.ndarray,
    *,
    target_dtype: np.dtype | str | None = None,
) -> np.ndarray:
    """
    清理音频数组，避免 NaN/Inf 或异常幅值传入 VAD/STT。
    """
    if audio is None:
        raise ValueError("音频数据为空")

    arr = np.asarray(audio)

    if arr.ndim not in (1, 2):
        raise ValueError(f"非法音频维度: {arr.shape}")

    if arr.size == 0:
        raise ValueError("音频数据为空")

    if np.issubdtype(arr.dtype, np.floating):
        arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=-1.0)
        arr = np.clip(arr, -1.0, 1.0)
    elif np.issubdtype(arr.dtype, np.integer):
        info = np.iinfo(arr.dtype)
        arr = np.clip(arr, info.min, info.max)
    else:
        raise ValueError(f"不支持的音频 dtype: {arr.dtype}")

    if target_dtype is not None:
        arr = arr.astype(target_dtype, copy=False)

    return arr
