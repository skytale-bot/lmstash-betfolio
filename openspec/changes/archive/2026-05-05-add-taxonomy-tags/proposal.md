## Why

Betfolio can track pivots, exposures, and signals, but it cannot reliably compare bets across audiences or channels because those concepts still live mostly as free text. Structured tags are needed now so future playbook extraction, flywheel views, and recommendation nudges can reuse evidence across related bets.

## What Changes

- Add reusable taxonomy tags for audience and channel concepts.
- Allow active hypotheses to carry audience and channel tags while preserving existing free-text audience and primary channel fields.
- Allow exposure and signal entries to carry tags when the evidence points at a specific audience or channel.
- Normalize seeded playbook tags into the same taxonomy vocabulary or expose them through a compatibility layer backed by the new tag model.
- Add MCP tools/resources for listing tags and updating hypothesis tags.
- Include tags in `betfolio://today`, `betfolio://bets/{slug}`, and relevant tool responses.
- Show and edit tags in the web command center, starting with bet detail and compact display on `/today` and `/bets`.
- Defer recommendation rules, flywheel dashboard, public portfolio pages, graph view, auth, billing, publishing, and external data enrichment.

## Capabilities

### New Capabilities

- `taxonomy-tags`: Defines reusable audience/channel tags and how they attach to hypotheses and ledger evidence.

### Modified Capabilities

- `bet-ledger`: Active hypotheses, exposures, signals, and playbooks gain structured tag associations while preserving existing evidence fields.
- `mcp-chatgpt-app`: MCP reads and updates taxonomy tags through shared domain services.
- `web-command-center`: The UI displays and edits tags without turning the command center into a generic tag manager.

## Impact

- Adds SQLite persistence for taxonomy tags and join tables.
- Updates bootstrap/migration logic to preserve existing workspaces and seed default playbook tags.
- Updates `BetfolioService` with tag normalization, lookup, attachment, and context serialization.
- Updates FastMCP resources/tools and Starlette forms/templates.
- Adds domain, MCP, and web tests for tag creation, attachment, validation, and display.
- Updates README or local docs if tag syntax or MCP usage changes.
