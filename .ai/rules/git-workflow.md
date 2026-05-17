# Git Workflow Rules

This Codex checkout is not a Git repository. `git status --short` failed with "not a git repository". No branch, remote, commit convention, PR template, or CI workflow could be verified from Git metadata.

Use these rules until the maintainer provides repository-specific Git instructions.

## Default Agent Behavior

Always:

- Do not create commits unless explicitly asked.
- Keep file edits focused on the user request.
- Preserve unrelated local changes.
- Summarize changed files and verification results.
- Mention when Git status cannot be checked.

Never:

- Do not run `git reset --hard`, `git checkout --`, `git clean`, force push, or destructive history commands unless explicitly instructed.
- Do not revert user changes.
- Do not commit `.env`, runtime data, audio, images, logs, cache, SQLite DBs, or secrets.
- Do not rewrite history or rebase without explicit approval.

## Branches

If asked to create a branch, use a focused name:

- `feature/<short-description>`
- `fix/<short-description>`
- `docs/<short-description>`
- `test/<short-description>`
- `chore/<short-description>`

TODO: verify actual branch naming policy when this project is inside its real Git repository.

## Commits

When commits are requested:

- Keep commits atomic.
- Include tests/docs in the same commit when they validate the behavior change.
- Do not mix unrelated refactors with feature or bug-fix commits.
- Do not commit generated/runtime artifacts unless the project explicitly requires them.

Suggested commit prefixes:

- `feat:`
- `fix:`
- `docs:`
- `test:`
- `chore:`
- `refactor:`

TODO: verify whether the project uses Conventional Commits.

## PR Checklist

Before opening or finalizing a PR:

- [ ] The diff is focused.
- [ ] Relevant tests pass, or environment blockers are documented.
- [ ] Hardware/API smoke checks are recorded if behavior depends on real devices/providers.
- [ ] Docs are updated for behavior, config, command, status, or architecture changes.
- [ ] Public config/schema/provider/tool protocol changes are called out.
- [ ] New dependencies were approved and documented.
- [ ] No real secrets, `.env`, runtime logs, real audio/images, SQLite DBs, or private exports are included.
- [ ] Placeholder modules are not described as implemented.

## Files Requiring Extra Care

Ask first before changing:

- `requirements.txt`
- `pyproject.toml`
- `configs/*.yaml`
- `moss/storage/migrations/*.sql`
- `deploy/*.sh`
- `deploy/systemd/moss.service`
- `.gitignore`
- `.env.example`
- Any runtime file under `data/`

## Release and Versioning

Current package metadata:

- `pyproject.toml`: project name `moss`, version `0.1.0`.

No release workflow, changelog, package build, or publishing instructions were found.

Rules:

- Do not change the version unless explicitly asked.
- Do not create release tags unless explicitly asked.
- If public runtime behavior or config changes, update docs before suggesting a release.

TODO: verify release process if the project becomes a package or deployed service.
