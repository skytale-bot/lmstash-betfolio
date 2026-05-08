## Why

ChatGPT can discover Betfolio resources, but common requests like "list my bets" map more reliably to callable tools than to resource URIs. Betfolio needs a complete read-tool layer so daily portfolio review works through natural language without requiring users to know `betfolio://...` paths.

## What Changes

- Add read-only MCP tools for listing bets, reading a bet, reading today's queue, listing tags, listing recommendations, and reading flywheel context.
- Add discovery helpers for assets and playbooks so ChatGPT can find reusable material without guessing resource URIs.
- Add MCP tool annotations that distinguish read-only tools from mutating tools and avoid accidental confirmation friction or review ambiguity.
- Keep existing resources and write tools compatible; no existing tool names are removed or repurposed.
- Preserve privacy boundaries by returning bounded, public-safe read models instead of raw database rows or join metadata.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mcp-chatgpt-app`: Expand the ChatGPT connector contract with explicit read-only MCP tools, tool behavior annotations, and collision-free naming conventions.

## Impact

- Code: `src/betfolio/app.py`, MCP helper modules, possibly a small read-tool module for grouped registration.
- Tests: `tests/test_mcp.py` coverage for read-tool discovery, tool calls, privacy-safe payloads, and annotations.
- Docs: README ChatGPT/MCP section should list the read-tool surface and clarify when to use tools vs resources.
- External behavior: ChatGPT gains natural callable tools for read workflows while existing resource URIs and write tools continue to work.
