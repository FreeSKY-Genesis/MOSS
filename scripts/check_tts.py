import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.utils.config import load_project_config, resolve_project_path
from moss.utils.env import load_env_file
from moss.audio.tts import TTSClient
from moss.audio.player import AudioPlayer


def main():
    load_env_file(ROOT / ".env")
    config = load_project_config(ROOT / "configs")

    tts_wav = resolve_project_path(
        ROOT,
        config["dev"]["paths"]["tts_wav"],
    )

    tts = TTSClient(config=config["audio"]["tts"])
    player = AudioPlayer()

    text = "你好，我是 MOSS。第二阶段语音播放测试已经启动。"

    print("正在执行 TTS...")
    result = tts.synthesize_to_file(
        text=text,
        output_path=tts_wav,
    )

    if result is not None:
        print(f"TTS 文件生成：{result}")
        print("开始播放...")
        player.play_file(result)
    else:
        print("当前 TTS 后端已直接朗读、仅输出文本，或没有生成音频文件。")

    print("TTS 测试完成。")


if __name__ == "__main__":
    main()
