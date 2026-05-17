from __future__ import annotations

import platform
from pathlib import Path
from typing import Any, Dict

from moss.agent.tools.base import Tool


class SystemStatusTool(Tool):
    name = "system_status"
    description = "返回 MOSS 当前运行环境和关键路径状态。"

    def __init__(self, project_root: Path, config: Dict[str, Any] | None = None):
        self.project_root = Path(project_root)
        self.config = config or {}

    def run(self, **kwargs) -> Dict[str, Any]:
        data_dir = self.project_root / "data"
        cache_dir = data_dir / "cache"
        memory_dir = data_dir / "memory"

        return {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "project_root": str(self.project_root),
            "data_dir_exists": data_dir.exists(),
            "cache_dir_exists": cache_dir.exists(),
            "memory_dir_exists": memory_dir.exists(),
            "agent_enabled": bool(self.config.get("agent", {}).get("agent", {}).get("enabled", False)),
            "vision_enabled": bool(self.config.get("vision", {}).get("vision", {}).get("enabled", False)),
        }
