import numpy as np
import soundfile as sf

from moss.audio.stt import STTClient, normalize_simplified_chinese


def test_normalize_simplified_chinese_converts_common_traditional_chars():
    text = normalize_simplified_chinese("請幫我看看這個攝像頭有沒有聲音")

    assert text == "请帮我看看这个摄像头有没有声音"


def test_stt_postprocess_normalizes_manual_text():
    client = STTClient(
        {
            "backend": "manual",
            "faster_whisper": {
                "normalize_simplified": True,
            },
        }
    )

    assert client._postprocess_text("這個測試") == "这个测试"


def test_prepare_audio_for_faster_whisper_cleans_bad_audio(tmp_path):
    audio_path = tmp_path / "bad.wav"
    audio = np.array(
        [
            [0.2, 0.4],
            [np.nan, np.inf],
            [-np.inf, 2.0],
        ],
        dtype=np.float32,
    )
    sf.write(str(audio_path), audio, 16000, subtype="FLOAT")

    prepared_path = STTClient._prepare_audio_for_faster_whisper(audio_path)

    try:
        assert prepared_path != audio_path

        prepared_audio, sample_rate = sf.read(
            str(prepared_path),
            dtype="float32",
            always_2d=False,
        )

        assert sample_rate == 16000
        assert prepared_audio.ndim == 1
        assert np.all(np.isfinite(prepared_audio))
        assert np.all(prepared_audio <= 1.0)
        assert np.all(prepared_audio >= -1.0)
    finally:
        prepared_path.unlink(missing_ok=True)


def test_prepare_audio_for_faster_whisper_keeps_clean_mono_audio(tmp_path):
    audio_path = tmp_path / "clean.wav"
    audio = np.array([0.0, 0.1, -0.1], dtype=np.float32)
    sf.write(str(audio_path), audio, 16000, subtype="FLOAT")

    prepared_path = STTClient._prepare_audio_for_faster_whisper(audio_path)

    assert prepared_path == audio_path
