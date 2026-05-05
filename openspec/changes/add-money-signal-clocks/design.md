## Context

Betfolio already records weighted signals against the active hypothesis and uses `/today`, bet detail, and MCP resources as the main triage surfaces. Revenue and preorder signals are already treated as high-value evidence, but their freshness is implicit. The new capability should turn paid evidence recency into a deterministic clock without adding payment integrations or another dashboard.

The existing architecture fits this as a read-model addition: `ReportingMixin` can compute clocks from signal rows, `BetfolioService` can expose the shared result, web routes can render it, and MCP resources can return the same bounded fields to ChatGPT. No separate SPA, worker, service, or external dependency is needed.

## Goals / Non-Goals

**Goals:**

- Compute a money-signal clock for each active or parked bet from active-hypothesis signal history.
- Treat explicit paid signal kinds, such as `revenue`, `preorder`, `paid-pilot`, `subscription`, and `paid-consulting`, as money signals.
- Return explainable status fields: status, days since last money signal, last signal summary, threshold days, rationale, and next action.
- Include money-clock context in `/today`, bet detail, `betfolio://today`, and `betfolio://bets/{slug}` through shared reporting logic.
- Keep output bounded and free of internal database identifiers.

**Non-Goals:**

- No Stripe, Lemon Squeezy, bank, email, calendar, or webhook integration.
- No new public portfolio fields or publishing behavior.
- No notifications, reminders, background scheduler, or calendar alarms.
- No ML recommendation model or separate graph view.
- No change to how signals are logged beyond documenting which kinds count as money signals.

## Decisions

1. **Implement clocks as a derived read model.**

   Rationale: signals already capture occurred dates, active hypothesis linkage, weight, notes, value, and source. A read model can calculate paid evidence freshness without duplicating signal data.

   Alternative considered: persist a `money_signal_clocks` table. Rejected because clocks are deterministic and would need invalidation after signal edits, pivots, or future imports.

2. **Scope clocks to the active hypothesis by default.**

   Rationale: a pivot means the old market assumption no longer proves the new one. Money signals attached to archived hypotheses should remain in history but should not make a new hypothesis look fresh.

   Alternative considered: use lifetime bet money signals. Rejected because old paid evidence can hide that the current audience, pain, price, or channel has no paid proof yet.

3. **Use explicit money signal kind matching.**

   Rationale: the clock should answer "when did money last move?" not "when did any encouraging signal happen?" Explicit kinds keep weak qualitative feedback from resetting the clock.

   Alternative considered: count any high-weight signal. Rejected because a high-weight interview or waitlist signal is valuable but not a money signal.

4. **Use deterministic threshold statuses.**

   Rationale: founders need predictable triage. Initial constants can classify clocks as `fresh`, `cooling`, `stale`, or `missing` using day thresholds and stage context.

   Proposed default: `fresh` at 0-14 days, `cooling` at 15-30 days, `stale` after 30 days, and `missing` when no active-hypothesis money signal exists.

   Alternative considered: rank by a composite score only. Rejected because raw clock status is easier to inspect and test.

5. **Expose clocks through existing surfaces.**

   Rationale: money freshness matters during daily triage and single-bet review. `/today`, bet detail, `betfolio://today`, and `betfolio://bets/{slug}` cover those moments without creating another place to check.

   Alternative considered: add `/money-clocks`. Rejected as extra navigation before the workflow proves it needs a dedicated surface.

## Risks / Trade-offs

- Signal kind drift -> centralize money-kind constants and document accepted values in README.
- Legitimate paid evidence logged under a custom kind will not reset the clock -> show next action that tells the user to record explicit revenue/preorder/paid-pilot evidence.
- Thresholds may be too aggressive for some bets -> keep constants small and tests explicit so thresholds can evolve later.
- Pivots may make a bet look `missing` immediately -> intentional; the new hypothesis needs its own money evidence.
- MCP context may expose private revenue notes -> return bounded summaries and avoid raw internal IDs, unrelated bets, and public-profile-only data.

## Migration Plan

- No schema migration required for the first implementation.
- Add constants and read-model functions only.
- Existing signal rows are reused; only rows whose kind matches the money-kind set count as money signals.
- Rollback removes read-model fields from web and MCP outputs without mutating ledger data.

## Open Questions

- Whether `value` should affect clock urgency or only signal freshness. Default answer: freshness first; amount-based scoring can come later.
- Whether stage-specific thresholds should replace global thresholds. Default answer: use global thresholds first, then tune from real usage.
