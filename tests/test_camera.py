from moss.agent.tools.camera_describe import CameraDescribeTool
from moss.vision.camera import CameraClient
from moss.vision.image_preprocess import ImagePreprocessor
from moss.vision.vision_trigger import VisionTrigger
from moss.vision.vlm import VLMClient


def test_vision_trigger_matches_visual_keyword():
    result = VisionTrigger().evaluate("帮我看看这个是什么")

    assert result.should_use_vision is True
    assert result.matched_keyword is not None


def test_fake_camera_and_copy_preprocess(tmp_path):
    camera = CameraClient({"backend": "fake"})
    preprocessor = ImagePreprocessor({"backend": "copy", "max_bytes": 1000})

    frame = camera.capture_frame(tmp_path / "raw.png")
    processed = preprocessor.process(frame.path, tmp_path / "processed.png")

    assert frame.path.exists()
    assert processed.path.exists()
    assert processed.size_bytes > 0


def test_camera_describe_tool_uses_fake_vlm(tmp_path):
    tool = CameraDescribeTool(
        camera=CameraClient({"backend": "fake"}),
        preprocessor=ImagePreprocessor({"backend": "copy"}),
        vlm=VLMClient({"backend": "fake", "fake_response": "桌上有一个杯子。"}),
        cache_dir=tmp_path,
    )

    result = tool.run(prompt="看看桌上有什么")

    assert result["description"] == "桌上有一个杯子。"
    assert result["provider"] == "fake"


def test_vlm_accepts_chat_completions_backend_name():
    vlm = VLMClient({"backend": "chat_completions"})

    assert vlm.backend == "chat_completions"


def test_vlm_keeps_openai_compatible_as_legacy_alias():
    vlm = VLMClient({"backend": "openai_compatible"})

    assert vlm.backend == "chat_completions"
