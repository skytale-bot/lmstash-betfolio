## Context

Betfolio currently ships seeded default playbooks and exposes them through MCP and bet detail UI, but they are static examples. Wave 2 added hypothesis history and taxonomy tags, so the next compounding step is to convert a real win from a bet's active evidence into a reusable playbook with source context.

The implementation should preserve the current local-first stack: SQLite persistence, shared domain services, FastMCP tools/resources, Starlette routes, Jinja templates, and plain CSS. It should build on the recent domain split by adding playbook-specific behavior outside the already-trimmed service facade.

## Goals / Non-Goals

**Goals:**

- Persist editable user-created playbooks alongside seeded defaults.
- Extract a playbook from a bet with optional hypothesis, exposure, and signal source context.
- Preserve taxonomy tags on playbooks so later dashboard and nudge work can match by audience/channel.
- Record when a playbook is applied to a bet, including notes and target hypothesis.
- Expose the same workflows through domain services, MCP tools/resources, and compact web routes.
- Keep MCP responses useful for ChatGPT while avoiding internal IDs and unrelated private data.

**Non-Goals:**

- No automated recommendation engine.
- No `/flywheel` dashboard.
- No public portfolio or publishing surface.
- No graph visualization.
- No asset-library storage for code, copy, or files.
- No auth, billing, multi-user tenancy, or external services.

## Decisions

### Add a playbook domain module

Create `src/betfolio/playbooks.py` as a mixin/module for playbook creation, extraction, editing, application, and read models. `BetfolioService` remains the public facade and mixes in this behavior.

Alternative considered: put the new logic in `reporting.py` because playbooks are currently listed there. Rejected because extraction and application are write workflows, not read models, and Wave 3 will likely add more playbook behavior.

### Store source links explicitly

Extend SQLite with source fields or link tables that can associate a playbook with a source bet, source hypothesis, and optional source exposure/signal. Application notes get their own table keyed by bet/playbook/hypothesis.

Alternative considered: store source context as JSON only. Rejected because later filters and recommendation nudges need reliable joins by bet, hypothesis, evidence type, and taxonomy tags.

### Keep seeded defaults read-only unless copied

Seeded playbooks remain available as defaults. User-created playbooks are editable. If a default needs customization, the implementation can create a user playbook derived from it instead of mutating the seed.

Alternative considered: make seeded defaults directly editable. Rejected because idempotent bootstrapping and future default updates become harder to reason about.

### Use shared taxonomy helpers

Playbook audience/channel tags should use existing taxonomy helpers and `playbook_tags`. Extracting from a bet should default to active hypothesis tags, with optional replacements.

Alternative considered: keep legacy JSON tag columns as the canonical source. Rejected because Wave 2 established normalized taxonomy tags as the cross-bet vocabulary.

### MCP and web call the same services

Add an MCP `extract_win` tool, keep `betfolio://playbooks`, and include playbook/application context in `betfolio://bets/{slug}` where relevant. Web routes should call the same domain methods for extraction, editing, and application.

Alternative considered: implement extraction directly in route handlers. Rejected because MCP is the low-friction logging surface and must share validation with web.

## Risks / Trade-offs

- Source evidence deleted or missing later → keep source links nullable and render missing source context gracefully.
- Playbooks become too free-form to reuse → require name and at least one concrete step, plus preserve tags and source notes.
- Schema grows before dashboard exists → keep the model narrow: playbooks, source links, application notes only.
- MCP responses expose too much history → return user-visible slugs, names, summaries, tags, and source references; omit internal join IDs.
- UI scope creep → use compact list/detail sections and simple forms, not a full dashboard.

## Migration Plan

1. Add idempotent SQLite migration for editable playbook metadata, source links, and playbook applications.
2. Backfill existing seeded playbooks so default rows remain available and have taxonomy tags.
3. Keep legacy playbook JSON tag columns readable during migration, but make normalized taxonomy joins canonical for new records.
4. Rollback is manual for local SQLite: remove new playbook/application rows or restore the database backup if needed. Existing bet, hypothesis, exposure, signal, and decision data remains untouched.

## Open Questions

- Should extracted playbooks require a high-weight signal, or allow any bet with a strong founder-written rationale? Initial proposal: allow any bet, but require extraction notes when no high-weight signal exists.
- Should applying a playbook mutate the bet's next marketing action? Initial proposal: no; record an application note and let the user update evidence/action fields separately.
