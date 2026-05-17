# Security and Boundaries

This file defines safety, privacy, and approval rules for MOSS.

## Secrets

Never commit, print, or document real values for:

- API keys.
- Tokens.
- Passwords.
- Cookies.
- Private keys.
- Authorization headers.
- Provider request headers containing credentials.
- Real `.env` contents.

Allowed in docs and config:

- Env var names, such as `DASHSCOPE_API_KEY`.
- Placeholder values, such as `your_key_here`.

Current known secret-related files:

- `.env.example` contains only `DASHSCOPE_API_KEY=your_dashscope_api_key_here`.
- `.env` exists in this working tree. Do not read, print, copy, or commit it.
- `.gitignore` is empty in this checkout. TODO: verify repository ignore policy before any Git operation.

## Runtime and User Data

Treat the following as sensitive runtime data:

- `data/db/moss.sqlite3`
- `data/logs/**`
- `data/cache/audio/**`
- `data/cache/image/**`
- `data/cache/tts/**`
- `data/memory/**`
- `data/exports/**`
- Any real audio, images, logs, preference pairs, trajectories, metrics, or memory files.

Rules:

- Do not delete runtime data unless explicitly requested.
- Do not move runtime data into source directories.
- Do not use real user data as test fixtures.
- Do not commit runtime data.
- Do not export or print private data unless the user explicitly asks and understands the scope.

## Provider and Network Safety

Ask first before:

- Running commands that call real Qwen/DashScope, DeepSeek, STT, TTS, VLM, search, weather, or other paid/network providers.
- Adding new provider SDKs or external services.
- Sending audio, images, logs, memory, or user prompts to a new endpoint.
- Enabling cloud sync or policy upload.

Never:

- Do not make provider calls at import time.
- Do not log provider Authorization headers.
- Do not include full provider payloads in error messages if they may contain private user data.
- Do not silently fall back to a different provider with different privacy/cost behavior.

## Hardware Safety

Ask first before:

- Opening microphone, speaker, or camera in this environment.
- Running long audio loops or continuous recording.
- Capturing images or video.
- Running Orange Pi service, GPIO, process, or network monitor commands.

Never:

- Do not implement always-on video upload.
- Do not save large image streams by default.
- Do not make unit tests require physical devices.
- Do not reboot, stop services, or change system state from health checks without explicit approval.

## Deployment and System Boundaries

Current deployment status:

- `deploy/*.sh` files are empty.
- `deploy/systemd/moss.service` is empty.
- Orange Pi deployment is not implemented.

Ask first before:

- Editing systemd units.
- Running `systemctl`, `journalctl`, install scripts, service start/stop/restart, or board update commands.
- Changing runtime users, paths, permissions, environment files, or service restart policies.
- Adding shell commands that remove, overwrite, or recursively modify files.

Never:

- Do not hardcode a developer machine username in deployment scripts.
- Do not put `.env` contents in systemd service files.
- Do not run as root unless there is a documented requirement.
- Do not delete `data/` in deploy scripts.
- Do not auto-overwrite `.env`.

## Always / Ask First / Never

### Always do

- Read relevant files and local `AGENT.md` before editing.
- Make minimal, reversible changes.
- Keep the existing voice loop runnable.
- Use mocks/fakes in unit tests.
- Update docs when status, behavior, commands, config, or safety boundaries change.
- Document commands run and commands blocked by environment.
- Use `TODO: verify` for unconfirmed commands, paths, versions, and policies.

### Ask first

- New dependencies.
- Public config/schema/provider/tool protocol changes.
- Database migrations or data retention changes.
- Deployment, systemd, CI/CD, infrastructure, or board setup changes.
- Hardware access or real provider/API calls.
- Large refactors or rewrites.
- Deleting files, logs, caches, DBs, or runtime data.
- Running expensive full checks, long integration loops, or destructive commands.

### Never do

- Never commit secrets.
- Never read or print `.env` contents.
- Never delete failing tests to hide failures.
- Never weaken safety checks without explicit approval.
- Never present placeholders as implemented.
- Never bypass provider, hardware, storage, or tool boundaries.
- Never let style reward outrank task success.
- Never update Bandit policies without structured logs.
- Never run destructive commands such as `rm -rf`, database reset, force push, or system service destructive actions unless explicitly instructed.

## Incident Handling

If a secret or private data appears in output or a file:

1. Stop expanding or quoting it.
2. Tell the user which file/path is affected without repeating the secret.
3. Remove or redact it only if the user asks or the change is inside the current requested scope.
4. Recommend key rotation if a real secret was exposed.

If a command may be destructive:

1. Do not run it.
2. Explain the exact risk.
3. Ask for explicit approval and scope.
