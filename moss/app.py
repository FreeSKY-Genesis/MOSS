from pathlib import Path

from moss.main import run_dev


def main():
    root = Path(__file__).resolve().parents[1]

    run_dev(
        project_root=root,
        config_dir=root / "configs",
        env_path=root / ".env",
    )