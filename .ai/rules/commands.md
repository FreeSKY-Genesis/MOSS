# Commands

Use this file for concrete MOSS commands. Prefer focused checks over broad or expensive runs.

## Environment Notes

Project requirement:

- `pyproject.toml` requires Python `>=3.10`.

Documentation currently uses:

- `python -m pip install -r requirements.txt`
- `python scripts/run_dev.py`
- `pytest -q`

Local Codex verification on 2026-05-04:

| Check | Result |
| --- | --- |
| `python --version` | Failed: `python` command not found. |
| `python3 --version` | Succeeded: Python 3.9.6, which does not satisfy project requirement. |
| `python3 -m pytest -q` | Failed: pytest is not installed. |

TODO: verify the repository standard interpreter alias and virtual environment setup. Until then, use an activated Python 3.10+ environment and replace `python` with that interpreter.

## Dependency Commands

| Task | Command | Status | When to use |
| --- | --- | --- | --- |
| Install dependencies | `python -m pip install -r requirements.txt` | Documented, not executed in this environment | After creating/activating Python 3.10+. |
| Check Python version | `python --version` | Documented alias needs verification | Before installing or running. |
| Freeze/update dependencies | TODO: verify command | No project workflow found | Ask first before changing dependencies. |

## Development and Smoke Commands

| Task | Command | Status | When to use |
| --- | --- | --- | --- |
| Start dev voice loop | `python scripts/run_dev.py` | Documented | Manual integration. Requires audio and current Qwen API key. |
| Audio smoke test | `python scripts/check_audio.py` | Documented | Validate microphone, VAD recording, WAV write, playback. |
| TTS smoke test | `python scripts/check_tts.py` | Documented | Validate TTS backend and playback. |
| Camera smoke test | `python scripts/check_camera.py` | Placeholder | Future v0.3. TODO: verify after implementation. |
| Edge run | `python scripts/run_edge.py` | Placeholder/reuses dev according to docs | TODO: verify before relying on it. |
| Init DB | `python scripts/init_db.py` | Implemented but incomplete | Only touches `data/db/moss.sqlite3`; does not run migrations. |
| Export logs | `python scripts/export_logs.py` | Placeholder | Do not rely on it until logging exists. |
| Sync policy | `python scripts/sync_policy.py` | Placeholder | Do not run until logging/evolve are implemented. |

Ask first before running commands that:

- Use real microphone, speaker, camera, or model downloads.
- Require `DASHSCOPE_API_KEY` or other paid/cloud API credentials.
- Run long integration loops.
- Modify `data/`, system services, deployment files, or board state.

## Test Commands

| Task | Command | Status | When to use |
| --- | --- | --- | --- |
| Run all tests | `python -m pytest -q` | Configured, failed locally due missing pytest | Before finalizing behavior changes once test env exists. |
| Run one test file | `python -m pytest tests/test_llm_router.py -q` | Command shape verified from pytest conventions | Prefer for focused changes. |
| Run one test by name | `python -m pytest tests/test_llm_router.py -q -k message` | TODO: verify after tests are implemented | Use for tight feedback. |
| Coverage | TODO: verify command | No coverage config found | Do not invent without approval. |

Current test files are empty. Passing a no-op test run must not be treated as meaningful coverage.

## Lint, Format, Type Check

No configured tools were found for:

- Ruff.
- Black.
- isort.
- flake8.
- mypy.
- pyright.
- pre-commit.

| Task | Command |
| --- | --- |
| Lint | TODO: verify command |
| Format | TODO: verify command |
| Type check | TODO: verify command |

Rules:

- Do not introduce a formatter or lint tool without asking first.
- Do not mass-format unrelated files.
- If a future config is added, update this file and `AGENTS.md`.

## Build and Deploy Commands

No package build target was found.

Deploy files are currently empty:

- `deploy/install_deps.sh`
- `deploy/edge_start.sh`
- `deploy/edge_stop.sh`
- `deploy/edge_restart.sh`
- `deploy/update_project.sh`
- `deploy/systemd/moss.service`

Future systemd commands from docs:

```bash
systemctl status moss
journalctl -u moss -n 100
systemctl restart moss
```

Current status: TODO: not meaningful until `deploy/systemd/moss.service` is implemented and installed on Orange Pi.

## Suggested Focused Check Matrix

| Change area | Run first | Broader check |
| --- | --- | --- |
| `moss/core/` | `python -m pytest tests/test_llm_router.py -q` only if touching LLM; otherwise TODO add focused core tests | `python -m pytest -q` |
| `moss/audio/vad.py` | `python -m pytest tests/test_audio_recorder.py tests/test_audio_player.py -q` after tests exist | `python scripts/check_audio.py` with approval/hardware |
| `moss/audio/stt.py` | `python -m pytest tests/test_stt.py -q` after tests exist | Manual faster-whisper smoke with approval |
| `moss/audio/tts.py` | `python -m pytest tests/test_tts.py -q` after tests exist | `python scripts/check_tts.py` with approval/hardware |
| `moss/llm/` | `python -m pytest tests/test_llm_router.py -q` after tests exist | Fake HTTP provider tests; real API only with approval |
| `moss/storage/` | TODO add migration/init tests | `python scripts/init_db.py` only after migration execution is implemented |
| `deploy/` | Shellcheck command TODO: verify | Orange Pi systemd checks with approval |
| `docs/` or `.ai/rules/` | No runtime check required | Review links, commands, and TODO markers |

## Failure Handling

If a command fails:

1. Read the full error.
2. Decide whether the failure is caused by the current change.
3. Fix relevant failures.
4. For environment failures such as missing Python 3.10, missing pytest, missing audio hardware, or missing API key, document the failure in the final response.
5. Do not delete tests, skip assertions, or change project requirements just to make a command pass.
