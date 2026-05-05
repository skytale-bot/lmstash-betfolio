## Why

The public portfolio can show selected bets, but it still requires manual extra work to turn private milestones into build-in-public proof. Build-log publishing lets completed exposure, signal, and decision events become public entries without exposing the full private ledger.

## What Changes

- Add publishable build-log entries linked to a bet and active hypothesis.
- Let users draft, publish, unpublish, and list build-log entries.
- Add one-click publishing from selected exposure, signal, or decision events on bet detail.
- Render published entries on the public profile for bets with `build-log` or `public` visibility.
- Keep raw private notes, references, next actions, and archived pivot history hidden unless copied into the public entry body.
- Keep social posting, AI copy generation, RSS, custom domains, auth, and analytics out of scope.

## Capabilities

### New Capabilities

- `build-log-publishing`: Publishable build-log entries, source event conversion, publish/unpublish workflow, and public build-log read model.

### Modified Capabilities

- `bet-ledger`: The ledger gains public build-log entries linked to bets, hypotheses, and optional source events.
- `web-command-center`: Bet detail gains controls to create, publish, unpublish, and inspect build-log entries from private events.
- `public-portfolio-surface`: Public profile output includes published build-log entries for public-facing bets while preserving privacy redaction.

## Impact

- Affected code: SQLite schema/bootstrap, shared domain service facade, new build-log service module, web route module, bet detail template, public profile template/read model, README, and tests.
- Affected APIs: no new external API dependency; MCP can expose build-log tools/resources only if implementation scope stays small.
- Dependencies: no new runtime dependencies expected.
- Systems: local-first single-user Betfolio remains the product boundary.
