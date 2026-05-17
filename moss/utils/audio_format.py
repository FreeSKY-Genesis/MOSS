from pathlib import Path
from typing import Union


def as_path(path: Union[str, Path]) -> Path:
    return Path(path)