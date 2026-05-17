import sys
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.utils.config import load_project_config, resolve_project_path
from moss.utils.env import load_env_file
from moss.audio.recorder import AudioRecorder
from moss.audio.player import AudioPlayer
from moss.audio.vad import EnergyVAD
import sounddevice as sd


def fail(message: str) -> NoReturn:
    print(message)
    raise SystemExit(1)


def main():
    load_env_file(ROOT / ".env")
    config = load_project_config(ROOT / "configs")

    input_wav = resolve_project_path(
        ROOT,
        config["dev"]["paths"]["input_wav"],
    )

    recorder_cfg = config["audio"]["recorder"]
    vad_cfg = config["audio"]["vad"]

    recorder = AudioRecorder(
        sample_rate=recorder_cfg["sample_rate"],
        channels=recorder_cfg["channels"],
        dtype=recorder_cfg["dtype"],
    )

    vad = EnergyVAD.from_config(vad_cfg)

    player = AudioPlayer()

    print("=" * 60)
    print("MOSS Audio Check")
    print("现在开始 VAD 录音测试。")
    print("请在提示后说话，说完停顿一下，程序会自动结束录音。")
    print("=" * 60)

    try:
        recorder.record_until_silence(
            output_path=input_wav,
            vad=vad,
        )
    except Exception as exc:
        print(f"音频输入打开失败：{type(exc).__name__}: {exc}")
        print("当前 sounddevice 可见设备如下：")
        try:
            print(sd.query_devices())
        except Exception as query_exc:
            print(f"设备查询也失败：{type(query_exc).__name__}: {query_exc}")
        print("请确认终端/IDE 有麦克风权限，且系统存在默认输入设备。")
        fail("音频测试失败。")

    print(f"录音完成：{input_wav}")
    print("开始播放录音...")
    try:
        player.play_file(input_wav)
    except Exception as exc:
        print(f"音频播放失败：{type(exc).__name__}: {exc}")
        print("请确认系统存在默认输出设备。")
        fail("音频测试失败。")

    print("音频测试完成。")


if __name__ == "__main__":
    main()
