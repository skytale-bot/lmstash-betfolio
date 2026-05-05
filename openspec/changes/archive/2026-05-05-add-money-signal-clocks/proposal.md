## Why

Betfolio tracks signals, but paid evidence does not yet have a visible freshness clock. A bet can keep collecting weak activity while the last real money signal gets stale, making pricing, follow-up, and kill/iterate decisions easier to postpone.

## What Changes

- Add money signal clocks that calculate each active bet's time since last revenue, preorder, paid pilot, or other explicit money signal.
- Classify clocks into deterministic statuses such as `fresh`, `cooling`, `stale`, and `missing`.
- Surface money-clock urgency in `/today` and bet detail so stale or missing paid evidence drives the next pricing or distribution action.
- Add MCP-readable money-clock context for ChatGPT daily triage and single-bet review.
- Keep the feature read-model-first; no auth, billing, publishing, graph view, public portfolio changes, notifications, or automated payment-provider imports.

## Capabilities

### New Capabilities

- `money-signal-clocks`: Paid-signal freshness calculation, status thresholds, explainable next actions, and shared read model.

### Modified Capabilities

- `web-command-center`: `/today` and bet detail show money-signal clock status and next action guidance.
- `mcp-chatgpt-app`: MCP resources include money-signal clock context through shared services.

## Impact

- Affected code: shared reporting/read models, MCP resources, `/today` route/template, bet detail template, README, and tests.
- Affected APIs: existing `betfolio://today` and `betfolio://bets/{slug}` resources include bounded money-clock context.
- Dependencies: no new runtime dependencies expected.
- Systems: single-user local Betfolio remains the product boundary.
