import sys
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.utils.config import load_project_config, resolve_project_path
from moss.utils.env import load_env_file
from moss.vision.camera import CameraClient
from moss.vision.image_preprocess import ImagePreprocessor
from moss.vision.vlm import VLMClient


def fail(message: str) -> NoReturn:
    print(message)
    raise SystemExit(1)


def main():
    load_env_file(ROOT / ".env")
    config = load_project_config(ROOT / "configs")
    vision_cfg = config["vision"]["vision"]

    cache_dir = resolve_project_path(
        ROOT,
        vision_cfg.get("cache_dir", "data/cache/image"),
    )
    cache_dir.mkdir(parents=True, exist_ok=True)

    raw_path = cache_dir / "camera_check_raw.png"
    processed_path = cache_dir / "camera_check_processed"

    camera = CameraClient(vision_cfg.get("camera", {}))
    preprocessor = ImagePreprocessor(vision_cfg.get("image_preprocess", {}))

    print("=" * 60)
    print("MOSS Camera Check")
    print(f"camera backend: {camera.backend}")
    print(f"image preprocess backend: {preprocessor.backend}")
    print(f"image cache: {cache_dir}")
    print("=" * 60)

    try:
        frame = camera.capture_frame(raw_path)
    except Exception as exc:
        print(f"摄像头抓帧失败：{type(exc).__name__}: {exc}")
        print("请确认终端/IDE 有摄像头权限，且 camera.device_index 配置正确。")
        fail("摄像头测试失败。")

    print(f"抓帧完成：{frame.path}")

    try:
        processed = preprocessor.process(frame.path, processed_path)
    except Exception as exc:
        print(f"图片预处理失败：{type(exc).__name__}: {exc}")
        print("真实摄像头建议使用 image_preprocess.backend=pillow。")
        fail("摄像头测试失败。")

    print(
        "图片预处理完成："
        f"path={processed.path}, size={processed.size_bytes}, format={processed.format}"
    )

    vlm_cfg = vision_cfg.get("vlm", {})
    if vlm_cfg.get("backend", "fake") != "disabled":
        vlm = VLMClient(vlm_cfg)
        try:
            result = vlm.describe(processed.path, "请用一句话描述这张测试图片。")
        except Exception as exc:
            print(f"VLM 调用失败：{type(exc).__name__}: {exc}")
            print("如果只想验证摄像头，请把 vision.vlm.backend 临时改成 fake。")
            fail("摄像头测试失败。")

        print(f"VLM 描述：{result.text}")

    print("摄像头测试完成。")


if __name__ == "__main__":
    main()
