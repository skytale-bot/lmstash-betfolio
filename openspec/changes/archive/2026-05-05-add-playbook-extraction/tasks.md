## 1. Persistence And Migration

- [x] 1.1 Add idempotent SQLite schema support for user-created playbooks, source bet/hypothesis/evidence links, and playbook application notes.
- [x] 1.2 Preserve seeded default playbooks during bootstrap without duplicating them.
- [x] 1.3 Keep normalized `playbook_tags` as canonical for new playbooks while continuing to read existing legacy tag JSON fields.
- [x] 1.4 Add migration/bootstrap tests for existing databases and fresh workspaces.

## 2. Domain Services

- [x] 2.1 Add `src/betfolio/playbooks.py` and mix it into `BetfolioService` without growing `domain.py` past the file-size guideline.
- [x] 2.2 Implement playbook creation and editing with validation for name, steps, tags, and seeded-default edit behavior.
- [x] 2.3 Implement `extract_win` with source bet, active hypothesis, optional exposure/signal references, rationale, source validation, and tag defaults/replacements.
- [x] 2.4 Implement playbook application notes linked to bet and active hypothesis.
- [x] 2.5 Update read models so `list_playbooks` and `bet_context` include source summaries, tags, and playbook applications without internal join identifiers.
- [x] 2.6 Add domain tests for creation, editing, default preservation, extraction, source validation, tag copying/replacement, application notes, and pivot preservation.

## 3. MCP Surface

- [x] 3.1 Add `extract_win` MCP tool with structured success and validation-error payloads.
- [x] 3.2 Add MCP tool support for applying a playbook to a bet with notes.
- [x] 3.3 Update `betfolio://playbooks` to include seeded and user-created playbooks with source summaries and tags.
- [x] 3.4 Update `betfolio://bets/{slug}` to include applied playbook summaries and notes.
- [x] 3.5 Add MCP tests for extraction, validation failures, playbook application, resource shape, and privacy of internal identifiers.

## 4. Web Command Center

- [x] 4.1 Add compact playbook extraction form to bet detail and preserve invalid form data on validation failure.
- [x] 4.2 Add a playbooks web surface for listing seeded/user-created playbooks with tags, steps, and source summaries.
- [x] 4.3 Add editing workflow for user-created playbooks while preserving seeded defaults.
- [x] 4.4 Add bet detail workflow for applying a playbook with notes and showing applied playbooks in context.
- [x] 4.5 Keep responsive styling compact and consistent with the existing command-center UI.
- [x] 4.6 Add web tests for extraction success/failure, playbook listing/editing, application success/failure, and detail rendering.

## 5. Verification And Docs

- [x] 5.1 Update README with playbook extraction, application, and MCP usage notes.
- [x] 5.2 Review implementation diff for behavior drift and ensure relevant OpenSpec docs still match the product.
- [x] 5.3 Run `uv run ruff format --check .`.
- [x] 5.4 Run `uv run ruff check .`.
- [x] 5.5 Run `uv run mypy src tests`.
- [x] 5.6 Run `uv run pytest`.
- [x] 5.7 Run `uv run openspec validate add-playbook-extraction`.
