## Context

Betfolio already exposes the portfolio through MCP resources such as `betfolio://bets`, `betfolio://today`, `betfolio://assets`, and `betfolio://recommendations`. It also exposes mutating tools for creating bets, logging evidence, applying playbooks, and managing assets.

The gap is tool selection. ChatGPT's Apps SDK flow advertises tools with input/output contracts, then calls those tools for user intent. Current OpenAI guidance also recommends data-first search/fetch tools for model-visible data retrieval. When read workflows exist only as resources, natural requests such as "list my bets" can fail or require the user to know resource URIs.

No persistence change is needed. The implementation should wrap existing domain read models and keep resources in place for compatibility.

## Goals / Non-Goals

**Goals:**

- Add explicit read-only MCP tools for the common portfolio read workflows.
- Reuse existing domain read models so web routes, resources, and tools stay consistent.
- Add tool annotations so ChatGPT can distinguish read-only fetch/list tools from write tools.
- Keep tool names action-oriented and collision-free: `list_*`, `get_*`, and `search_*` for reads; existing write verbs remain unchanged.
- Keep read-tool output bounded and free of raw internal IDs, join metadata, secrets, unrelated rows, and public-profile-only data.

**Non-Goals:**

- No new database tables, migrations, external dependencies, or connector auth changes.
- No ChatGPT component UI or render tools.
- No social publishing, public portfolio expansion, billing, graph database, or multi-user scope changes.
- No removal of existing MCP resources or write tools.

## Decisions

1. Add a grouped read-tool registration module.

   Create a small `mcp_read_tools.py` or equivalent helper instead of continuing to grow `app.py`. This keeps `create_mcp_server` readable and leaves the resource definitions intact. Alternative considered: add all read tools inline in `app.py`; rejected because the file already owns app setup, routes, resources, prompts, and write tool registration.

2. Mirror resources with tools where the user intent is natural language.

   Add `list_bets`, `get_bet`, `get_today_queue`, `list_tags`, `list_recommendations`, `get_flywheel`, `list_playbooks`, `list_assets`, and `get_asset`. This is intentionally redundant with resources because the surfaces serve different discovery paths: resources keep URI compatibility, tools make ChatGPT intent mapping reliable.

3. Keep read tools side-effect free and annotated.

   Introduce read metadata with OAuth `betfolio.read` plus `readOnlyHint: true`, `destructiveHint: false`, and `openWorldHint: false`. Existing write metadata should be updated to set `readOnlyHint: false`, `destructiveHint: false` by default, and `openWorldHint: false` unless a future tool publishes externally.

4. Sanitize read-tool output separately from raw service rows.

   Some service methods return database-backed rows with internal `id` fields for server-side use. Read tools should return bounded payloads using public-safe serializers or existing resource-safe models. Tests should assert no nested `id` keys in read-tool outputs unless a user-visible stable key is required, such as recommendation `key`, bet `slug`, or asset `slug`.

5. Add lightweight filters only where existing models support them safely.

   `list_bets` can accept optional `status`, `stage`, `tag`, and `limit`. Asset/playbook/flywheel tools can accept existing filter fields if they already map to current read models. Avoid broad free-form SQL search in this change.

## Risks / Trade-offs

- [Risk] Tool/resource duplication can drift. -> Mitigation: tools call the same service methods and tests compare representative fields with resource payloads.
- [Risk] Overexposing raw service rows leaks internal identifiers. -> Mitigation: add serializer helpers and privacy tests for every new read tool.
- [Risk] Too many tools may confuse model selection. -> Mitigation: use strict verb prefixes, concise descriptions, and keep Tier 1 tools focused on high-frequency reads.
- [Risk] Tool annotations may depend on FastMCP metadata shape. -> Mitigation: inspect tool descriptors in tests and keep metadata centralized in `mcp_auth.py`.

## Migration Plan

1. Add read metadata constants and read-tool wrappers.
2. Register read tools alongside existing resources and write tools.
3. Add tests for discovery, calls, annotation metadata, filtering, and privacy.
4. Update README ChatGPT/MCP documentation with the new tool list.
5. Rollback is removing the new registration module and tests; no persisted data migration is involved.

## Open Questions

- Should build-log read tools be included in this first pass, or deferred until write build-log tools are added?
- Should `search_portfolio` be included immediately, or added after the deterministic list/get tools prove reliable in ChatGPT?
