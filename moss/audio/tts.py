from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, Optional, Union


class TTSClient:
    """
    第二阶段 TTS 客户端。

    backend:
    - pyttsx3_file: 生成 wav 文件，支持后续分块播放与打断
    - pyttsx3_say: 直接朗读，不支持真正打断
    - macos_say: 使用 macOS say 命令生成 wav 文件，支持后续分块播放与打断
    - manual: 只打印文本
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.backend = config.get("backend", "pyttsx3_file")

    def synthesize_to_file(
        self,
        text: str,
        output_path: Union[str, Path],
    ) -> Optional[Path]:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if self.backend == "manual":
            print(f"[TTS: manual] {text}")
            return None

        if self.backend == "pyttsx3_say":
            self._pyttsx3_say(text)
            return None

        if self.backend == "macos_say":
            return self._macos_say_file(text, output_path)

        if self.backend == "pyttsx3_file":
            return self._pyttsx3_file(text, output_path)

        raise ValueError(f"不支持的 TTS backend: {self.backend}")

    def _build_engine(self):
        try:
            import pyttsx3
        except ImportError as exc:
            raise ImportError(
                "你配置了 pyttsx3，但没有安装。请执行：pip install pyttsx3"
            ) from exc

        engine = pyttsx3.init()

        voice_id = self.config.get("voice_id")
        rate = int(self.config.get("rate", 180))
        volume = float(self.config.get("volume", 1.0))

        if voice_id:
            engine.setProperty("voice", str(voice_id))

        engine.setProperty("rate", rate)
        engine.setProperty("volume", volume)

        return engine

    def _pyttsx3_say(self, text: str) -> None:
        engine = self._build_engine()
        engine.say(text)
        engine.runAndWait()

    def _macos_say_file(self, text: str, output_path: Path) -> Path:
        if output_path.exists():
            output_path.unlink()

        voice_name = str(self.config.get("voice_name", "Tingting"))
        rate = str(int(self.config.get("rate", 180)))

        command = [
            "say",
            "-v",
            voice_name,
            "-r",
            rate,
            "-o",
            str(output_path),
            "--file-format=WAVE",
            text,
        ]

        try:
            subprocess.run(command, check=True)
        except FileNotFoundError as exc:
            raise RuntimeError(
                "当前 TTS backend 是 macos_say，但系统没有 say 命令。"
                "如果不在 macOS 上运行，请把 configs/audio.yaml 中 "
                "tts.backend 改成 pyttsx3_say、pyttsx3_file 或 manual。"
            ) from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"macOS say 执行失败，请确认 voice_name 可用：{voice_name}"
            ) from exc

        if not output_path.exists():
            raise RuntimeError(f"macOS say 没有成功生成音频文件：{output_path}")

        return output_path

    def _pyttsx3_file(self, text: str, output_path: Path) -> Path:
        if output_path.exists():
            output_path.unlink()

        engine = self._build_engine()
        engine.save_to_file(text, str(output_path))
        engine.runAndWait()

        if not output_path.exists():
            raise RuntimeError(
                f"pyttsx3 没有成功生成音频文件：{output_path}。"
                "如果你的系统不支持 save_to_file，请把 configs/audio.yaml 中 "
                "tts.backend 改成 pyttsx3_say。"
            )

        return output_path
