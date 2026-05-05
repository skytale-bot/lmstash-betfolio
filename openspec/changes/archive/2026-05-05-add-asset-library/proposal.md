## Why

Betfolio already captures hypotheses, tags, signals, playbooks, build logs, and recommendations, but reusable artifacts still live outside the system. The next compounding gap is a lightweight asset library that turns useful code, copy, pricing, launch, and template material into reusable portfolio memory.

## What Changes

- Add a first-class asset library for reusable assets such as code components, copy snippets, pricing models, launch posts, templates, and research notes.
- Let assets link back to source bets, hypotheses, playbooks, exposures, signals, decisions, and build logs when that source context is useful.
- Let assets carry audience/channel taxonomy tags so they can be rediscovered by market context.
- Add web workflows to create, edit, list, filter, and inspect assets from `/assets`, bet detail, and flywheel context.
- Add MCP resources and tools so ChatGPT can create assets, find reusable assets, and include asset context in bet/flywheel triage.
- Keep the library text/link based for now. No binary uploads, repository indexing, graph view, social posting, auth, billing, or public publishing changes.

## Capabilities

### New Capabilities

- `asset-library`: Stores reusable portfolio assets with kind, content, source links, taxonomy tags, and bounded read models for reuse.

### Modified Capabilities

- `web-command-center`: Adds private web workflows and navigation for asset listing, filtering, creation, editing, and bet-level asset context.
- `mcp-chatgpt-app`: Adds MCP asset resources and tools, plus asset summaries in relevant bet and flywheel context.
- `flywheel-dashboard`: Adds asset reuse context to the compounding dashboard without turning it into generic file management.

## Impact

- SQLite schema gains asset tables and source/link tables.
- Shared domain services gain asset creation, editing, linking, tagging, filtering, and read models.
- FastMCP gains asset resources/tools and enriches existing bounded context.
- Web routes/templates gain `/assets`, asset forms, and asset sections on relevant private pages.
- Tests cover domain behavior, MCP resources/tools, web workflows, privacy boundaries, and regression gates.
- README and roadmap docs document the asset library workflow.
