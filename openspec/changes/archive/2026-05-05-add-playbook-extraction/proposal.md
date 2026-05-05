## Why

Betfolio can track evidence and preserve pivots, but wins still live as isolated ledger entries unless the founder manually remembers them. This change turns proven channels, offers, pricing tests, and launch moves into reusable playbooks before building the broader flywheel dashboard or recommendation layer.

## What Changes

- Add user-created playbooks in addition to seeded defaults.
- Add an `extract_win` workflow that creates a playbook from a successful bet, active hypothesis, signal, or exposure context.
- Link extracted playbooks back to source bets, hypotheses, and optional evidence entries.
- Add playbook application notes on bets so a founder can record how a reusable play is being tried again.
- Add MCP support for extracting wins and reading user-created playbooks with source/application context.
- Add a compact web surface for creating, editing, viewing, and applying playbooks.
- Keep automated recommendations, public publishing, graph views, auth, billing, and asset-library storage out of scope.

## Capabilities

### New Capabilities

- `playbook-extraction`: Covers user-created playbooks, extracting wins from evidence, source links, and applying playbooks to bets.

### Modified Capabilities

- `bet-ledger`: Playbooks change from seeded defaults only to persisted reusable records with source links and application notes.
- `mcp-chatgpt-app`: MCP gains the `extract_win` workflow and richer playbook context in resources/tool responses.
- `web-command-center`: Web UI gains playbook extraction, editing, listing, and bet-level application workflows.

## Impact

- Persistence: SQLite schema adds fields or tables for editable playbooks, source evidence links, and bet playbook applications with idempotent migration for existing databases.
- Domain: shared services add playbook creation/editing, extraction validation, source lookup, application notes, and read models reused by MCP and web.
- MCP: `/mcp` exposes `extract_win` and returns structured playbook data without internal identifiers or unrelated private data.
- Web: Starlette/Jinja routes and templates add a playbook surface while preserving the compact command-center style.
- Tests/docs: domain, MCP, web, README, and OpenSpec docs update; full local gate remains required.
