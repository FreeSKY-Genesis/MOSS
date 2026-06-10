import pytest

from moss.audio.wakeword import WakeSession, WakeWordGate, normalize_wake_text


class FakeRecorder:
    def __init__(self):
        self.calls = []

    def record_until_silence(self, output_path, vad):
        self.calls.append((output_path, vad))
        return output_path


class FakeSTT:
    def __init__(self, texts):
        self.texts = list(texts)
        self.calls = []

    def transcribe(self, audio_path):
        self.calls.append(audio_path)
        return self.texts.pop(0)


def test_wakeword_defaults_to_moss_voice_keyword():
    gate = WakeWordGate({})

    assert gate.enabled is True
    assert gate.mode == "voice"
    assert gate.keyword == "moss"
    assert gate.is_wake_text("MOSS")
    assert gate.is_wake_text("hey, moss!")


def test_wakeword_can_require_case_sensitive_match():
    gate = WakeWordGate({"mode": "keyboard", "keyword": "moss", "case_sensitive": True})

    assert gate._is_wake_word("moss")
    assert gate._is_wake_word("hello moss")
    assert not gate._is_wake_word("MOSS")


def test_wakeword_matches_keyboard_phrase_when_keyword_is_in_sentence():
    gate = WakeWordGate({"mode": "keyboard", "keyword": "moss"})

    assert gate._is_wake_word("你好，moss，帮我看看")
    assert gate._is_wake_word("M O.S-S!")
    assert not gate._is_wake_word("你好")


def test_wakeword_matches_configured_voice_aliases():
    gate = WakeWordGate({"keyword": "moss", "aliases": ["莫斯", "摩斯"]})

    assert gate.is_wake_text("你好莫斯")
    assert gate.is_wake_text("摩斯")
    assert not gate.is_wake_text("你好")


def test_voice_wake_records_and_retries_until_keyword(tmp_path):
    recorder = FakeRecorder()
    stt = FakeSTT(["你好", "MOSS"])
    audio_path = tmp_path / "wake.wav"
    vad = object()
    gate = WakeWordGate(
        {"keyword": "moss"},
        recorder=recorder,
        stt=stt,
        vad=vad,
        audio_path=audio_path,
    )

    assert gate.wait() is True
    assert recorder.calls == [(audio_path, vad), (audio_path, vad)]
    assert stt.calls == [audio_path, audio_path]


def test_voice_wake_requires_audio_dependencies(tmp_path):
    gate = WakeWordGate({"mode": "voice"}, audio_path=tmp_path / "wake.wav")

    with pytest.raises(ValueError, match="wakeword.mode=voice"):
        gate.wait()


def test_normalize_wake_text_removes_spaces_and_punctuation():
    assert normalize_wake_text("M O.S-S!") == "moss"


def test_wake_session_keeps_listening_until_idle_timeout_expires():
    session = WakeSession.from_config({"session_idle_timeout_seconds": 300})

    assert session.should_wait_for_wake()
    assert session.listen_wait_seconds(30) == 30

    session.mark_woken()

    assert not session.should_wait_for_wake()
    assert session.listen_wait_seconds(30) == 300

    session.mark_idle()

    assert session.should_wait_for_wake()
    assert session.listen_wait_seconds(30) == 30
