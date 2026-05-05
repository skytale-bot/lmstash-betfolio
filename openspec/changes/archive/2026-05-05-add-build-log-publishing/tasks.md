## 1. Persistence and Domain Model

- [x] 1.1 Add build-log entry status/source constants and validators in `domain_types.py` or a focused build-log module.
- [x] 1.2 Add `build_log_entries` SQLite schema and migration in `db.py`.
- [x] 1.3 Add `build_logs.py` service mixin with create, update, publish, unpublish, list, and public-list workflows.
- [x] 1.4 Validate title/body, entry status, source type, source id, and source ownership by target bet.
- [x] 1.5 Preserve hypothesis linkage when entries are created before later pivots.

## 2. Source Conversion and Privacy

- [x] 2.1 Generate safe public draft title/body from exposure events without copying notes or raw references.
- [x] 2.2 Generate safe public draft title/body from signal events without copying notes or source text.
- [x] 2.3 Generate safe public draft title/body from decision events without copying private decision reason.
- [x] 2.4 Add domain tests for source conversion, invalid source ownership, publish/unpublish state, and redaction.

## 3. Private Web Workflow

- [x] 3.1 Add `web_build_logs.py` routes for creating, updating, publishing, unpublishing, and source-event publishing.
- [x] 3.2 Register build-log routes from `app.py` without expanding existing route bodies.
- [x] 3.3 Update bet detail context to include build-log entries.
- [x] 3.4 Update bet detail template with build-log form, entry list, publish/unpublish controls, and source-event actions.
- [x] 3.5 Preserve entered form data and show validation errors on bet detail.

## 4. Public Profile Rendering

- [x] 4.1 Extend public profile read model to attach bounded published build-log entries to `build-log` and `public` bet cards.
- [x] 4.2 Keep `teaser` and `private` visibility from rendering build-log entries.
- [x] 4.3 Update public profile template and CSS for build-log entry display.
- [x] 4.4 Add web tests for public profile rendering and privacy boundaries.

## 5. Docs and Verification

- [x] 5.1 Update README public portfolio/build-log workflow docs.
- [x] 5.2 Update `waves.md` status/notes if implementation completes this change.
- [x] 5.3 Review the final diff against project style and AGENTS.md guidance.
- [x] 5.4 Run `uv run ruff format --check .`.
- [x] 5.5 Run `uv run ruff check .`.
- [x] 5.6 Run `uv run mypy src tests`.
- [x] 5.7 Run `uv run pytest`.
