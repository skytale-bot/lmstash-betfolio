## Why

Betfolio already tracks which bets should become public, but there is no public surface that turns selected private work into distribution proof. This change creates the first public portfolio layer while keeping private strategy, evidence, and internal decision data hidden by default.

## What Changes

- Add a public profile surface at `/u/{handle}` for the local founder portfolio.
- Add profile settings for handle, display name, short bio, links, and public enabled state.
- Define public bet visibility levels: `private`, `teaser`, `build-log`, and `public`.
- Render selected bet cards grouped by status/stage so launched, building, and parked bets can become portfolio artifacts.
- Redact private evidence unless a bet visibility level explicitly allows public detail.
- Keep build-log entry publishing, custom domains, auth, social posting, and automated content generation out of scope.

## Capabilities

### New Capabilities

- `public-portfolio-surface`: Public profile settings, public portfolio rendering, bet visibility filtering, and privacy-safe public read models.

### Modified Capabilities

- `bet-ledger`: Bet visibility values become an explicit domain contract used by public publishing.
- `web-command-center`: The private web UI gains profile settings and keeps bet visibility editable from existing bet workflows.

## Impact

- Affected code: SQLite schema/bootstrap, shared domain service facade, public read model module, Starlette web routes, Jinja templates, CSS, and tests.
- Affected APIs: no external network API changes; no MCP tool is required for this wave.
- Dependencies: no new runtime dependencies expected.
- Systems: local-first single-user Betfolio remains the product boundary.
