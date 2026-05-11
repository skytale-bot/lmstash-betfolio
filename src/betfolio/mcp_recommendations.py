from __future__ import annotations

import json
from typing import Any

from fastmcp import FastMCP

from betfolio.domain import BetfolioService
from betfolio.mcp_auth import MCP_READ_META, MCP_WRITE_ANNOTATIONS, MCP_WRITE_META
from betfolio.mcp_guidance import ToolResult


def register_recommendation_tools(
    mcp: FastMCP,
    service: BetfolioService,
    tool_result: ToolResult,
) -> None:
    @mcp.resource("betfolio://recommendations", meta=MCP_READ_META)
    def recommendations_resource() -> str:
        """Read reusable-learning recommendation nudges."""
        return json.dumps({"recommendations": service.recommendations()}, default=str)

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def dismiss_recommendation_nudge(nudge_key: str, reason: str = "") -> dict[str, Any]:
        """Dismiss a reusable-learning recommendation nudge."""
        return tool_result(
            lambda: service.dismiss_recommendation_nudge(nudge_key=nudge_key, reason=reason),
            "Recommendation dismissed.",
            "Review remaining recommendations before changing this bet manually.",
        )

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def apply_recommendation_nudge(nudge_key: str, notes: str) -> dict[str, Any]:
        """Apply a playbook recommendation nudge to its target bet."""
        return tool_result(
            lambda: service.apply_recommendation_nudge(nudge_key=nudge_key, notes=notes),
            "Recommendation applied.",
            "Turn the applied recommendation into a logged marketing action.",
        )
