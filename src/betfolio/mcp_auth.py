from __future__ import annotations

MCP_READ_META = {"securitySchemes": [{"type": "oauth2", "scopes": ["betfolio.read"]}]}
MCP_WRITE_META = {
    "securitySchemes": [{"type": "oauth2", "scopes": ["betfolio.read", "betfolio.write"]}]
}
