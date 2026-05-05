## 1. Persistence

- [x] 1.1 Add an idempotent SQLite migration for dismissed recommendation nudges.
- [x] 1.2 Add persistence helpers for creating, checking, and listing dismissed nudge keys.
- [x] 1.3 Add migration tests for fresh databases and existing databases.

## 2. Recommendation Domain

- [x] 2.1 Add a recommendation module/mixin and wire it into `BetfolioService`.
- [x] 2.2 Generate stable nudge keys for playbook and failed-hypothesis nudges.
- [x] 2.3 Generate playbook nudges from target active hypothesis tags and reusable playbook/source tags.
- [x] 2.4 Generate failed-hypothesis warning nudges from shared audience/channel tags.
- [x] 2.5 Implement deterministic ranking and bounded output with rationale strings and matched tags.
- [x] 2.6 Filter closed bets, self-recommendations, dismissed nudges, and playbooks already applied to the target active hypothesis.
- [x] 2.7 Implement dismissal and playbook-nudge application through shared domain services.

## 3. MCP Surface

- [x] 3.1 Add `betfolio://recommendations` resource backed by the shared recommendation read model.
- [x] 3.2 Include bounded recommendation nudges in `betfolio://today`.
- [x] 3.3 Add `dismiss_recommendation_nudge` MCP tool.
- [x] 3.4 Add `apply_recommendation_nudge` MCP tool for playbook nudges.
- [x] 3.5 Ensure MCP nudge payloads expose stable keys and public summaries, not internal IDs.

## 4. Web Surface

- [x] 4.1 Add recommendation nudges to `/today` item context and template rendering.
- [x] 4.2 Add recommendation nudges to `/flywheel` read model and template rendering.
- [x] 4.3 Add web POST routes/forms for dismissing nudges.
- [x] 4.4 Add web POST route/form for applying playbook nudges with notes.
- [x] 4.5 Keep nudge UI compact and secondary to existing triage reasons.

## 5. Tests

- [x] 5.1 Add domain tests for playbook matching, failed-hypothesis matching, ranking, bounded output, and exclusion rules.
- [x] 5.2 Add domain tests for dismissal and playbook-nudge application.
- [x] 5.3 Add MCP tests for recommendation resource, today resource recommendations, dismissal tool, application tool, and invalid actions.
- [x] 5.4 Add web tests for `/today` rendering, `/flywheel` rendering, dismissal, application, and invalid action handling.

## 6. Documentation And Verification

- [x] 6.1 Update README and `waves.md` for recommendation nudges and MCP/web workflows.
- [x] 6.2 Review changed diffs for project style, privacy, and OpenSpec coverage.
- [x] 6.3 Run `uv run ruff format --check .`.
- [x] 6.4 Run `uv run ruff check .`.
- [x] 6.5 Run `uv run mypy src tests`.
- [x] 6.6 Run `uv run pytest`.
