## Context

Betfolio can already preserve market learning as hypotheses, tags, signals, playbooks, build logs, recommendations, money clocks, and build/marketing ratio warnings. The remaining portfolio memory gap is reusable material: code snippets, copy, pricing notes, launch posts, templates, and research notes that should speed up the next bet.

The current architecture is local-first, SQLite-backed, MCP-native, and server-rendered. Asset behavior should follow the same pattern as playbooks and build logs: domain service first, then MCP tools/resources and web routes reuse that service.

## Goals / Non-Goals

**Goals:**

- Store text/link-based reusable assets with kind, slug, name, summary, content, URL/reference, source context, status, and timestamps.
- Link assets to source bets, hypotheses, playbooks, exposures, signals, decisions, and build-log entries when present.
- Attach audience/channel tags to assets for reuse and filtering.
- Expose assets through bounded web and MCP read models.
- Surface asset reuse context on `/assets`, bet detail, `/flywheel`, and MCP bet/flywheel resources.

**Non-Goals:**

- Binary uploads, screenshots, file hosting, or repository indexing.
- Public asset pages or changes to `/u/{handle}`.
- Graph visualization, ML recommendations, social posting, auth, billing, or multi-user workflows.
- Automatic extraction from source files or external services.

## Decisions

### Decision: Assets Are First-Class Records, Not Playbook Fields

Create `assets` as a separate table instead of adding more fields to `playbooks`.

Rationale: playbooks describe a repeatable process. Assets are reusable material that can support many processes and can be linked to multiple source types. Keeping them separate avoids bloating playbook extraction and lets a pricing model, landing-page copy block, or code snippet stand alone.

Alternative considered: store assets as playbooks with a new kind. Rejected because playbooks require steps and applications; many assets are snippets or references, not procedures.

### Decision: Text/Link Storage Only

Store asset `content`, `summary`, and optional `reference_url` as text.

Rationale: this keeps the feature local-first, easy to test, and aligned with SQLite. The system can still reference external files or URLs without becoming an upload service.

Alternative considered: file uploads or blob storage. Deferred because it adds storage, privacy, and cleanup complexity before reuse behavior is proven.

### Decision: Generic Source Links With Validation

Use an `asset_links` table with `asset_id`, `target_type`, and `target_id`, plus validation in the domain service for allowed target types and bet boundaries where applicable.

Rationale: assets can originate from many existing tables. A generic link table avoids schema churn each time a new source type is added, while domain validation prevents dangling or cross-bet links.

Alternative considered: nullable foreign key columns for every source type on `assets`. Rejected because it makes multi-source assets awkward and grows columns for each new source.

### Decision: Reuse Existing Taxonomy Tags

Use `asset_tags` linked to the existing `tags` table.

Rationale: audience/channel tags are already how Betfolio compares bets, playbooks, exposures, signals, and recommendations. Assets should be discoverable through the same market context.

Alternative considered: free-text asset labels. Rejected because they do not support reliable cross-bet filtering or future recommendations.

### Decision: MCP Outputs Stay Bounded

Expose `betfolio://assets`, `betfolio://assets/{slug}`, and asset summaries inside bet/flywheel resources using slugs, names, kinds, summaries, tags, source summaries, and dates. Do not expose raw database ids, join metadata, or unrelated rows.

Rationale: ChatGPT should help find and create reusable material without turning MCP into a database dump.

Alternative considered: return full asset content everywhere. Rejected because detailed content is useful on direct asset reads, but too noisy and privacy-prone in triage contexts.

## Risks / Trade-offs

- [Risk] Generic links can hide invalid relationships. → Mitigation: validate target type/id in domain service and cover each target type with tests.
- [Risk] Asset library becomes a dumping ground. → Mitigation: require kind, name, and summary or content; keep `/assets` filters prominent; show source context.
- [Risk] MCP context grows too large. → Mitigation: list resources return bounded summaries; detail resource returns full content for one asset.
- [Risk] Asset extraction overlaps playbook extraction. → Mitigation: keep playbooks procedural and assets material/reference-oriented; allow links between them.
- [Risk] Future public publishing may accidentally expose private assets. → Mitigation: keep all asset routes private in this change and exclude assets from public profile read models.

## Migration Plan

1. Add `assets`, `asset_links`, and `asset_tags` tables to the bootstrap schema.
2. Add idempotent migration creation and indexes in `_migrate_schema`.
3. No backfill is required; existing portfolios start with an empty asset library.
4. Rollback is code-level: stop reading/writing asset tables. Existing asset rows remain inert in SQLite.

## Open Questions

- Should applying a playbook create suggested assets automatically later? Initial answer: no; keep asset creation explicit.
- Should assets support lifecycle states beyond `active` and `archived` later? Initial answer: maybe, but keep the first version simple.
