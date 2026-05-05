## Why

Betfolio now has the primitives that make portfolio memory valuable: active and archived hypotheses, taxonomy tags, weighted signals, extracted playbooks, and playbook applications. The next gap is synthesis: the product still shows active work better than reusable learning.

## What Changes

- Add a Flywheel dashboard that surfaces compounding evidence across the portfolio.
- Add a shared flywheel read model for recent wins, failed hypotheses, reusable playbooks, strong signals, repeated audience/channel tags, and playbook applications.
- Add a `/flywheel` web route with compact filters for tag, stage, decision/status, and signal weight where useful.
- Add a `betfolio://flywheel` MCP resource so ChatGPT can reason over portfolio learning without scraping individual bets.
- Keep the feature read-only in this wave.
- Defer automated recommendation nudges, graph visualization, public portfolio pages, auth, billing, publishing, and ML scoring.

## Capabilities

### New Capabilities

- `flywheel-dashboard`: Shows reusable portfolio learning across bets, hypotheses, signals, tags, and playbooks through shared reporting, web UI, and MCP resource access.

### Modified Capabilities

- `mcp-chatgpt-app`: Adds discovery and read behavior for `betfolio://flywheel`.
- `web-command-center`: Adds the `/flywheel` route and navigation as part of the local command center.

## Impact

- Affected code: `src/betfolio/reporting.py`, `src/betfolio/app.py`, `src/betfolio/templates/`, `src/betfolio/static/styles.css`.
- Affected tests: domain/reporting coverage, MCP resource discovery/read coverage, and web route/filter coverage.
- Affected docs: `README.md` and `waves.md`.
- APIs: new read-only MCP resource `betfolio://flywheel`; no new write tools.
- Persistence: no schema migration expected; the dashboard should compose existing bets, hypotheses, exposures, signals, decisions, tags, playbooks, and playbook applications.
- Dependencies: no new runtime dependencies expected.
