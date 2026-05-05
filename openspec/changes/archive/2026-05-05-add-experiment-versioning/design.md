## Context

The current Betfolio foundation stores hypothesis-like evidence directly on `bets`: audience, pain, price hypothesis, primary channel, next marketing action, and next build action. This works for the first active idea, but it loses history when a bet pivots.

The next wave from `waves.md` is experiment memory. Betfolio needs to preserve old assumptions and their outcomes before structured tags, recommendations, flywheel views, or public storytelling can be accurate.

## Goals / Non-Goals

**Goals:**

- Add persistent hypothesis versions for each bet.
- Preserve one active hypothesis per bet.
- Create a pivot operation shared by MCP tools and web routes.
- Scope exposures and signals to the hypothesis active when they were recorded.
- Keep existing `/today`, `/bets`, and bet detail workflows working.
- Backfill existing bets with an initial active hypothesis.

**Non-Goals:**

- Taxonomy tags.
- Recommendation nudges.
- Public portfolio/build-log publishing.
- Rich analytics or graph views.
- Multi-user review/approval flows for pivots.

## Decisions

### Decision: Add `hypotheses` as a first-class table

Add a `hypotheses` table linked to `bets`.

Fields:

- `id`
- `bet_id`
- `version`
- `status`: `active` or `archived`
- `audience`
- `pain`
- `price_hypothesis`
- `primary_channel`
- `next_marketing_action`
- `next_build_action`
- `pivot_reason`
- `outcome`
- `created_at`
- `archived_at`

Alternatives considered:

- Store JSON history on `bets`: simpler migration, but hard to query and link to exposure/signal rows.
- Duplicate full bet rows for pivots: preserves history but breaks the “one bet with many experiments” mental model.

### Decision: Keep current bet fields as active-hypothesis denormalization for now

The existing web UI, `/today`, board cards, stage gates, and MCP resources already read evidence fields from `bets`. To keep this change focused, the active hypothesis will update those fields when created or edited.

The `hypotheses` row is the historical record. The `bets` fields remain an active snapshot until a later refactor removes or narrows duplication.

### Decision: Existing bets get an initial hypothesis during bootstrap/migration

On database bootstrap, any bet without hypotheses will receive `version = 1` active hypothesis populated from the current bet evidence fields. New bet creation also creates version 1.

This allows the feature to work on existing local data without manual migration steps.

### Decision: Pivot archives current hypothesis and creates the next active one atomically

`pivot_bet` will:

1. Require an active hypothesis.
2. Require pivot reason and at least one meaningful new evidence field.
3. Mark the current hypothesis archived with reason/outcome and timestamp.
4. Create the next version as active.
5. Update the bet active snapshot fields from the new hypothesis.

The operation must be transactional so a bet never has zero or multiple active hypotheses after a failed pivot.

### Decision: Exposures and signals become hypothesis-scoped

Add nullable `hypothesis_id` columns to `exposures` and `signals`, then populate new entries with the active hypothesis. Existing entries are associated with the backfilled active hypothesis where possible.

This keeps old data readable while letting new pivots reset evidence context for stage gates, `/today`, and detail views.

### Decision: Stage gates use active hypothesis evidence

Gate validation will evaluate audience, pain, price, channel, next marketing action, and hypothesis-scoped exposure evidence from the active hypothesis. Bet snapshot fields can still be used for display.

### Decision: MCP and web stay thin over shared services

Add domain service methods:

- `get_active_hypothesis(slug)`
- `list_hypotheses(slug)`
- `pivot_bet(...)`
- `update_active_hypothesis(...)`

MCP tools and web routes call these services; they do not implement pivot logic themselves.

## Risks / Trade-offs

- Duplicate active fields can drift between `bets` and `hypotheses` → keep all updates behind service methods and test sync behavior.
- Migration may misclassify old exposure/signal rows → backfill to the initial hypothesis and document that historical pre-feature rows belong to version 1.
- Pivots may be overused for small edits → require a pivot reason and keep normal evidence editing for same-hypothesis refinement.
- `/today` rankings may change after hypothesis-scoped evidence → test neglected-marketing ordering with multiple hypothesis versions.
- MCP responses may expose too much history → return concise active hypothesis plus bounded pivot history, not raw debug internals.

## Migration Plan

1. Add `hypotheses` table.
2. Add nullable `hypothesis_id` columns to `exposures` and `signals`.
3. On bootstrap, create initial active hypotheses for bets without one.
4. Backfill exposure/signal rows without hypothesis IDs to the bet's first hypothesis.
5. Update services to write hypothesis IDs for new exposure/signal rows.
6. Keep rollback simple for local MVP: preserve old bet fields so existing UI remains usable even if hypothesis reads are disabled.

## Open Questions

- Should pivot outcome be constrained to a fixed enum now, or stay free text until flywheel/recommendation work needs structure?
- Should small audience/price/channel edits require explicit pivot prompts in the UI, or remain normal edits until the founder chooses to pivot?
