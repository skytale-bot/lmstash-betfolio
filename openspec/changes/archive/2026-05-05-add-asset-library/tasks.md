## 1. Persistence and Domain Model

- [x] 1.1 Add asset constants, allowed kinds, statuses, and validation helpers.
- [x] 1.2 Add `assets`, `asset_links`, and `asset_tags` tables plus indexes to the bootstrap schema.
- [x] 1.3 Add idempotent migrations for asset tables and indexes.
- [x] 1.4 Implement asset creation, editing, archiving, source-link validation, and tag replacement in a shared domain module.
- [x] 1.5 Implement bounded asset list/detail read models with filters for kind, status, tag, source bet, and source playbook.
- [x] 1.6 Add linked asset summaries to bet context and flywheel read models.

## 2. MCP Surface

- [x] 2.1 Register `betfolio://assets` and `betfolio://assets/{slug}` resources.
- [x] 2.2 Register `create_asset`, `edit_asset`, and `archive_asset` MCP tools.
- [x] 2.3 Include bounded asset summaries in `betfolio://bets/{slug}` and `betfolio://flywheel`.
- [x] 2.4 Ensure MCP asset outputs exclude raw ids, join metadata, unrelated rows, public-profile-only data, and full content except on asset detail.
- [x] 2.5 Add MCP tests for asset resources, tool success paths, validation failures, filters, and privacy boundaries.

## 3. Web Command Center

- [x] 3.1 Add `/assets` route, navigation entry, list template, filter UI, create form, and edit/archive workflow.
- [x] 3.2 Add linked asset section and create-linked-asset workflow to bet detail.
- [x] 3.3 Add reusable assets section to `/flywheel` using the shared read model.
- [x] 3.4 Show web validation errors without losing entered asset form data.
- [x] 3.5 Add web tests for listing, filtering, creating, editing, archiving, bet detail linking, and validation.

## 4. Integration and Docs

- [x] 4.1 Add domain tests for asset persistence, slug uniqueness, source validation, tag replacement, archiving, and filtered discovery.
- [x] 4.2 Update README with Asset Library workflow and MCP resource/tool notes.
- [x] 4.3 Update `waves.md` to mark Money Signal Clocks implemented and Asset Library proposed/active.
- [x] 4.4 Review generated diffs for scope, privacy, and local style.

## 5. Verification

- [x] 5.1 Run `uv run openspec validate add-asset-library`.
- [x] 5.2 Run `uv run ruff format --check .`.
- [x] 5.3 Run `uv run ruff check .`.
- [x] 5.4 Run `uv run mypy src tests`.
- [x] 5.5 Run `uv run pytest`.
