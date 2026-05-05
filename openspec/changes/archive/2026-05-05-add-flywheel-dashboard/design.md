## Context

Betfolio already tracks the evidence that a flywheel needs: bets, active and archived hypotheses, taxonomy tags, exposures, weighted signals, decisions, playbooks, and playbook applications. These are currently visible mostly through `/today`, `/bets`, bet detail, `/playbooks`, and separate MCP resources. The dashboard should synthesize those existing records into reusable learning without creating a new tracking workflow.

The app is local-first, single-user, FastMCP plus Starlette/Jinja. Shared reporting belongs in `BetfolioService` through `ReportingMixin`, then both MCP and web routes should read the same payload.

## Goals / Non-Goals

**Goals:**

- Add a shared `flywheel()` read model that returns portfolio-level learning from existing data.
- Surface repeated audience/channel tags, high-weight signals, failed hypotheses, extracted playbooks, and playbook applications.
- Provide `/flywheel` as a compact web dashboard with query-string filters.
- Provide `betfolio://flywheel` as a read-only MCP resource with bounded, user-facing fields.
- Keep implementation small and testable without new dependencies or schema changes.

**Non-Goals:**

- Automated recommendation nudges.
- Dismiss/apply recommendation workflow.
- Public portfolio pages or build-log publishing.
- Graph visualization.
- Auth, billing, or multi-user sharing.
- ML scoring or external enrichment.

## Decisions

### Shared reporting payload

Add `ReportingMixin.flywheel(filters: FlywheelFilters | dict | None = None)` or a similarly direct method on `BetfolioService`. It will return a dictionary with stable top-level sections:

- `summary`: counts and filter echo.
- `tag_repeats`: repeated audience/channel tags with counts and related bets/playbooks.
- `strong_signals`: recent medium/high signals with bet, hypothesis, tags, value, and occurred date.
- `failed_hypotheses`: archived hypotheses with pivot reason/outcome, bet, tags, and archived date.
- `reusable_playbooks`: seeded and extracted playbooks with tags, source, and application count.
- `applications`: recent playbook applications with bet, hypothesis, playbook, notes, and date.

Rationale: one shared read model prevents MCP/web drift and keeps all synthesis logic close to existing reporting helpers. Alternative considered: compute separately in templates and MCP resources. That would duplicate filtering, privacy trimming, and sorting rules.

### No persistence migration

The dashboard composes existing tables. Filters are query parameters, not saved preferences. No schema changes are expected.

Rationale: the feature is a read surface over existing memory. Saved dashboard state would create product surface without clear behavior value yet.

### Bounded resource output

The MCP resource should return the same conceptual sections as the web read model, but only public/domain fields: slugs, names, stages, decisions/status, tag slug/name/kind, signal kind/weight/value, source summaries, notes, and dates. It must not expose internal join IDs or unrelated raw rows.

Rationale: ChatGPT needs enough context to explain reusable learning, not database internals. Alternative considered: expose raw SQL-shaped records. That would leak implementation details and make future migrations harder.

### Simple deterministic filtering

Support query-string filters on `/flywheel` for `tag`, `stage`, `status` or `decision`, and `weight`. The same filter shape can be accepted by the reporting method so tests can cover the behavior without rendering HTML.

Rationale: filtering should help scan a growing portfolio while staying predictable. Recommendation scoring belongs in the later `add-recommendation-nudges` wave.

## Risks / Trade-offs

- Read model grows too much for `reporting.py` -> keep helper methods small and split a `flywheel.py` mixin if `reporting.py` approaches the file-size guardrail.
- Tag repeat counts become misleading when seeded playbooks dominate -> include source type/counts so default playbooks do not look like validated wins.
- MCP payload becomes too large -> cap lists to recent/top items and include counts in `summary`.
- Dashboard looks like analytics vanity -> prioritize evidence, source bet, next reuse context, and negative lessons over charts.
- Old local databases may lack newer tag/playbook tables -> existing bootstrap migrations must run before dashboard queries; tests should use `create_service`.

## Migration Plan

1. Add read-model code and tests against bootstrapped SQLite databases.
2. Add the MCP resource and resource discovery/read tests.
3. Add `/flywheel`, navigation, template, styles, and web tests.
4. Update README and `waves.md`.
5. Run the full local gate: `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy src tests`, and `uv run pytest`.

Rollback is removing the route/resource and read-model code. No data rollback is needed because this wave should not change persistence.

## Open Questions

- Should the first implementation show only high-weight signals or medium and high? Default to medium/high, with a `weight` filter.
- Should failed hypotheses include parked bets without a pivot? Defer unless a decision record contains enough explicit negative learning.
