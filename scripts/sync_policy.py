import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.evolve.bandit import EpsilonGreedyBandit
from moss.utils.config import load_project_config


def main():
    config = load_project_config(ROOT / "configs")
    bandit_cfg = config["rewards"].get("bandit", {})

    if not bandit_cfg.get("enabled", False):
        print("Bandit 策略未启用。")
        return

    bandit = EpsilonGreedyBandit.from_config(ROOT, config)
    state = bandit.store.load()

    print("当前本地策略状态：")
    for arm_name, arm in state.items():
        print(f"- {arm_name}: count={arm.count}, value={arm.value:.4f}")

    decision = bandit.select()
    print(f"下一次默认会选择：{decision.arm}，原因：{decision.reason}")
    print("当前脚本只查看本地策略，不执行云端同步。")


if __name__ == "__main__":
    main()
