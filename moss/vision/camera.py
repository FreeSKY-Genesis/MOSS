from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Union


_TINY_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


@dataclass(frozen=True)
class CameraFrame:
    path: Path
    backend: str
    width: int | None = None
    height: int | None = None


class CameraClient:
    """
    按需抓取单帧。

    backend:
    - fake: 写入一张 1x1 PNG，用于测试和无硬件复现。
    - opencv: 使用 cv2.VideoCapture 读取 USB 摄像头。
    """

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self.backend = str(self.config.get("backend", "fake"))

    def capture_frame(self, output_path: Union[str, Path]) -> CameraFrame:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if self.backend == "fake":
            return self._capture_fake(output_path)

        if self.backend == "opencv":
            return self._capture_opencv(output_path)

        raise ValueError(f"不支持的 camera backend: {self.backend}")

    def _capture_fake(self, output_path: Path) -> CameraFrame:
        if output_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            output_path = output_path.with_suffix(".png")

        output_path.write_bytes(base64.b64decode(_TINY_PNG_BASE64))

        return CameraFrame(
            path=output_path,
            backend="fake",
            width=1,
            height=1,
        )

    def _capture_opencv(self, output_path: Path) -> CameraFrame:
        try:
            import cv2
        except ImportError as exc:
            raise ImportError(
                "你配置了 camera.backend=opencv，但没有安装 opencv-python。"
                "请执行：python -m pip install -r requirements.txt"
            ) from exc

        device_index = int(self.config.get("device_index", 0))
        warmup_frames = int(self.config.get("warmup_frames", 3))

        cap = cv2.VideoCapture(device_index)
        if not cap.isOpened():
            cap.release()
            raise RuntimeError(f"无法打开摄像头 device_index={device_index}")

        frame = None
        try:
            for _ in range(max(1, warmup_frames)):
                ok, frame = cap.read()
                if not ok:
                    frame = None

            if frame is None:
                raise RuntimeError(f"摄像头 device_index={device_index} 没有返回有效画面")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            ok = cv2.imwrite(str(output_path), frame)
            if not ok:
                raise RuntimeError(f"摄像头画面写入失败: {output_path}")

            height, width = frame.shape[:2]

            return CameraFrame(
                path=output_path,
                backend="opencv",
                width=int(width),
                height=int(height),
            )
        finally:
            cap.release()
