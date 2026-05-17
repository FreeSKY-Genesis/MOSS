from __future__ import annotations

from pathlib import Path
import tempfile
from typing import Any, Dict, Union

import numpy as np
import soundfile as sf

from moss.audio.audio_utils import sanitize_audio_array


TRADITIONAL_TO_SIMPLIFIED = str.maketrans(
    {
        "這": "这",
        "個": "个",
        "麼": "么",
        "嗎": "吗",
        "沒": "没",
        "說": "说",
        "話": "话",
        "聽": "听",
        "見": "见",
        "幫": "帮",
        "請": "请",
        "讓": "让",
        "對": "对",
        "時": "时",
        "間": "间",
        "後": "后",
        "還": "还",
        "會": "会",
        "開": "开",
        "關": "关",
        "錄": "录",
        "視": "视",
        "覺": "觉",
        "攝": "摄",
        "頭": "头",
        "圖": "图",
        "片": "片",
        "記": "记",
        "憶": "忆",
        "長": "长",
        "聲": "声",
        "音": "音",
        "機": "机",
        "體": "体",
        "測": "测",
        "試": "试",
        "實": "实",
        "現": "现",
        "發": "发",
        "經": "经",
        "過": "过",
        "為": "为",
        "與": "与",
        "裡": "里",
        "裏": "里",
        "邊": "边",
        "樣": "样",
        "應": "应",
        "該": "该",
        "將": "将",
        "來": "来",
        "從": "从",
        "區": "区",
        "啟": "启",
        "動": "动",
        "態": "态",
        "錯": "错",
        "誤": "误",
        "處": "处",
        "理": "理",
    }
)


class STTClient:
    """
    第二阶段 STT 客户端。

    backend:
    - manual: 手动输入文本
    - faster_whisper: 本地自动 STT
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.backend = config.get("backend", "manual")
        self._whisper_model = None

    def transcribe(self, audio_path: Union[str, Path]) -> str:
        audio_path = Path(audio_path)

        if self.backend == "manual":
            return self._postprocess_text(self._manual_transcribe(audio_path))

        if self.backend == "faster_whisper":
            return self._postprocess_text(self._faster_whisper_transcribe(audio_path))

        raise ValueError(f"不支持的 STT backend: {self.backend}")

    def _manual_transcribe(self, audio_path: Path) -> str:
        print(f"\n[STT: manual] 音频文件：{audio_path}")
        print("请手动输入刚才说的话。")
        return input("转写文本 > ").strip()

    def _faster_whisper_transcribe(self, audio_path: Path) -> str:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise ImportError(
                "你配置了 faster_whisper，但没有安装。请执行：pip install faster-whisper"
            ) from exc

        fw_cfg = self.config.get("faster_whisper", {})

        model_size = fw_cfg.get("model_size", "tiny")
        device = fw_cfg.get("device", "cpu")
        compute_type = fw_cfg.get("compute_type", "int8")
        language = fw_cfg.get("language", "zh")
        initial_prompt = fw_cfg.get("initial_prompt")
        prepared_audio_path = self._prepare_audio_for_faster_whisper(audio_path)

        try:
            if self._whisper_model is None:
                print(
                    f"[STT] 正在加载 faster-whisper 模型: "
                    f"model_size={model_size}, device={device}, compute_type={compute_type}"
                )
                self._whisper_model = WhisperModel(
                    model_size,
                    device=device,
                    compute_type=compute_type,
                )

            segments, info = self._whisper_model.transcribe(
                str(prepared_audio_path),
                language=language,
                vad_filter=True,
                initial_prompt=initial_prompt,
            )

            parts: list[str] = []

            for segment in segments:
                text = segment.text.strip()
                if text:
                    parts.append(text)
        finally:
            if prepared_audio_path != audio_path:
                prepared_audio_path.unlink(missing_ok=True)

        final_text = "".join(parts).strip()

        print(f"[STT] language={getattr(info, 'language', None)}, text={final_text}")

        return final_text

    @staticmethod
    def _prepare_audio_for_faster_whisper(audio_path: Path) -> Path:
        audio, sample_rate = sf.read(str(audio_path), dtype="float32", always_2d=False)
        clean_audio = sanitize_audio_array(audio, target_dtype=np.float32)

        if clean_audio.ndim == 2:
            clean_audio = clean_audio.mean(axis=1, dtype=np.float32)

        should_rewrite = (
            clean_audio.ndim != np.asarray(audio).ndim
            or clean_audio.dtype != np.asarray(audio).dtype
            or not np.array_equal(clean_audio, np.asarray(audio))
        )

        if not should_rewrite:
            return audio_path

        temp_file = tempfile.NamedTemporaryFile(
            prefix="moss_stt_clean_",
            suffix=".wav",
            delete=False,
        )
        temp_path = Path(temp_file.name)
        temp_file.close()

        sf.write(
            file=str(temp_path),
            data=clean_audio,
            samplerate=sample_rate,
            subtype="PCM_16",
        )
        print(f"[STT] 检测到异常音频数据，已清洗后再转写：{temp_path}")
        return temp_path

    def _postprocess_text(self, text: str) -> str:
        text = text.strip()

        if self.config.get("faster_whisper", {}).get("normalize_simplified", True):
            text = normalize_simplified_chinese(text)

        return text


def normalize_simplified_chinese(text: str) -> str:
    return text.translate(TRADITIONAL_TO_SIMPLIFIED)
