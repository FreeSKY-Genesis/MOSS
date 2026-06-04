from moss.llm.model_registry import EdgeModelRegistry


def test_edge_model_registry_reads_active_artifact():
    registry = EdgeModelRegistry(
        {
            "edge_models": {
                "active": "small",
                "artifacts": {
                    "small": {
                        "family": "llama",
                        "stage": "pretrained_quantized",
                        "format": "gguf",
                        "path": "data/models/small.gguf",
                        "runtime": "llama_cpp",
                        "quantization": "q4_k_m",
                    }
                },
            }
        }
    )

    active = registry.get_active()

    assert active is not None
    assert active.name == "small"
    assert active.stage == "pretrained_quantized"
    assert active.quantization == "q4_k_m"
