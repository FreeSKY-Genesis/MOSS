# Code Style Rules

These rules describe concrete coding conventions for MOSS. Follow local module `AGENT.md` files for stricter subtree rules.

## Python Version and Imports

- Target Python `>=3.10` from `pyproject.toml`.
- Prefer `from __future__ import annotations` in new `moss/` modules that use forward references or modern type hints.
- Use `pathlib.Path` instead of string path manipulation.
- Use standard library tools before adding dependencies.
- Group imports as stdlib, third-party, local project.
- Do not import hardware libraries, provider clients, or heavy optional dependencies at module import time when they can be delayed.

## Types and Data

Always:

- Add type annotations to public functions, methods, provider boundaries, and structured return values.
- Use `dataclass` for small structured runtime state, following `moss/core/context.py` and `moss/core/session.py`.
- Use `dict[str, Any]` or typed dataclasses consistently at module boundaries; avoid unvalidated nested dicts for complex new protocols.
- Keep tool and provider outputs structured, not only natural-language strings.

Never:

- Do not pass raw provider responses deep into unrelated modules.
- Do not store API keys, Authorization headers, or full private payloads in dataclasses intended for logs.
- Do not add global mutable state for runtime sessions, policies, or provider clients unless there is a documented lifecycle.

## Configuration

Always put environment-specific values in config:

- Paths: `configs/dev.yaml` or `configs/edge.yaml`.
- Audio thresholds and chunk sizes: `configs/audio.yaml`.
- Model/provider choices: `configs/models.yaml`.
- Reward weights: `configs/rewards.yaml`.
- Log settings: `configs/logging.yaml`.

Rules:

- Do not hardcode model names, API base URLs, API key values, VAD thresholds, timeouts, or runtime paths in business logic.
- New config keys must include a default or a clear error message.
- Update `configs/README.md` and the relevant module README when adding config.
- Use env var names in YAML, not actual secret values.

## Error Handling

Preferred patterns:

- Raise `ValueError` for unsupported local modes/backends with the invalid value included.
- Raise `ImportError` with installation or fallback guidance for missing optional dependencies.
- Raise provider-specific runtime errors without leaking secrets or full Authorization headers.
- At the top-level loop, catch exceptions, print a clear error, and return to `IDLE` when safe.

Never:

- Do not swallow exceptions and return fake success.
- Do not print full request headers or secret-bearing payloads.
- Do not let TTS/provider/logging failures silently corrupt conversation state.
- Do not use broad `except Exception` inside library code unless it re-raises a clearer exception.

## Hardware and Provider Boundaries

Hardware access belongs in small modules:

- Microphone and speaker: `moss/audio/`.
- Camera: `moss/vision/`.
- Board health and OS checks: `moss/edge/`.

Provider access belongs in provider modules:

- LLM: `moss/llm/`.
- Future STT/TTS/VLM provider clients should stay behind explicit client classes.

Rules:

- Unit tests must mock `sounddevice`, `soundfile`, cameras, HTTP calls, model clients, and model downloads.
- Smoke scripts in `scripts/` can touch real hardware.
- Do not start streams, download models, or call APIs at import time.
- Do not make hardware checks mandatory for code paths that do not need hardware.

## Scripts

Scripts under `scripts/` must:

- Be runnable from the repository root.
- Set up import paths only as needed, then delegate to `moss/`.
- Print concise, actionable status and failure messages.
- State what files, hardware, or API keys they need in README/docs when behavior changes.
- Avoid embedding reusable business logic.

Never:

- Do not delete `data/` from a script.
- Do not write real API keys.
- Do not mix deployment/service management into development smoke scripts.

## Logging and Sensitive Data

When implementing logging:

- Use structured JSONL or schema-defined records.
- Version schemas.
- Filter secrets, Authorization headers, raw private user data, and large binary payloads.
- A logging write failure should not normally stop the voice loop.
- Add tests for sensitive field filtering.

Never:

- Do not use unparseable natural-language logs for core event data.
- Do not write unbounded log files without rotation or retention guidance.
- Do not log real audio/image contents by default.

## Comments and Documentation Strings

- Use comments sparingly for non-obvious control flow, hardware limitations, provider quirks, and safety boundaries.
- Keep comments concrete. Explain why a threshold, fallback, or boundary exists.
- Existing project docs and console output are Chinese; keep new user-facing project docs in Chinese unless asked otherwise.
- Do not add empty placeholder docstrings that restate function names.

## Dependencies

Ask first before:

- Adding new runtime dependencies.
- Adding heavy ML, audio, vision, async, web, or agent frameworks.
- Replacing `requests`, `pytest`, or existing audio libraries.

If a new dependency is approved:

- Update `requirements.txt`.
- Document why it is needed.
- Add tests that do not require network or hardware unless explicitly smoke tests.

## Correct and Incorrect Patterns

Correct provider env handling:

```python
api_key_env = qwen_cfg["api_key_env"]
api_key = os.getenv(api_key_env)
```

Incorrect:

```python
api_key = "real-secret-value"
```

Correct path handling:

```python
input_wav = resolve_project_path(project_root, dev_cfg["paths"]["input_wav"])
```

Incorrect:

```python
input_wav = "/Users/someone/MOSS/data/cache/audio/input.wav"
```

Correct unsupported backend handling:

```python
raise ValueError(f"不支持的 TTS backend: {self.backend}")
```

Incorrect:

```python
return None
```

Correct unit-test strategy:

```python
def test_router_builds_messages(fake_qwen_client):
    ...
```

Incorrect:

```python
def test_router_calls_real_qwen():
    ...
```

## Files to Follow and Avoid

Good examples:

- `moss/core/context.py`: focused dataclass behavior.
- `moss/audio/vad.py`: configurable algorithm with documented limitations.
- `moss/audio/stt.py`: delayed optional dependency import and explicit backend errors.
- `moss/audio/tts.py`: backend selection and fallback-oriented error messages.
- `scripts/run_dev.py`: thin script that delegates to package code.

Avoid copying as implementation examples:

- Empty `tests/test_*.py` files.
- Empty `deploy/*.sh` and `deploy/systemd/moss.service`.
- Placeholder modules in `moss/vision/`, `moss/memory/`, `moss/evolve/`, `moss/logging/`, and parts of `moss/agent/`.
- `scripts/init_db.py` as a full storage pattern; it currently only touches a SQLite file.
