# Git 工作流规则

本仓库使用 Git 管理，默认主分支为 `main`，远端为 `origin`。Agent 只有在用户明确要求时才创建提交、推送或打开 PR。

## 默认行为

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

## 分支

If asked to create a branch, use a focused name:

- `feature/<short-description>`
- `fix/<short-description>`
- `docs/<short-description>`
- `test/<short-description>`
- `chore/<short-description>`

除非用户另有要求，不要在同一分支混入无关任务。

## 提交

When commits are requested:

- Keep commits atomic.
- Include tests/docs in the same commit when they validate the behavior change.
- Do not mix unrelated refactors with feature or bug-fix commits.
- Do not commit generated/runtime artifacts unless the project explicitly requires them.
- Commit message must use `type: summary` format, exactly like `docs: add github repository framework`.
- `type` 使用小写英文短类型，后面紧跟英文冒号和一个空格。
- `summary` 用简短英文或拼音/英文混合描述，不使用句号结尾。

Allowed commit types:

- `feat:`
- `fix:`
- `docs:`
- `test:`
- `chore:`
- `refactor:`
- `ci:`
- `build:`
- `perf:`
- `style:`
- `revert:`

Examples:

- `docs: update git workflow rules`
- `fix: handle missing audio config`
- `test: cover memory overwrite behavior`
- `ci: add python test workflow`

## PR 检查清单

Before opening or finalizing a PR:

- [ ] The diff is focused.
- [ ] Relevant tests pass, or environment blockers are documented.
- [ ] Hardware/API smoke checks are recorded if behavior depends on real devices/providers.
- [ ] Docs are updated for behavior, config, command, status, or architecture changes.
- [ ] Public config/schema/provider/tool protocol changes are called out.
- [ ] New dependencies were approved and documented.
- [ ] No real secrets, `.env`, runtime logs, real audio/images, SQLite DBs, or private exports are included.
- [ ] Commit messages follow `type: summary`.
- [ ] Placeholder modules are not described as implemented.

## 需要额外谨慎的文件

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

## 发布和版本

Current package metadata:

- `pyproject.toml`: project name `moss`, version `0.1.0`.

No release workflow, changelog, package build, or publishing instructions were found.

Rules:

- Do not change the version unless explicitly asked.
- Do not create release tags unless explicitly asked.
- If public runtime behavior or config changes, update docs before suggesting a release.

如果后续项目变成正式包或部署服务，再补 release/tag/publish 规则。
