## Context

Betfolio already has the core ledger, active hypothesis versions, hypothesis-scoped exposures/signals, seeded playbooks, MCP tools/resources, and a compact web command center. Audience and channel are still primarily free-text fields, while seeded playbooks keep tag-like values in JSON arrays. That blocks reliable cross-bet comparison and makes future flywheel/recommendation work depend on brittle string matching.

This change introduces a small taxonomy layer inside the existing local-first SQLite app. The domain service remains the shared boundary for MCP and web routes.

## Goals / Non-Goals

**Goals:**

- Store reusable audience and channel tags with normalized slugs and display names.
- Attach tags to active hypotheses, exposures, signals, and playbooks.
- Preserve existing free-text evidence fields for nuance and backward compatibility.
- Expose tags through MCP resources/tools so ChatGPT can use them as the low-friction logging interface.
- Display and edit tags in the existing server-rendered command center.
- Keep persistence local-first and migration-safe for existing SQLite databases.

**Non-Goals:**

- No automated recommendations, flywheel dashboard, graph visualization, public portfolio, auth, billing, publishing, external enrichment, or ML tagging.
- No separate SPA, API service, or new dependency.
- No forced migration from free-text audience/channel into required tags.

## Decisions

### Decision: Use a normalized `tags` table with typed join tables

Create a `tags` table with `slug`, `name`, and `kind` where `kind` is `audience` or `channel`. Use join tables for `hypothesis_tags`, `exposure_tags`, `signal_tags`, and `playbook_tags`.

Alternatives considered:

- Keep JSON arrays on each row. Simpler initial write, but hard to query consistently and weak for future flywheel views.
- Add comma-separated tag columns. Lowest ceremony, but duplicates parsing logic and makes uniqueness unreliable.

### Decision: Preserve free-text fields as primary narrative evidence

Tags augment `audience`, `primary_channel`, and ledger notes. Stage gates continue to require the current text fields and exposure evidence; tags do not replace those gates.

Alternatives considered:

- Make tags required for build gates. Too strict for the first local-first workflow and could slow logging.
- Derive all free-text fields from tags. Loses useful detail such as exact ICP phrasing and channel-specific next actions.

### Decision: Centralize tag normalization in `BetfolioService`

MCP tools and web routes pass plain strings or slugs to service methods. The service normalizes labels to lowercase slugs, validates tag kinds, upserts tags, attaches them, and returns structured tag objects.

Alternatives considered:

- Normalize in templates/routes. Would duplicate logic and make MCP behavior drift from the web UI.
- Add a separate repository layer. Premature for the current code size; service methods are enough.

### Decision: Keep MCP tag output bounded and user-visible

`betfolio://today`, `betfolio://bets/{slug}`, and tool responses include tag slug/name/kind only. They do not expose internal join IDs or unrelated rows. A new `betfolio://tags` resource lists the taxonomy.

Alternatives considered:

- Return all join metadata. Useful for debugging, but unnecessary private/internal detail for ChatGPT.
- Hide tags from existing resources. Would make ChatGPT less useful for daily logging.

## Risks / Trade-offs

- Existing playbook JSON tags and normalized tags may diverge -> migrate default playbook tags into `tags`/`playbook_tags` and have service output one canonical tag representation.
- Tag proliferation from typos -> normalize slugs, de-duplicate by `(kind, slug)`, and keep labels editable later if needed.
- `domain.py` file growth -> keep helper methods compact; split a dedicated taxonomy module only if implementation pushes file size too high.
- Existing databases lack join tables -> add idempotent `CREATE TABLE IF NOT EXISTS` migration and bootstrap default tags.

## Migration Plan

1. Create `tags` and join tables during bootstrap.
2. Seed tags from `DEFAULT_PLAYBOOKS` and attach them to matching playbook rows.
3. Preserve existing bet, hypothesis, exposure, signal, and playbook rows.
4. Leave existing playbook JSON columns in place during this wave for compatibility.
5. Rollback means ignoring the new tables; existing core ledger data remains usable.

## Open Questions

- Should later waves add tag rename/merge UI? Deferred until tag usage proves the need.
- Should tags eventually replace free-text `primary_channel` in gate logic? Deferred; current gates stay evidence-text based.
