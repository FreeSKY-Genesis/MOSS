# Project Architecture Rules

This file describes MOSS module boundaries and current implementation status for coding agents.

## Current Repository Role

MOSS is an early-stage Python edge runtime prototype for a desktop multimodal personal assistant on Orange Pi Zero 3.

The current repository is responsible for:

- The synchronous development voice loop.
- Audio capture/playback, VAD, STT/TTS backends, and keyboard wake gate.
- LLM provider routing for Qwen.
- YAML configuration and `.env` loading.
- Runtime data directory layout.
- Skeletons and design docs for vision, tools, memory, logging, storage, evolve, and deployment.

The current repository is not yet a complete robot system.

## Implementation Status

| Area | Path | Status | Agent Guidance |
| --- | --- | --- | --- |
| Dev entrypoint | `scripts/run_dev.py` | Implemented | Keep runnable from repo root. |
| Main voice loop | `moss/main.py` | Implemented, synchronous | Preserve this minimal loop unless explicitly changing it. |
| Core context/session/FSM | `moss/core/` | Partly implemented | Pure logic only; no hardware/provider imports. |
| Audio/VAD/STT/TTS | `moss/audio/` | Partly implemented | Hardware must be mockable; run smoke checks for device changes. |
| LLM router/Qwen | `moss/llm/` | Partly implemented | Unit tests must use fake HTTP responses, not real Qwen. |
| Vision | `moss/vision/` | Placeholder | Do not attach to main loop until fake tests and smoke path exist. |
| Agent and tools | `moss/agent/` | Mostly placeholder | Planner/executor/tool protocol must be tested before integration. |
| Memory | `moss/memory/` | Placeholder | Define schema before storage and before prompt injection. |
| Logging | `moss/logging/` | Placeholder | Logs must be structured and sensitive fields filtered. |
| Storage | `moss/storage/` | Placeholder | Migrations exist as files, but init script does not execute them. |
| Evolve/reward/Bandit | `moss/evolve/` | Placeholder | No policy updates before structured logs exist. |
| Edge monitoring | `moss/edge/` | Placeholder | Board-specific logic stays isolated here. |
| Deploy/systemd | `deploy/` | Empty files | Treat deployment as not implemented. |
| Tests | `tests/` | Empty files | Empty tests are not coverage. |

## Runtime Flow

Current flow:

```text
scripts/run_dev.py
  -> moss.main.run_dev()
  -> load_env_file()
  -> load_project_config()
  -> AudioRecorder / AudioPlayer
  -> STTClient / TTSClient
  -> LLMRouter / QwenClient
  -> WakeWordGate
  -> record audio to data/cache/audio/input.wav
  -> transcribe
  -> chat
  -> synthesize TTS to data/cache/tts/reply.wav
  -> play
```

Target flow, not fully implemented:

```text
Wake Word / VAD
  -> audio segment
  -> STT
  -> intent / planner
  -> optional tool call
  -> optional camera frame + VLM
  -> LLM response
  -> TTS playback with interruption
  -> turn-level logs
  -> reward
  -> Bandit policy update
```

Never describe the target flow as implemented unless code, tests, docs, and validation records exist.

## Module Boundaries

| Module | May depend on | Must not depend on |
| --- | --- | --- |
| `moss.utils` | Python stdlib, lightweight utilities | Business modules, hardware, providers. |
| `moss.core` | `utils`, dataclasses/types | `sounddevice`, `requests`, LLM clients, tools, reward. |
| `moss.audio` | `utils`, audio libraries, STT/TTS provider adapters | `agent`, `vision`, `evolve`. |
| `moss.llm` | `utils`, HTTP provider clients, prompts | `audio`, `vision`, `agent.tools`. |
| `moss.vision` | camera/image/VLM abstractions | Always-on upload or direct main-loop hardware details. |
| `moss.agent` | `llm` interfaces, `tools`, `memory`, `logging` contracts | Direct microphone, speaker, camera, OS service control. |
| `moss.agent.tools` | Tool base/registry, specific service adapters | Silent side effects, unstructured string-only results. |
| `moss.memory` | `storage` contracts, schemas | API keys, unconditional full conversation retention. |
| `moss.logging` | file/storage writers, schemas | Secrets, Authorization headers, unbounded logs. |
| `moss.storage` | SQLite/file/cache primitives | Audio/LLM/provider modules. |
| `moss.evolve` | logs, reward rules, policy store | Heavy on-device model training or direct main-loop hijacking. |
| `moss.edge` | OS/hardware probes | Deploy shell logic or mandatory success for main loop startup. |

## Configuration Ownership

Use these files for environment-dependent values:

| Config | Owns |
| --- | --- |
| `configs/dev.yaml` | runtime mode, cache paths, context turns, listen mode, interrupt switch. |
| `configs/audio.yaml` | recorder, player, VAD, interrupt VAD, wake gate, STT, TTS. |
| `configs/models.yaml` | LLM provider, model, API base URL, timeout, API key env var names. |
| `configs/agent.yaml` | future planner/tool/style policy toggles. |
| `configs/vision.yaml` | future camera, image preprocessing, VLM provider settings. |
| `configs/rewards.yaml` | future reward weights and Bandit settings. |
| `configs/logging.yaml` | future log paths, schema version, logging switches. |
| `configs/edge.yaml` | future Orange Pi runtime settings. |

Rules:

- Never put real API key values in YAML.
- Provider config should store env var names such as `DASHSCOPE_API_KEY`.
- New config keys must have defaults or clear missing-key errors.
- Update `configs/README.md` and relevant module docs when adding config.

## Data Layout

Runtime data belongs under `data/`:

| Path | Purpose | Rule |
| --- | --- | --- |
| `data/cache/audio/` | Recorded input WAVs | Treat as runtime data, not source. |
| `data/cache/tts/` | Generated TTS audio | Regenerable runtime data. |
| `data/cache/image/` | Future camera frames | Do not save large image streams by default. |
| `data/db/` | SQLite runtime DB | Schema changes belong in migrations, not manual DB edits. |
| `data/logs/` | Future events/rewards/sessions | Filter secrets and sensitive raw data. |
| `data/memory/` | Future local memory | User data is sensitive. |
| `data/exports/` | Future trajectories/preferences/metrics | Exports may contain private interaction data. |

Never move runtime data into code directories.
Never delete runtime data without explicit user approval.

## Integration Rules

Always:

- Keep the current voice loop operational while adding new modules.
- Add module tests before connecting new behavior to `moss/main.py`.
- Keep provider, hardware, and storage boundaries replaceable.
- Update `docs/project_status.md` when a capability changes status.

Ask first:

- Connecting `vision`, `agent`, `memory`, `logging`, `storage`, or `evolve` to the main loop.
- Changing config schema or runtime data layout.
- Modifying migrations or deployment behavior.
- Introducing async frameworks, event buses, service frameworks, or new provider SDKs.

Never:

- Let placeholder modules enter production flow.
- Implement always-on video upload.
- Do heavy training on Orange Pi.
- Let style reward outrank task success.
- Update Bandit policy without structured event/reward logs.

## Module Completion Standard

A module can move from placeholder/pending to implemented only when it has:

- Non-empty behavior code.
- Clear inputs and outputs.
- Config documentation if it uses config.
- Unit tests with fake hardware/providers where needed.
- Smoke script or manual validation for hardware paths.
- Failure handling.
- Updated README and local `AGENT.md`.
- Updated status docs.
