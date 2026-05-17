import numpy as np
import pytest

from moss.audio.audio_utils import sanitize_audio_array


def test_sanitize_audio_array_replaces_non_finite_float_values():
    audio = np.array([0.25, np.nan, np.inf, -np.inf, 2.0, -2.0], dtype=np.float32)

    cleaned = sanitize_audio_array(audio)

    assert cleaned.dtype == np.float32
    assert np.all(np.isfinite(cleaned))
    assert np.all(cleaned <= 1.0)
    assert np.all(cleaned >= -1.0)
    assert cleaned.tolist() == [0.25, 0.0, 1.0, -1.0, 1.0, -1.0]


def test_sanitize_audio_array_rejects_empty_audio():
    with pytest.raises(ValueError, match="音频数据为空"):
        sanitize_audio_array(np.array([], dtype=np.float32))


def test_sanitize_audio_array_rejects_invalid_shape():
    with pytest.raises(ValueError, match="非法音频维度"):
        sanitize_audio_array(np.zeros((1, 1, 1), dtype=np.float32))
