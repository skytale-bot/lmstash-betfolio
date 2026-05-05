## Why

Betfolio already tracks exposure and signals, but it still has no explicit record of build effort. That leaves builder bias invisible until a bet has already drifted into too much product work and too little market contact.

## What Changes

- Add build-session logging for active bets.
- Track build minutes, summary, optional notes, and active hypothesis linkage.
- Add deterministic build/marketing ratio checks that compare recent build effort against recent exposure activity.
- Surface ratio warnings in `/today` and bet detail when a bet is building without enough market contact.
- Add MCP support so ChatGPT can log build sessions and read ratio status in daily triage.
- Keep work local-first and deterministic; no calendar import, timers, billing, analytics, or automated activity tracking.

## Capabilities

### New Capabilities

- `build-marketing-ratio-monitor`: Build-session records, ratio calculation, warning thresholds, and shared read model.

### Modified Capabilities

- `bet-ledger`: The ledger gains build-session entries linked to bets and active hypotheses.
- `web-command-center`: `/today` and bet detail show build/marketing ratio warnings and provide a build-session logging workflow.
- `mcp-chatgpt-app`: MCP exposes build-session logging and ratio context through shared services.

## Impact

- Affected code: SQLite schema/bootstrap, shared domain service facade, reporting read models, MCP tools/resources, bet detail route/template, `/today` template, README, and tests.
- Affected APIs: new MCP tool for logging build sessions; existing `betfolio://today` and bet resources include ratio context.
- Dependencies: no new runtime dependencies expected.
- Systems: single-user local Betfolio remains the product boundary.
