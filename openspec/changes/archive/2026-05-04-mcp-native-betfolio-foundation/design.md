## Context

Betfolio is starting from an idea/PRD state with no existing application code or specs. The product needs to act as a Small Bets OS for a solo founder: every bet must stay tied to audience, price, distribution, evidence, and decision-making instead of drifting into private engineering progress.

The primary integration surface is MCP. ChatGPT should be able to read current portfolio state and perform low-friction logging actions through a FastMCP server. The web UI is still important, but it should be a compact command center rather than the system of record.

## Goals / Non-Goals

**Goals:**

- Build the first usable foundation around a FastMCP server.
- Persist bets, hypotheses, stage gates, exposure logs, signals, decisions, and playbooks.
- Provide ChatGPT-compatible MCP tools, resources, and prompts for daily operation.
- Provide a basic polished web UI for today triage, portfolio board, and bet detail.
- Keep the first version single-user and local/development friendly.
- Make the stage model enforce distribution-before-build behavior.

**Non-Goals:**

- Public portfolio pages, build logs, SEO pages, and graph views.
- Multi-user teams, billing, OAuth account linking, or advanced permissioning.
- Automated publishing to external platforms.
- Advanced recommendations beyond seeded playbooks and deterministic triage rules.
- A separate SPA frontend unless implementation later proves it necessary.

## Decisions

### Decision: Use Python with FastMCP as the core application boundary

Betfolio will expose a FastMCP server as the main integration contract. Domain operations will be implemented once in application services, then reused by MCP tools and web routes.

Alternatives considered:

- Next.js-first app with a separate MCP server: better for rich UI, but makes MCP secondary and increases integration drift.
- Node Apps SDK-only server: aligns tightly with ChatGPT examples, but conflicts with the explicit FastMCP SDK requirement.

### Decision: Use SQLite for the first persistence layer

The MVP is single-user and needs low operational friction. SQLite is enough for structured records, local development, backups, and future migration.

Alternatives considered:

- Postgres/Supabase: better for hosted multi-user product, but premature for validating the workflow.
- Flat files: simple, but weak for filtering, stage validation, event logs, and later analytics.

### Decision: Model bets as evidence-bearing experiments, not projects

The central entity is a bet with one active hypothesis. Pivots can be added later as versioned hypotheses; the foundation still records enough structured data to support that path.

Core records:

- `bet`: slug, name, status, stage, audience, pain, price hypothesis, primary channel, next marketing action, next build action, build budget, visibility.
- `exposure`: bet, channel, audience, URL/reference, notes, count, occurred date.
- `signal`: bet, kind, weight, source, notes, value, occurred date.
- `decision`: bet, decision type, reason, decided date.
- `playbook`: name, channel tags, audience tags, steps, default flag.

### Decision: Enforce gates in service logic

Stage movement will go through a domain service that validates required fields and evidence. MCP tools and web forms must call the same service so ChatGPT and browser behavior cannot diverge.

Example gate:

```text
Offer/Price/Exposure complete
  requires audience + pain + price hypothesis + primary channel + at least one planned or completed exposure
Tiny Build
  requires above + build budget + next marketing action
```

### Decision: Keep web UI server-rendered for the foundation

The web UI should ship as a small set of server-rendered views with strong typography, clear layout, and minimal JavaScript. This is enough for `/today`, `/bets`, and `/bets/:slug` while keeping the codebase compact.

Alternatives considered:

- React SPA: useful later for graph views and rich interactions, but not needed for the first command center.
- Static HTML only: too limiting for forms, filtering, and persistence.

### Decision: Treat ChatGPT as an MCP app connector first

The foundation will expose an HTTPS-ready `/mcp` endpoint for ChatGPT connector setup. It will include resources, tools, and prompts with concise descriptions and structured outputs. Embedded ChatGPT UI components are optional and should not block the first foundation.

Initial MCP surface:

- Resources: `betfolio://today`, `betfolio://bets`, `betfolio://bets/{slug}`, `betfolio://playbooks`.
- Tools: `create_bet`, `update_bet`, `advance_stage`, `log_exposure`, `record_signal`, `decide_bet`.
- Prompts: `weekly_retro`, `launch_plan`, `pricing_review`.

## Risks / Trade-offs

- ChatGPT connector setup requires a reachable HTTPS `/mcp` endpoint → document local tunnel setup and keep the server transport compatible with Streamable HTTP.
- Single-user/local auth can leak private data if exposed carelessly → keep public deployment and OAuth out of MVP, but require explicit dev-mode connection guidance and avoid returning unnecessary identifiers.
- Server-rendered UI may constrain future graph/public surfaces → isolate domain services from views so a richer frontend can be added later.
- Stage gates may feel too rigid → return clear gate failure messages with missing fields and required evidence.
- Scope can expand into the public portfolio/flywheel too soon → keep those as non-goals and preserve schema fields only where they avoid rework.
