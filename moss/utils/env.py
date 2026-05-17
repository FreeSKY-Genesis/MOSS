import os
from pathlib import Path
from typing import Union


def load_env_file(path: Union[str, Path]) -> None:
    """
    极简 .env 加载器。

    支持：
    KEY=value
    # comment

    不支持复杂 shell 表达式。
    """

    path = Path(path)

    if not path.exists():
        return

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            if line.startswith("#"):
                continue

            if "=" not in line:
                continue

            key, value = line.split("=", 1)

            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key and key not in os.environ:
                os.environ[key] = value