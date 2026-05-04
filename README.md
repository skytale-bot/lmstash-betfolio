# Betfolio

MCP-native Small Bets OS for keeping portfolio apps tied to distribution, evidence, and decisions.

## Run Locally

```bash
uv sync --extra dev
uv run betfolio
```

The web UI runs at `http://127.0.0.1:8000`.

## ChatGPT MCP Setup

ChatGPT needs a public HTTPS URL for the MCP endpoint during connector setup.

1. Start Betfolio locally.
2. Expose the local server with a tunnel such as ngrok or Cloudflare Tunnel.
3. In ChatGPT developer mode, create a connector with the public URL ending in `/mcp`.

Example connector URL:

```text
https://example-tunnel.ngrok.app/mcp
```

## Useful Commands

```bash
uv run pytest
uv run ruff check .
```
