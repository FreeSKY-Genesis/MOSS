import numpy as np

from moss.audio.recorder import AudioRecorder
from moss.audio.vad import EnergyVAD


def test_record_until_silence_does_not_duplicate_trigger_chunk(monkeypatch, tmp_path):
    sample_rate = 1000
    channels = 1
    speech = np.full((10, channels), 2000, dtype=np.int16)
    silence = np.zeros((10, channels), dtype=np.int16)
    captured = {}

    class FakeInputStream:
        def __init__(self, callback, **kwargs):
            self.callback = callback

        def __enter__(self):
            self.callback(speech, len(speech), None, None)
            self.callback(silence, len(silence), None, None)
            return self

        def __exit__(self, exc_type, exc, tb):
            return None

    def fake_write(file, data, samplerate, subtype):
        captured["data"] = data
        captured["samplerate"] = samplerate
        captured["subtype"] = subtype

    monkeypatch.setattr("moss.audio.recorder.sd.InputStream", FakeInputStream)
    monkeypatch.setattr("moss.audio.recorder.sf.write", fake_write)

    recorder = AudioRecorder(sample_rate=sample_rate, channels=channels, dtype="int16")
    vad = EnergyVAD(
        threshold=0.01,
        chunk_ms=10,
        min_speech_ms=10,
        silence_ms=10,
        pre_roll_ms=10,
        max_record_seconds=1,
        max_wait_seconds=1,
    )

    result = recorder.record_until_silence_with_result(tmp_path / "speech.wav", vad)

    assert result.detected_speech is True
    assert captured["samplerate"] == sample_rate
    assert captured["subtype"] == "PCM_16"
    assert captured["data"].shape == (20, channels)
    np.testing.assert_array_equal(captured["data"][:10], speech)
    np.testing.assert_array_equal(captured["data"][10:], silence)


def test_record_until_silence_keeps_trigger_chunk_when_pre_roll_disabled(monkeypatch, tmp_path):
    sample_rate = 1000
    channels = 1
    speech = np.full((10, channels), 2000, dtype=np.int16)
    silence = np.zeros((10, channels), dtype=np.int16)
    captured = {}

    class FakeInputStream:
        def __init__(self, callback, **kwargs):
            self.callback = callback

        def __enter__(self):
            self.callback(speech, len(speech), None, None)
            self.callback(silence, len(silence), None, None)
            return self

        def __exit__(self, exc_type, exc, tb):
            return None

    def fake_write(file, data, samplerate, subtype):
        captured["data"] = data

    monkeypatch.setattr("moss.audio.recorder.sd.InputStream", FakeInputStream)
    monkeypatch.setattr("moss.audio.recorder.sf.write", fake_write)

    recorder = AudioRecorder(sample_rate=sample_rate, channels=channels, dtype="int16")
    vad = EnergyVAD(
        threshold=0.01,
        chunk_ms=10,
        min_speech_ms=10,
        silence_ms=10,
        pre_roll_ms=0,
        max_record_seconds=1,
        max_wait_seconds=1,
    )

    result = recorder.record_until_silence_with_result(tmp_path / "speech.wav", vad)

    assert result.detected_speech is True
    assert captured["data"].shape == (20, channels)
    np.testing.assert_array_equal(captured["data"][:10], speech)
    np.testing.assert_array_equal(captured["data"][10:], silence)


def test_record_until_silence_reports_timeout_without_speech(monkeypatch, tmp_path):
    sample_rate = 1000
    channels = 1
    captured = {}

    class FakeInputStream:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return None

    def fake_write(file, data, samplerate, subtype):
        captured["data"] = data

    monkeypatch.setattr("moss.audio.recorder.sd.InputStream", FakeInputStream)
    monkeypatch.setattr("moss.audio.recorder.sf.write", fake_write)

    recorder = AudioRecorder(sample_rate=sample_rate, channels=channels, dtype="int16")
    vad = EnergyVAD(
        threshold=0.01,
        chunk_ms=10,
        min_speech_ms=10,
        silence_ms=10,
        pre_roll_ms=0,
        max_record_seconds=1,
        max_wait_seconds=30,
    )

    result = recorder.record_until_silence_with_result(
        tmp_path / "timeout.wav",
        vad,
        max_wait_seconds=0,
    )

    assert result.detected_speech is False
    assert captured["data"].shape == (100, channels)
