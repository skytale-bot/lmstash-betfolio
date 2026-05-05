## Why

Betfolio currently treats a bet as a single mutable hypothesis. When audience, pain, price, or channel changes, the old learning disappears; pivot history is needed before tags, flywheel recommendations, or public storytelling can be trustworthy.

## What Changes

- Add explicit experiment hypotheses linked to bets.
- Maintain exactly one active hypothesis per bet.
- Create an initial active hypothesis for existing and newly created bets from their current evidence fields.
- Add pivot behavior that archives the current hypothesis with reason, outcome, and decision metadata, then starts a new active hypothesis.
- Associate exposures and signals with the active hypothesis so new pivots can be evaluated separately.
- Extend MCP with a `pivot_bet` tool and hypothesis-aware bet resources.
- Extend the bet detail UI to show active hypothesis, pivot form, and hypothesis history.
- Defer taxonomy tags, flywheel dashboard, recommendations, and public portfolio changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bet-ledger`: Add hypothesis versioning, active hypothesis invariants, pivot history, and hypothesis-scoped evidence.
- `mcp-chatgpt-app`: Add `pivot_bet` and include active/past hypothesis context in bet resources and tool responses.
- `web-command-center`: Add active hypothesis display, pivot workflow, and pivot history to bet detail.

## Impact

- Adds a `hypotheses` persistence model and migration/bootstrap path.
- Updates bet creation/update services to manage active hypothesis fields.
- Updates exposure and signal logging to associate entries with the active hypothesis.
- Updates stage gate validation to use the active hypothesis for audience, pain, price, and channel evidence.
- Updates tests across domain, MCP, and web layers.
- Updates README or runtime docs if the data model or workflows change visibly.
