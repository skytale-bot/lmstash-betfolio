## 1. Persistence And Migration

- [x] 1.1 Add `hypotheses` table with bet linkage, version, status, evidence fields, pivot metadata, and timestamps.
- [x] 1.2 Add nullable `hypothesis_id` columns to exposures and signals with compatibility for existing SQLite databases.
- [x] 1.3 Backfill existing bets with active version 1 hypotheses during bootstrap.
- [x] 1.4 Backfill existing exposure and signal rows to the bet's initial hypothesis where possible.

## 2. Domain Services

- [x] 2.1 Add active hypothesis lookup and bounded hypothesis history listing.
- [x] 2.2 Update bet creation to create version 1 active hypothesis.
- [x] 2.3 Update evidence editing to sync active hypothesis and bet active snapshot fields.
- [x] 2.4 Implement transactional `pivot_bet` with reason/evidence validation and one-active-hypothesis invariant.
- [x] 2.5 Update exposure logging and signal recording to attach entries to the active hypothesis.
- [x] 2.6 Update stage gates, `/today` triage, and bet context to use active hypothesis evidence and hypothesis-scoped entries.

## 3. MCP Surface

- [x] 3.1 Add `pivot_bet` MCP tool with structured success and validation-error payloads.
- [x] 3.2 Update `betfolio://bets/{slug}` resource to include active hypothesis and bounded history.
- [x] 3.3 Update MCP tool responses to include active hypothesis summary where relevant.
- [x] 3.4 Update MCP tests for pivot success, pivot validation failure, and hypothesis-aware resources.

## 4. Web Command Center

- [x] 4.1 Show active hypothesis version and evidence on bet detail.
- [x] 4.2 Add pivot form with reason, outcome, and new hypothesis evidence fields.
- [x] 4.3 Show archived hypothesis history on bet detail.
- [x] 4.4 Preserve invalid pivot form data and show missing requirements on validation failure.
- [x] 4.5 Ensure `/today` and `/bets` still display the active hypothesis snapshot cleanly.

## 5. Verification And Docs

- [x] 5.1 Add domain tests for hypothesis bootstrap, creation, editing, pivoting, and evidence scoping.
- [x] 5.2 Add web route tests for pivot success, pivot validation failure, and hypothesis history display.
- [x] 5.3 Update README or docs with pivot workflow notes if user-visible behavior changed.
- [x] 5.4 Run `uv run ruff format --check .`.
- [x] 5.5 Run `uv run ruff check .`.
- [x] 5.6 Run `uv run mypy src tests`.
- [x] 5.7 Run `uv run pytest`.
- [x] 5.8 Review the implementation diff and update OpenSpec docs if behavior changed during implementation.
