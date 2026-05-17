import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.main import run_dev


if __name__ == "__main__":
    print("当前第一阶段 edge 入口暂时复用 run_dev。")
    run_dev(
        project_root=ROOT,
        config_dir=ROOT / "configs",
        env_path=ROOT / ".env",
    )