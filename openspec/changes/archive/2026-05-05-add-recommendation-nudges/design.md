## Context

Betfolio already has the evidence needed for simple recommendations: active
hypotheses, archived pivots, audience/channel tags, weighted signals, extracted
playbooks, playbook applications, `/today`, and `/flywheel`. The missing layer is an
explainable read model that turns those records into next actions.

The product is local-first and MCP-first. Recommendation behavior must live in shared
domain services so ChatGPT resources/tools and server-rendered web routes stay aligned.
MCP output must expose user-facing nudge context without raw database IDs or private
implementation metadata.

## Goals / Non-Goals

**Goals:**

- Generate deterministic recommendation nudges for active and parked bets.
- Recommend playbooks when a target bet shares audience/channel tags with a reusable
  playbook or its source hypothesis.
- Warn from failed hypotheses when a target bet overlaps with archived failed evidence.
- Explain every nudge with matched tags, source evidence, and a clear suggested action.
- Allow nudges to be dismissed and excluded from later `/today`, `/flywheel`, and MCP
  recommendation reads.
- Allow playbook recommendation nudges to be applied through the existing playbook
  application workflow.

**Non-Goals:**

- No ML scoring, LLM-generated recommendations, external data enrichment, or hidden
  heuristics.
- No public portfolio, build-log publishing, graph view, auth, billing, or multi-user
  permissions.
- No new frontend stack or separate recommendation service.
- No automatic mutation of bets, hypotheses, tags, signals, or playbooks from simply
  reading nudges.

## Decisions

### Decision: Add a `recommendations.py` domain module

Create a focused module/mixin for recommendation read models, dismissal, and nudge
application helpers. `BetfolioService` remains the public facade and reuses existing
playbook application behavior when applying a recommendation.

Rationale: `reporting.py` is already near the read-model boundary for `/today` and
`/flywheel`; recommendations are related but distinct enough to keep matching and
ranking rules isolated. Alternative considered: place everything in `reporting.py`.
Rejected because it would make the file harder to keep below the project LOC target.

### Decision: Use stable nudge keys instead of exposing internal IDs

Each generated nudge gets a deterministic key derived from nudge type, target bet slug,
source playbook slug or source bet/hypothesis version, and matched tag slugs. The key is
used for dismissal and MCP/web actions.

Rationale: nudges are generated read-model entries, not first-class source records.
Stable keys let the user dismiss a suggestion without exposing database IDs or storing
full generated payloads. Alternative considered: store all nudges in a table. Rejected
because recommendations should reflect current evidence without a sync job.

### Decision: Persist only dismissed nudges

Add a `dismissed_recommendation_nudges` SQLite table with `nudge_key`, optional
`bet_slug`, `reason`, `dismissed_at`, and `expires_at`. Reads filter dismissed keys.

Rationale: local dismissal is the only required mutable state. Keeping generated nudges
stateless avoids stale recommendation rows after tags, playbooks, or pivots change.
Alternative considered: no persistence. Rejected because repeated irrelevant nudges would
weaken `/today`.

### Decision: Rank with transparent integer scoring

Rank playbook nudges by matched tag count, high/medium source signal, extracted/user
provenance, prior application count, and recency where available. Rank warning nudges
from failed hypotheses by matched tag count and whether the failure has a recorded
outcome. Include the score and reason strings in the read model.

Rationale: simple scoring is easy to test, inspect, and explain through ChatGPT.
Alternative considered: LLM scoring. Rejected for local-first determinism and privacy.

### Decision: Apply playbook nudges via existing playbook application workflow

For `playbook` nudges, applying a nudge records a playbook application against the target
bet's active hypothesis and then dismisses that nudge key. `warning` nudges are not
applyable; they can only be dismissed or used as context for manual action.

Rationale: playbook application already captures the intended state change and notes.
Recommendation code should not invent parallel application semantics.

### Decision: Surface bounded nudges in existing views/resources

Add nudges to `/today`, `/flywheel`, `betfolio://today`, and a dedicated
`betfolio://recommendations` resource. Add a `dismiss_recommendation_nudge` MCP tool and
web POST route. Do not add a separate page.

Rationale: recommendations matter at decision points, not as another inventory page. A
dedicated MCP resource is still useful when ChatGPT is asked directly for reusable plays.

## Risks / Trade-offs

- Weak tag hygiene can produce weak nudges → require tag overlap in generated nudges and
  expose matched tags in every explanation.
- Seeded default playbooks may dominate early results → rank source evidence and prior
  applications above default provenance, while still keeping seeded playbooks useful for
  empty workspaces.
- Dismissed keys may stop matching after source edits → deterministic keys include stable
  slugs and source versions; changed source context can generate a new key when the
  suggestion materially changes.
- Extra `/today` noise can hide urgent gate failures → keep nudges bounded per bet and
  visually secondary to existing triage reasons.
- Applying a nudge could duplicate an existing application → recommendation generation
  excludes playbooks already applied to the target active hypothesis.

## Migration Plan

1. Add an idempotent SQLite migration for `dismissed_recommendation_nudges`.
2. Backfill is not required because recommendations are generated from existing evidence.
3. Rollback is safe by ignoring the dismissal table; no core ledger records depend on it.
4. Keep MCP payloads compatible by adding recommendation fields rather than removing
   existing resource fields.

## Open Questions

- Should dismissed nudges expire automatically after 30-90 days, or remain dismissed
  until the source/target key changes? Initial implementation can support nullable
  `expires_at` and leave automatic expiry unused.
- Should warning nudges from failed hypotheses appear in `/today` for parked bets, or
  only active bets? Initial proposal includes active and parked bets to support restart
  decisions.
