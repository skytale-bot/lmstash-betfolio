## Context

Betfolio’s forcing function currently relies on exposure recency, stage gates, signals, and build budgets. It can tell when a bet lacks market evidence, but it cannot detect the common failure mode where build work keeps accumulating while distribution stalls. The next wave should make build effort explicit without turning Betfolio into a time tracker.

The existing architecture already has the right shape: SQLite for append-only ledger records, shared domain mixins for write workflows, `ReportingMixin` for `/today` and bet context, MCP tools/resources in `app.py`, and server-rendered web forms. The ratio monitor should follow that pattern and avoid new dependencies.

## Goals / Non-Goals

**Goals:**

- Record build sessions linked to bets and the active hypothesis at log time.
- Validate build session minutes and summary so entries remain useful.
- Compute a deterministic build/marketing ratio status from recent active-hypothesis build sessions and exposures.
- Show warnings in `/today` and bet detail when build work outpaces exposure work.
- Expose build session logging through MCP and include ratio context in existing MCP resources.
- Keep the metric simple enough to explain in one sentence.

**Non-Goals:**

- No automatic time tracking, editor integration, calendar import, or git commit mining.
- No separate analytics dashboard.
- No ML-based prioritization.
- No external notifications.
- No changes to public profile or build-log publishing.

## Decisions

1. **Persist build sessions as their own ledger table.**

   Rationale: build work is a first-class behavior Betfolio wants to measure. A `build_sessions` table keeps it append-only and separate from bet snapshots, exposures, signals, decisions, and build-log entries.

   Alternative considered: reuse `build_spent` on bets. Rejected because a counter cannot preserve dates, active hypothesis linkage, summaries, or recent ratio windows.

2. **Attach build sessions to the active hypothesis at creation time.**

   Rationale: pivots reset what “current evidence” means. Ratio warnings should compare build work and exposure work for the same active hypothesis by default, while older build sessions remain useful history.

   Alternative considered: link only to bet. Rejected because build-heavy work before a pivot would keep penalizing the new hypothesis.

3. **Use a deterministic recent-window ratio.**

   Rationale: the user needs a clear warning, not opaque scoring. The initial read model should calculate recent build minutes, recent exposure count, minutes per exposure, and a status such as `ok`, `watch`, or `warning`.

   Proposed default: a seven-day window; warn when there are at least 180 recent build minutes and zero exposure events, or when minutes per exposure exceeds a conservative threshold. Treat no build work as `ok`.

   Alternative considered: lifetime build/marketing ratio. Rejected because old evidence makes current triage noisy.

4. **Keep write workflows in a focused service mixin.**

   Rationale: both MCP and web should call the same validation and persistence path. A small `build_sessions.py` mixin keeps `ledger.py` from becoming a catch-all while preserving the existing `BetfolioService` facade.

   Alternative considered: add everything to `ReportingMixin`. Rejected because reporting should read, not own writes.

5. **Expose warnings in existing surfaces instead of adding a page.**

   Rationale: the behavior matters at the moment of triage and bet review. `/today`, `betfolio://today`, `betfolio://bets/{slug}`, and bet detail are enough for this wave.

   Alternative considered: a ratio dashboard. Rejected as too much surface area before the metric proves useful.

## Risks / Trade-offs

- Manual build logging may be skipped -> MCP tool and compact web form make logging quick, but the metric stays best-effort.
- Thresholds may feel too strict or too loose -> keep constants centralized and tests explicit so the rule can evolve.
- A single exposure count can hide low-quality marketing -> this wave uses existing exposure ledger semantics; future signal clocks can refine quality.
- Ratio warnings may duplicate existing scope creep warnings -> present them as distribution imbalance, not budget overrun.
- Build notes could contain private content -> MCP and public surfaces must not expose unrelated notes beyond private bet context.

## Migration Plan

- Add `build_sessions` with bet, hypothesis, minutes, summary, notes, occurred timestamp, and created timestamp.
- Backfill nothing; existing `build_spent` remains unchanged.
- Existing databases gain the table during bootstrap.
- Rollback can ignore the table; existing bet, exposure, signal, decision, and public profile behavior remains intact.

## Open Questions

- Whether `build_spent` should eventually be derived from build sessions. Default answer for this wave: keep it manual and unchanged.
- Whether warning thresholds should become user-configurable. Default answer: hard-code first, configure only after real use shows the right knobs.
