## Context

Betfolio now has a public profile and visibility states, including `build-log`, but the public page does not yet have public entries to show. Private exposure, signal, and decision events contain operational details that should not leak automatically. This wave should add a deliberate publishing layer: public build-log entries are separate records that can be created from private events, edited, published, unpublished, and rendered publicly.

The current architecture is local-first SQLite, shared domain services, FastMCP-mounted Starlette routes, Jinja templates, and plain CSS. Route and service files are already split by feature, so this wave should continue that pattern with a small build-log service and web route module.

## Goals / Non-Goals

**Goals:**

- Store public build-log entries linked to bets and active hypotheses.
- Optionally link entries to source exposure, signal, or decision events for traceability.
- Generate a safe initial public title/body from source event type without copying raw private notes by default.
- Support draft, published, and unpublished states.
- Show build-log entries on bet detail for private management.
- Render published entries on `/u/{handle}` for bets with `build-log` or `public` visibility.
- Preserve existing public-profile privacy redaction.

**Non-Goals:**

- No automatic posting to social networks, blogs, RSS, or webhooks.
- No AI-generated copy.
- No custom domains, auth, teams, or approval workflows.
- No public analytics or SEO sitemap work.
- No MCP surface unless implementation remains small enough after web/domain work.

## Decisions

1. **Persist build-log entries as their own table.**

   Rationale: published copy is a public artifact, not a private ledger row. A separate `build_log_entries` table makes publish state, title, body, source references, and redaction explicit.

   Alternative considered: add `public` columns directly to exposures, signals, and decisions. Rejected because each source type would need different columns and privacy rules.

2. **Use explicit source type and source id fields.**

   Rationale: one table can reference exposure, signal, or decision events without nullable foreign keys for every source type. Validation in the service will confirm the source belongs to the target bet and active hypothesis where applicable.

   Alternative considered: one nullable column per source table. Rejected as heavier schema for this first local-first implementation.

3. **Default created entries to draft unless explicitly published.**

   Rationale: build-in-public content should be deliberate. One-click publish may create a published entry, but manual creation should not accidentally expose work.

   Alternative considered: publish immediately for every source conversion. Rejected because source events may need title/body edits first.

4. **Copy only safe summaries from source events.**

   Rationale: private notes, raw references, next actions, and pivot history stay private. Source conversion should create a neutral public body such as channel/kind/decision type and count/value when appropriate.

   Alternative considered: copy notes verbatim. Rejected because notes are currently private operational data.

5. **Render build logs inside the existing public profile read model.**

   Rationale: `/u/{handle}` is the public boundary. Adding published entries to that read model keeps visibility filtering and redaction centralized.

   Alternative considered: create a separate public build-log route first. Rejected because the wave goal is to enrich public profile cards, not add a new public IA layer.

## Risks / Trade-offs

- Public entries may still contain user-written private text -> require explicit title/body inputs, avoid copying private notes by default, and add redaction tests for source notes/references.
- Source validation can get complex across event types -> support only exposure, signal, and decision sources in this wave, with clear validation errors.
- Build-log cards may make public profile noisy -> keep entries bounded per bet and newest-first.
- MCP scope creep -> defer MCP unless web/domain implementation is small after core work.
- Legacy public profiles with `build-log` visibility have no entries -> public profile should render the bet normally and show an empty build-log state only where useful.

## Migration Plan

- Add `build_log_entries` with bet, hypothesis, source type/id, title, body, status, timestamps, and published timestamp.
- Backfill nothing; existing work remains private until explicitly published.
- Public profile reads include only entries with `published` status and source bet visibility of `build-log` or `public`.
- Rollback can ignore the table; existing bet/profile behavior remains intact.

## Open Questions

- Whether MCP tools for build-log publishing belong in this wave. Default answer: defer unless implementation remains small and tests stay focused.
