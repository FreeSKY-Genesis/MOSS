import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.evolve.preference_builder import build_preference_pairs
from moss.logging.log_reader import read_events
from moss.logging.metrics import summarize_turns
from moss.utils.config import load_project_config, resolve_project_path
from moss.utils.jsonx import dump_json


def main():
    config = load_project_config(ROOT / "configs")
    logging_cfg = config["logging"]["logging"]

    turn_log_path = resolve_project_path(
        ROOT,
        logging_cfg.get("turn_log_path", "data/logs/events/turns.jsonl"),
    )
    reward_log_path = resolve_project_path(
        ROOT,
        logging_cfg.get("reward_log_path", "data/logs/rewards/rewards.jsonl"),
    )

    export_dir = ROOT / "data" / "exports"
    metrics_path = export_dir / "metrics" / "turn_metrics.json"
    pairs_path = export_dir / "preference_pairs" / "dpo_pairs.json"

    turns = read_events(turn_log_path)
    rewards = read_events(reward_log_path)
    reward_by_turn = {
        (item.get("session_id"), item.get("turn_id")): item
        for item in rewards
    }

    enriched_turns = []
    for turn in turns:
        reward = reward_by_turn.get((turn.get("session_id"), turn.get("turn_id")))
        if reward:
            turn = dict(turn)
            turn["reward_total"] = reward.get("total")
        enriched_turns.append(turn)

    metrics = summarize_turns(enriched_turns)
    metrics["reward_events"] = len(rewards)
    metrics["preference_pairs"] = 0

    pairs = build_preference_pairs(enriched_turns)
    metrics["preference_pairs"] = len(pairs)

    dump_json(metrics, metrics_path)
    dump_json(pairs, pairs_path)

    print(f"已导出指标：{metrics_path}")
    print(f"已导出偏好对：{pairs_path}")
    print(f"turns={len(turns)}, rewards={len(rewards)}, pairs={len(pairs)}")


if __name__ == "__main__":
    main()
