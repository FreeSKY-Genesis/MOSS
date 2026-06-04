import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.evolve.bandit import EpsilonGreedyBandit
from moss.utils.config import load_project_config


def main():
    config = load_project_config(ROOT / "configs")
    rewards_cfg = config["rewards"]
    policies_cfg = rewards_cfg.get("policies", {})

    if not policies_cfg and not rewards_cfg.get("bandit", {}).get("enabled", False):
        print("Bandit 策略未启用。")
        return

    policy_names = list(policies_cfg.keys()) or ["style"]

    print("当前本地策略状态：")
    for policy_name in policy_names:
        policy_cfg = policies_cfg.get(policy_name, {})
        if policies_cfg and not policy_cfg.get("enabled", False):
            continue

        bandit = EpsilonGreedyBandit.from_config(ROOT, config, policy_name=policy_name)
        state = bandit.store.load()
        print(f"\n[{policy_name}]")
        for arm_name, arm in state.items():
            print(f"- {arm_name}: count={arm.count}, value={arm.value:.4f}")

        decision = bandit.select(allow_explore=False)
        print(f"下一次默认会选择：{decision.arm}，原因：{decision.reason}")

    print("当前脚本只查看本地策略，不执行云端同步。")


if __name__ == "__main__":
    main()
