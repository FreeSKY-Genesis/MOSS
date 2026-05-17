from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Union


@dataclass(frozen=True)
class ProcessedImage:
    path: Path
    width: int | None
    height: int | None
    size_bytes: int
    format: str


class ImagePreprocessor:
    """
    控制视觉上传前的图片格式、尺寸和大小。

    默认 copy backend 不依赖第三方库，适合 fake camera 和单元测试。
    pillow backend 支持真实缩放和 JPEG 压缩。
    """

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self.backend = str(self.config.get("backend", "copy"))
        self.max_width = int(self.config.get("max_width", 1024))
        self.max_height = int(self.config.get("max_height", 768))
        self.jpeg_quality = int(self.config.get("jpeg_quality", 80))
        self.output_format = str(self.config.get("output_format", "jpeg")).lower()
        self.max_bytes = int(self.config.get("max_bytes", 1_500_000))

    def process(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
    ) -> ProcessedImage:
        input_path = Path(input_path)
        output_path = Path(output_path)

        if not input_path.exists():
            raise FileNotFoundError(f"图片不存在: {input_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        if self.backend == "copy":
            return self._copy(input_path, output_path)

        if self.backend == "pillow":
            return self._pillow(input_path, output_path)

        raise ValueError(f"不支持的 image preprocess backend: {self.backend}")

    def _copy(self, input_path: Path, output_path: Path) -> ProcessedImage:
        if output_path.suffix:
            final_path = output_path
        else:
            final_path = output_path.with_suffix(input_path.suffix or ".png")

        shutil.copyfile(input_path, final_path)
        size_bytes = final_path.stat().st_size

        if size_bytes > self.max_bytes:
            raise RuntimeError(
                f"图片超过配置大小限制: size={size_bytes}, max_bytes={self.max_bytes}。"
                "当前 image_preprocess.backend=copy 不会压缩图片；"
                "真实摄像头请把 configs/vision.yaml 中的 "
                "vision.image_preprocess.backend 改成 pillow。"
            )

        return ProcessedImage(
            path=final_path,
            width=None,
            height=None,
            size_bytes=size_bytes,
            format=(final_path.suffix.lstrip(".") or "unknown").lower(),
        )

    def _pillow(self, input_path: Path, output_path: Path) -> ProcessedImage:
        try:
            from PIL import Image
        except ImportError as exc:
            raise ImportError(
                "你配置了 image_preprocess.backend=pillow，但没有安装 Pillow。"
                "请执行：python -m pip install -r requirements.txt"
            ) from exc

        output_format = "JPEG" if self.output_format in {"jpg", "jpeg"} else "PNG"
        suffix = ".jpg" if output_format == "JPEG" else ".png"
        final_path = output_path.with_suffix(suffix)

        with Image.open(input_path) as image:
            image.thumbnail((self.max_width, self.max_height))

            if output_format == "JPEG" and image.mode not in {"RGB", "L"}:
                image = image.convert("RGB")

            save_kwargs: dict[str, Any] = {}
            if output_format == "JPEG":
                save_kwargs["quality"] = self.jpeg_quality
                save_kwargs["optimize"] = True

            image.save(final_path, format=output_format, **save_kwargs)
            width, height = image.size

        size_bytes = final_path.stat().st_size
        if size_bytes > self.max_bytes:
            raise RuntimeError(
                f"图片压缩后仍超过大小限制: size={size_bytes}, max_bytes={self.max_bytes}"
            )

        return ProcessedImage(
            path=final_path,
            width=int(width),
            height=int(height),
            size_bytes=size_bytes,
            format=output_format.lower(),
        )
