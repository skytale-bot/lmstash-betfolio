## 1. Metadata and Helpers

- [x] 1.1 Add centralized MCP metadata constants for read-only and mutating tools, including OAuth scopes plus read-only, destructive, and open-world behavior hints.
- [x] 1.2 Add shared helpers for bounding read-tool limits and returning structured read errors for validation and missing slugs.
- [x] 1.3 Add privacy-safe serializers for bet summaries and any read-tool payloads that currently expose raw database rows.

## 2. Read Tool Implementation

- [x] 2.1 Create a grouped MCP read-tool registration module and register it from `create_mcp_server`.
- [x] 2.2 Implement `list_bets` with optional status, stage, tag, and bounded limit filters.
- [x] 2.3 Implement `get_bet` using the existing bet context read model with privacy-safe output.
- [x] 2.4 Implement `get_today_queue` using the existing today triage read model.
- [x] 2.5 Implement `list_tags`, `list_recommendations`, and `get_flywheel` using existing taxonomy, recommendation, and flywheel read models.
- [x] 2.6 Implement `list_playbooks`, `list_assets`, and `get_asset` using existing playbook and asset read models.
- [x] 2.7 Keep existing resource URIs and write tool names stable.

## 3. Filtering and Privacy

- [x] 3.1 Apply safe default and maximum limits to all list-style read tools.
- [x] 3.2 Validate or ignore unsupported filters consistently and return structured validation errors when input is ambiguous or unsafe.
- [x] 3.3 Ensure read tools exclude raw database IDs, join metadata, secrets, auth data, unrelated user rows, private notes, and raw source references.
- [x] 3.4 Ensure `list_assets` excludes full asset content while `get_asset` includes content for the requested asset only.

## 4. Tests

- [x] 4.1 Extend MCP discovery tests to assert all new read-only tools are listed.
- [x] 4.2 Add MCP call tests for `list_bets`, `get_bet`, `get_today_queue`, tags, recommendations, flywheel, playbooks, assets, and asset detail.
- [x] 4.3 Add filter and limit tests for list-style read tools.
- [x] 4.4 Add not-found and validation error tests for missing bet or asset slugs and unsupported filters.
- [x] 4.5 Add metadata tests for read-only, mutating, destructive, and open-world annotations.
- [x] 4.6 Add privacy tests asserting read-tool payloads do not contain internal IDs or private source notes.

## 5. Docs and Verification

- [x] 5.1 Update README ChatGPT/MCP documentation with the new read-tool surface and tool/resource guidance.
- [x] 5.2 Run `uv run ruff format --check .`.
- [x] 5.3 Run `uv run ruff check .`.
- [x] 5.4 Run `uv run mypy src tests`.
- [x] 5.5 Run `uv run pytest`.
