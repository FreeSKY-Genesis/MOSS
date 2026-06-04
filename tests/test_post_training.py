from moss.evolve.post_training import build_post_training_manifest
from moss.utils.jsonx import dump_json


def test_post_training_manifest_counts_preference_pairs(tmp_path):
    pairs_path = tmp_path / "pairs.json"
    dump_json([{"prompt": "a", "chosen": "b", "rejected": "c"}], pairs_path)

    manifest = build_post_training_manifest(
        tmp_path,
        {
            "models": {
                "edge_models": {
                    "active": "small",
                    "artifacts": {
                        "small": {
                            "family": "llama",
                            "stage": "pretrained_quantized",
                            "format": "gguf",
                            "path": "data/models/small.gguf",
                            "runtime": "llama_cpp",
                        }
                    },
                },
                "post_training": {
                    "enabled": True,
                    "methods": ["dpo", "lora"],
                    "preference_pairs_path": str(pairs_path),
                },
            }
        },
    )

    assert manifest["preference_pair_count"] == 1
    assert manifest["base_artifact"]["name"] == "small"
    assert manifest["output_policy"]["quantize_for_edge"] is True
