## Why

Betfolio needs a foundation that makes distribution work easier than private polishing. The app should be MCP-native from the start so ChatGPT can handle fast daily logging while the web UI stays focused on high-level portfolio triage.

## What Changes

- Introduce the core Small Bets data model for apps/bets, hypotheses, stages, exposure logs, signals, and decisions.
- Add strict stage gates that require audience, pain, price, channel, and exposure evidence before a bet can move into build-focused stages.
- Expose Betfolio through a FastMCP server as a ChatGPT-compatible MCP app with tools, resources, and prompts for daily operation.
- Add a basic but polished web UI for `/today`, portfolio board, and bet detail workflows.
- Seed default playbooks so a fresh workspace has practical distribution patterns immediately.
- Defer public portfolio, SEO pages, graph view, and advanced recommendation logic to later changes.

## Capabilities

### New Capabilities

- `bet-ledger`: Track bets, hypotheses, stage gates, exposure activity, weighted signals, and final decisions.
- `mcp-chatgpt-app`: Provide a FastMCP-based MCP surface for ChatGPT to read status and update Betfolio through tools, resources, and prompts.
- `web-command-center`: Provide the basic web UI for today triage, portfolio scanning, and bet detail updates.

### Modified Capabilities

None.

## Impact

- Adds the initial backend/domain model, persistence layer, and validation rules for Betfolio.
- Adds a FastMCP server with an HTTPS-ready `/mcp` endpoint for ChatGPT connector setup.
- Adds a lightweight web application with routes for daily triage, portfolio board, and bet detail.
- Introduces project dependencies for FastMCP, web serving, persistence, and frontend rendering.
- Establishes the MVP boundary for later flywheel, public portfolio, and SEO features.
