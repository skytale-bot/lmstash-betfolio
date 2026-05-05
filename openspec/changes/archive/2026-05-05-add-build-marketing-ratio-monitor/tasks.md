## 1. Persistence and Domain Model

- [x] 1.1 Add build-session constants and ratio threshold constants in `domain_types.py` or a focused module.
- [x] 1.2 Add `build_sessions` SQLite schema, migration, and indexes in `db.py`.
- [x] 1.3 Add a focused build-session service mixin with create, list, and active-hypothesis ratio workflows.
- [x] 1.4 Validate positive minutes, required summary, optional notes, occurred timestamp, and bet ownership.
- [x] 1.5 Preserve hypothesis linkage when build sessions are logged before later pivots.

## 2. Ratio Read Model

- [x] 2.1 Compute recent active-hypothesis build minutes and exposure count over the configured window.
- [x] 2.2 Return explainable ratio fields: status, reason, recent build minutes, exposure count, minutes per exposure, and window days.
- [x] 2.3 Add build-session lists and ratio status to private bet context.
- [x] 2.4 Add ratio status to `/today` triage items without removing existing recommendation nudges.
- [x] 2.5 Add domain/reporting tests for validation, pivot boundaries, warning status, balanced status, and bet isolation.

## 3. MCP Workflow

- [x] 3.1 Add `log_build_session` MCP tool backed by the shared domain service.
- [x] 3.2 Include build/marketing ratio status in `betfolio://today`.
- [x] 3.3 Include bounded recent build sessions and ratio status in `betfolio://bets/{slug}`.
- [x] 3.4 Add MCP tests for logging success, validation failure, and ratio resource fields.

## 4. Web Workflow

- [x] 4.1 Add bet detail route handling for build-session form submissions.
- [x] 4.2 Update bet detail template with build-session form, recent sessions, and ratio status metrics.
- [x] 4.3 Preserve entered build-session form data and show validation errors on bet detail.
- [x] 4.4 Update `/today` template to show ratio warnings and distribution next action.
- [x] 4.5 Add web tests for detail logging, validation preservation, and `/today` warning rendering.

## 5. Docs and Verification

- [x] 5.1 Update README with build-session logging and ratio warning workflow.
- [x] 5.2 Update `waves.md` status/notes if implementation completes this change.
- [x] 5.3 Review final diff against project style and AGENTS.md guidance.
- [x] 5.4 Run `uv run ruff format --check .`.
- [x] 5.5 Run `uv run ruff check .`.
- [x] 5.6 Run `uv run mypy src tests`.
- [x] 5.7 Run `uv run pytest`.
