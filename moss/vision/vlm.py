from __future__ import annotations

import base64
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Union

import requests


@dataclass(frozen=True)
class VisionDescription:
    text: str
    provider: str
    model: str | None = None


class VLMClient:
    """
    VLM provider 封装。

    backend:
    - fake: 返回固定描述，适合测试。
    - chat_completions: 使用 chat/completions 协议的视觉模型接口。
    - openai_compatible: 旧配置别名，等价于 chat_completions。
    - disabled: 明确返回未配置错误。
    """

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self.backend = str(self.config.get("backend", "fake"))
        if self.backend == "openai_compatible":
            self.backend = "chat_completions"

    def describe(
        self,
        image_path: Union[str, Path],
        prompt: str,
    ) -> VisionDescription:
        image_path = Path(image_path)

        if self.backend == "fake":
            return VisionDescription(
                text=str(self.config.get("fake_response", "这是 fake VLM 返回的画面描述。")),
                provider="fake",
                model=None,
            )

        if self.backend == "disabled":
            raise RuntimeError("视觉 VLM 未启用，请检查 configs/vision.yaml。")

        if self.backend == "chat_completions":
            return self._describe_chat_completions(image_path=image_path, prompt=prompt)

        raise ValueError(f"不支持的 VLM backend: {self.backend}")

    def _describe_chat_completions(
        self,
        image_path: Path,
        prompt: str,
    ) -> VisionDescription:
        if not image_path.exists():
            raise FileNotFoundError(f"图片不存在: {image_path}")

        base_url = str(self.config["base_url"]).rstrip("/")
        chat_endpoint = str(self.config.get("chat_endpoint", "/chat/completions"))
        model = str(self.config["model"])
        api_key_env = str(self.config["api_key_env"])
        timeout_sec = int(self.config.get("timeout_sec", 60))
        max_tokens = int(self.config.get("max_tokens", 512))

        api_key = os.getenv(api_key_env)
        if not api_key:
            raise EnvironmentError(f"缺少环境变量 {api_key_env}。请检查 .env 文件。")

        mime_type = mimetypes.guess_type(str(image_path))[0] or "image/jpeg"
        image_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        image_url = f"data:{mime_type};base64,{image_b64}"

        url = f"{base_url}{chat_endpoint}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }
            ],
            "max_tokens": max_tokens,
            "stream": False,
        }

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout_sec,
        )

        if response.status_code >= 400:
            raise RuntimeError(
                f"VLM API 请求失败：status={response.status_code}, body={response.text}"
            )

        data = response.json()

        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"VLM API 返回格式异常：{data}") from exc

        return VisionDescription(
            text=str(text).strip(),
            provider="chat_completions",
            model=model,
        )
