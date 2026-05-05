## 1. Persistence And Migration

- [x] 1.1 Add `tags` table with audience/channel kind validation, slug/name fields, and uniqueness by kind and slug.
- [x] 1.2 Add join tables for `hypothesis_tags`, `exposure_tags`, `signal_tags`, and `playbook_tags`.
- [x] 1.3 Add idempotent bootstrap migration for existing SQLite databases.
- [x] 1.4 Seed taxonomy tags from default playbook audience/channel tags and attach them to default playbooks.

## 2. Domain Services

- [x] 2.1 Add tag normalization, kind validation, tag upsert, tag listing, and grouped taxonomy lookup helpers.
- [x] 2.2 Add active hypothesis tag read/write services that preserve archived hypothesis tags.
- [x] 2.3 Update pivot behavior to copy existing tags by default and accept replacement tags when provided.
- [x] 2.4 Update exposure and signal logging to accept optional audience/channel tags and attach them to ledger entries.
- [x] 2.5 Update playbook listing, `/today` triage context, and bet context to return canonical tag objects without internal join metadata.

## 3. MCP Surface

- [x] 3.1 Add `betfolio://tags` resource grouped by audience and channel.
- [x] 3.2 Add `create_tag` and `set_hypothesis_tags` MCP tools with structured success and validation-error payloads.
- [x] 3.3 Extend `log_exposure`, `record_signal`, and `pivot_bet` MCP tools to accept optional taxonomy tags.
- [x] 3.4 Update MCP resources/tool responses to include tag context while avoiding internal identifiers.

## 4. Web Command Center

- [x] 4.1 Add tag display chips to `/today`, `/bets`, active hypothesis detail, archived hypothesis history, recent exposures, and recent signals where relevant.
- [x] 4.2 Add bet detail controls for editing active hypothesis audience/channel tags.
- [x] 4.3 Add optional tag inputs to exposure, signal, and pivot forms.
- [x] 4.4 Preserve entered tag values and show validation errors when tag submissions fail.
- [x] 4.5 Keep responsive styling compact and consistent with the existing command-center UI.

## 5. Verification And Docs

- [x] 5.1 Add domain tests for tag normalization, de-duplication, hypothesis attachment, pivot tag behavior, ledger entry tags, and playbook seeding.
- [x] 5.2 Add MCP tests for `betfolio://tags`, `set_hypothesis_tags`, tagged ledger tools, and tag privacy in responses.
- [x] 5.3 Add web route tests for tag display, tag editing, tagged pivot, and invalid tag preservation.
- [x] 5.4 Update README or docs with tag syntax and MCP usage if user-facing workflows change.
- [x] 5.5 Run `uv run ruff format --check .`.
- [x] 5.6 Run `uv run ruff check .`.
- [x] 5.7 Run `uv run mypy src tests`.
- [x] 5.8 Run `uv run pytest`.
- [x] 5.9 Run `openspec validate add-taxonomy-tags`.
- [x] 5.10 Review the implementation diff and update OpenSpec docs if behavior changes during implementation.
