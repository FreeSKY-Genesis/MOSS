from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from moss.llm.model_registry import EdgeModelRegistry
from moss.utils.config import resolve_project_path
from moss.utils.jsonx import dump_json, load_json


def build_post_training_manifest(
    project_root: Path,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    models_cfg = config.get("models", {})
    post_cfg = models_cfg.get("post_training", {})
    registry = EdgeModelRegistry(models_cfg)
    active = registry.get_active()
    pairs_path = resolve_project_path(
        project_root,
        post_cfg.get("preference_pairs_path", "data/exports/preference_pairs/dpo_pairs.json"),
    )
    pair_count = 0
    if pairs_path.exists():
        data = load_json(pairs_path)
        pair_count = len(data) if isinstance(data, list) else 0

    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "enabled": bool(post_cfg.get("enabled", True)),
        "methods": list(post_cfg.get("methods", ["sft", "dpo", "lora", "qlora"])),
        "base_artifact": active.to_dict() if active else None,
        "preference_pairs_path": str(pairs_path),
        "preference_pair_count": pair_count,
        "output_policy": {
            "adapter_format": "lora_adapter",
            "merge_for_edge": False,
            "quantize_for_edge": True,
            "target_runtime": active.runtime if active else "",
        },
        "notes": [
            "MOSS 只导出训练 manifest，不在 Mac 主链路或 Orange Pi 端训练模型。",
            "SFT/DPO/LoRA/QLoRA 应在云端或离线训练机器执行。",
            "端侧只加载经过人工验收的量化模型或 adapter。"
        ],
    }


def export_post_training_manifest(
    project_root: Path,
    config: Dict[str, Any],
) -> Path:
    post_cfg = config.get("models", {}).get("post_training", {})
    export_dir = resolve_project_path(
        project_root,
        post_cfg.get("export_dir", "data/exports/post_training"),
    )
    output_path = export_dir / "post_training_manifest.json"
    dump_json(build_post_training_manifest(project_root, config), output_path)
    return output_path
