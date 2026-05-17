from moss.audio.tts import TTSClient


class FakeEngine:
    def __init__(self):
        self.properties = {}

    def setProperty(self, name, value):
        self.properties[name] = value


def test_build_engine_applies_configured_voice(monkeypatch):
    fake_engine = FakeEngine()

    class FakePyttsx3:
        @staticmethod
        def init():
            return fake_engine

    monkeypatch.setitem(__import__("sys").modules, "pyttsx3", FakePyttsx3)

    client = TTSClient(
        config={
            "backend": "pyttsx3_say",
            "voice_id": "com.apple.voice.compact.zh-CN.Tingting",
            "rate": 160,
            "volume": 0.8,
        }
    )

    assert client._build_engine() is fake_engine
    assert fake_engine.properties["voice"] == "com.apple.voice.compact.zh-CN.Tingting"
    assert fake_engine.properties["rate"] == 160
    assert fake_engine.properties["volume"] == 0.8


def test_macos_say_uses_configured_voice_and_rate(monkeypatch, tmp_path):
    calls = []
    output_path = tmp_path / "unused.wav"

    def fake_run(command, check):
        calls.append((command, check))
        command_output_path = command[command.index("-o") + 1]
        open(command_output_path, "wb").close()

    monkeypatch.setattr("moss.audio.tts.subprocess.run", fake_run)

    client = TTSClient(
        config={
            "backend": "macos_say",
            "voice_name": "Tingting",
            "rate": 170,
        }
    )

    result = client.synthesize_to_file("你好", output_path)

    assert result == output_path
    assert calls == [
        (
            [
                "say",
                "-v",
                "Tingting",
                "-r",
                "170",
                "-o",
                str(output_path),
                "--file-format=WAVE",
                "你好",
            ],
            True,
        )
    ]
