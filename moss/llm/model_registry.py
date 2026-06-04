from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class EdgeModelArtifact:
    name: str
    family: str
    stage: str
    format: str
    path: str
    runtime: str = ""
    quantization: str = ""
    base_model: str = ""
    enabled: bool = True
    metadata: Dict[str, Any] | None = None

    @classmethod
    def from_config(cls, name: str, data: Dict[str, Any]) -> "EdgeModelArtifact":
        return cls(
            name=name,
            family=str(data.get("family", "")),
            stage=str(data.get("stage", "")),
            format=str(data.get("format", "")),
            path=str(data.get("path", "")),
            runtime=str(data.get("runtime", "")),
            quantization=str(data.get("quantization", "")),
            base_model=str(data.get("base_model", "")),
            enabled=bool(data.get("enabled", True)),
            metadata=dict(data),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "family": self.family,
            "stage": self.stage,
            "format": self.format,
            "path": self.path,
            "runtime": self.runtime,
            "quantization": self.quantization,
            "base_model": self.base_model,
            "enabled": self.enabled,
            "metadata": self.metadata or {},
        }


class EdgeModelRegistry:
    def __init__(self, models_config: Dict[str, Any]):
        edge_cfg = models_config.get("edge_models", {})
        self.active = str(edge_cfg.get("active", ""))
        self.artifacts = {
            name: EdgeModelArtifact.from_config(name, data)
            for name, data in edge_cfg.get("artifacts", {}).items()
            if isinstance(data, dict)
        }

    def list_artifacts(self) -> list[EdgeModelArtifact]:
        return list(self.artifacts.values())

    def get_active(self) -> EdgeModelArtifact | None:
        if not self.active:
            return None
        return self.artifacts.get(self.active)
