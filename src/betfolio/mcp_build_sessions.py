from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from betfolio.domain import BetfolioService
from betfolio.mcp_auth import MCP_WRITE_ANNOTATIONS, MCP_WRITE_META
from betfolio.mcp_guidance import ToolResult


def register_build_session_tools(
    mcp: FastMCP,
    service: BetfolioService,
    tool_result: ToolResult,
) -> None:
    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def log_build_session(
        slug: str,
        minutes: int,
        summary: str,
        notes: str = "",
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        """Log build effort for a bet."""
        return tool_result(
            lambda: service.log_build_session(
                slug=slug,
                minutes=minutes,
                summary=summary,
                notes=notes,
                occurred_at=occurred_at,
            ),
            "Build session logged.",
            "Log distribution exposure before adding more build time.",
        )
