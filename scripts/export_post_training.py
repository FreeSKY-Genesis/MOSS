import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.evolve.post_training import export_post_training_manifest
from moss.utils.config import load_project_config


def main():
    config = load_project_config(ROOT / "configs")
    output_path = export_post_training_manifest(ROOT, config)
    print(f"已导出 post-training manifest：{output_path}")


if __name__ == "__main__":
    main()
