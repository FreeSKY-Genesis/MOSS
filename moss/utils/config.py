from pathlib import Path
from typing import Any, Dict, Union

import yaml


def load_yaml(path: Union[str, Path]) -> Dict[str, Any]:
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if data is None:
        return {}

    if not isinstance(data, dict):
        raise ValueError(f"YAML 顶层必须是 dict: {path}")

    return data


def load_project_config(config_dir: Union[str, Path]) -> Dict[str, Any]:
    config_dir = Path(config_dir)

    return {
        "dev": load_yaml(config_dir / "dev.yaml"),
        "audio": load_yaml(config_dir / "audio.yaml"),
        "models": load_yaml(config_dir / "models.yaml"),
        "agent": load_yaml(config_dir / "agent.yaml"),
        "vision": load_yaml(config_dir / "vision.yaml"),
        "rewards": load_yaml(config_dir / "rewards.yaml"),
        "logging": load_yaml(config_dir / "logging.yaml"),
        "edge": load_yaml(config_dir / "edge.yaml"),
    }


def resolve_project_path(project_root: Union[str, Path], path: Union[str, Path]) -> Path:
    path = Path(path)

    if path.is_absolute():
        return path

    return Path(project_root) / path


def ensure_parent_dir(path: Union[str, Path]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)