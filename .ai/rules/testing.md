# Testing Rules

MOSS uses pytest, but the current test files are empty. Agents must not treat empty tests as coverage.

## Current Test Configuration

From `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

From `tests/README.md`:

- pytest is configured.
- `tests/test_*.py` files exist.
- All test files are currently empty.
- Unit tests must not depend on real hardware or real API keys.
- Hardware validation belongs in `scripts/check_*.py`.

Local Codex check:

- `python3 -m pytest -q` failed because pytest is not installed.
- `python3` is 3.9.6 locally, below the project requirement.

## Required Testing Behavior

Always:

- Add or update tests for behavior changes.
- Add regression tests for bug fixes where feasible.
- Use mocks/fakes for microphone, speaker, camera, HTTP calls, provider responses, and model downloads.
- Test both success and error paths for provider/backend code.
- Keep test failure messages clear.
- Keep tests independent of execution order.

Never:

- Do not open real microphone, speaker, or camera in unit tests.
- Do not call real Qwen/DashScope, DeepSeek, weather, search, STT, TTS, or VLM APIs in unit tests.
- Do not require `.env` to exist in unit tests.
- Do not require downloading faster-whisper models in unit tests.
- Do not delete or weaken failing tests to hide regressions.
- Do not treat smoke scripts as a replacement for pure logic tests.

## Preferred Workflow

For small fixes:

1. Read the relevant module and local `AGENT.md`.
2. Add or update the smallest focused pytest.
3. Implement the fix.
4. Run the focused test.
5. Run broader tests if shared behavior changed.

For hardware behavior:

1. Cover pure logic with pytest and mocks.
2. Use fake devices or monkeypatch `sounddevice`/`soundfile` where possible.
3. Run smoke scripts only with user approval and real hardware availability.
4. Record hardware, config, and observed result in docs/final response.

For provider behavior:

1. Test request construction and response parsing with fake responses.
2. Test missing API key behavior with fake environment variables.
3. Test HTTP error and malformed response paths.
4. Run real provider calls only with explicit approval.

## Test Map

Use this map when adding coverage:

| Test file | Should cover |
| --- | --- |
| `tests/test_audio_recorder.py` | VAD recording boundaries, trigger chunk duplication, timeout/no-speech fallback, WAV write with mocked audio. |
| `tests/test_audio_player.py` | WAV playback, chunked playback, `stop_event` interruption, missing/invalid file errors. |
| `tests/test_stt.py` | backend selection, manual backend, faster-whisper import error, fake model response parsing. |
| `tests/test_tts.py` | backend selection, `manual`, `pyttsx3_say`, `pyttsx3_file`, file generation failure. |
| `tests/test_llm_router.py` | provider selection, message construction, history dedupe, missing API key, unsupported provider. |
| `tests/test_agent_planner.py` | Future direct/clarify/tool/vision decisions with structured output. |
| `tests/test_tool_executor.py` | Future tool success, failure, timeout, structured result format. |
| `tests/test_reward_engine.py` | Future reward components, total score, explanation, sensitive field exclusion. |
| `tests/test_bandit.py` | Future arm selection, update, high-risk no-exploration rule. |
| `tests/test_event_logger.py` | Future JSONL write/read, schema version, sensitive field filtering, write failure fallback. |
| `tests/test_camera.py` | Future fake camera, image preprocessing, size/format limits, no real camera requirement. |

## Smoke Tests

Smoke scripts are manual or hardware-facing:

| Script | Purpose | Requirements |
| --- | --- | --- |
| `python scripts/check_audio.py` | VAD recording and playback | Microphone, speaker, audio permissions. |
| `python scripts/check_tts.py` | TTS backend and playback | TTS support and speaker. |
| `python scripts/check_camera.py` | Future camera frame capture | USB camera. Current script is placeholder. |
| `python scripts/run_dev.py` | Full voice loop | Audio device, config, currently `DASHSCOPE_API_KEY`. |

Rules:

- Ask first before running smoke scripts that use hardware or paid APIs.
- Smoke failures must be documented with environment and config.
- Hardware smoke success does not remove the need for unit tests.

## Test Data and Fixtures

- Store test fixtures under `tests/` or a future `tests/fixtures/`.
- Do not use real user audio, images, logs, memory, or runtime DB files as fixtures.
- Keep fixture files small.
- Use generated dummy audio/image data when possible.
- Do not modify `data/` in unit tests unless using a temporary path.

## Failure Handling

If tests fail:

1. Identify whether the failure is caused by current changes.
2. Fix relevant failures.
3. If a failure exposes unrelated existing behavior, document it clearly.
4. If pytest or Python 3.10 is missing, document the environment blocker.
5. Do not skip tests unless the skip condition is explicit and justified, such as hardware-only smoke checks.

## Documentation Updates

Update docs when testing behavior changes:

- `tests/README.md` for test coverage strategy.
- Relevant module README for new validation commands.
- `docs/project_status.md` when a module moves from placeholder/pending to implemented.
- `docs/checklists.md` when acceptance criteria change.
- `.ai/rules/commands.md` when a new test/lint/format command is standardized.
