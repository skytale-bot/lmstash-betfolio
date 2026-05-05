## Why

Betfolio can now preserve hypotheses, compare tags, extract playbooks, and show the
flywheel, but the founder still has to manually connect past evidence to the next
action. Recommendation nudges are needed now so the system can turn reusable memory
into concrete distribution moves before public portfolio work expands the surface area.

## What Changes

- Add deterministic recommendation nudges for active and parked bets.
- Match bets to reusable playbooks and relevant failed hypotheses using shared audience
  and channel tags.
- Rank nudges by evidence strength, tag overlap, source quality, and prior application.
- Support dismissing nudges so repeated low-value suggestions do not pollute `/today`.
- Support applying playbook nudges through the existing playbook application workflow.
- Surface nudges in `/today`, `/flywheel`, and MCP-readable context.
- Keep recommendations rule-based and explainable.

## Capabilities

### New Capabilities

- `recommendation-nudges`: Deterministic reusable-learning suggestions, including
  playbook recommendations, negative lessons, ranking, dismissal, and application state.

### Modified Capabilities

- `web-command-center`: Show recommendation nudges where the founder chooses the next
  market action.
- `flywheel-dashboard`: Include recommendation nudges in the reusable-learning view.
- `mcp-chatgpt-app`: Expose recommendation nudges through MCP-readable context and
  tools/resources.

## Impact

- Persistence: add local SQLite storage for dismissed recommendation nudges.
- Domain/read models: add recommendation generation and ranking in shared services.
- MCP: expose structured nudge data and dismissal/application operations without leaking
  internal row IDs.
- Web UI: add compact nudge sections/actions to `/today` and `/flywheel`.
- Tests: add domain, MCP, and web coverage for matching, ranking, dismissal, and
  rendering.
- Non-goals: no ML scoring, no external data enrichment, no graph visualization, no
  public portfolio pages, no auth/billing, and no publishing automation.
