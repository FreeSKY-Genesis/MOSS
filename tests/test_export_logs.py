from moss.evolve.preference_builder import build_preference_pairs


def test_build_preference_pairs_from_reward_gap():
    pairs = build_preference_pairs(
        [
            {
                "user_text": "你好",
                "reply_text": "短回复",
                "reward_total": 0.1,
            },
            {
                "user_text": "你好",
                "reply_text": "更好回复",
                "reward_total": 0.9,
            },
        ],
        min_reward_gap=0.5,
    )

    assert pairs == [
        {
            "prompt": "你好",
            "chosen": "更好回复",
            "rejected": "短回复",
            "metadata": {
                "chosen_reward": 0.9,
                "rejected_reward": 0.1,
                "reward_gap": 0.8,
            },
        }
    ]
