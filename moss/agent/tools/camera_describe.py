from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from moss.agent.tools.base import Tool
from moss.utils.ids import new_id
from moss.vision.camera import CameraClient
from moss.vision.image_preprocess import ImagePreprocessor
from moss.vision.vlm import VLMClient


class CameraDescribeTool(Tool):
    name = "camera_describe"
    description = "按需抓取一帧摄像头画面并调用 VLM 描述。"

    def __init__(
        self,
        camera: CameraClient,
        preprocessor: ImagePreprocessor,
        vlm: VLMClient,
        cache_dir: Path,
    ):
        self.camera = camera
        self.preprocessor = preprocessor
        self.vlm = vlm
        self.cache_dir = Path(cache_dir)

    def run(self, **kwargs) -> Dict[str, Any]:
        prompt = str(kwargs.get("prompt") or "请描述当前摄像头画面。").strip()
        image_id = new_id()
        raw_path = self.cache_dir / f"{image_id}_raw.png"
        processed_path = self.cache_dir / f"{image_id}_processed"

        frame = self.camera.capture_frame(raw_path)
        processed = self.preprocessor.process(frame.path, processed_path)
        description = self.vlm.describe(processed.path, prompt)

        return {
            "description": description.text,
            "provider": description.provider,
            "model": description.model,
            "raw_image_path": str(frame.path),
            "processed_image_path": str(processed.path),
            "size_bytes": processed.size_bytes,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
