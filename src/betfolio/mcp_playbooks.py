from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from betfolio.domain import BetfolioService
from betfolio.mcp_auth import MCP_WRITE_ANNOTATIONS, MCP_WRITE_META
from betfolio.mcp_guidance import ToolResult


def register_playbook_tools(
    mcp: FastMCP,
    service: BetfolioService,
    tool_result: ToolResult,
) -> None:
    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def create_playbook(
        name: str,
        steps: list[str],
        summary: str = "",
        audience_tags: list[str] | None = None,
        channel_tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a reusable playbook."""
        return tool_result(
            lambda: service.create_playbook(
                name=name,
                summary=summary,
                steps=steps,
                audience_tags=audience_tags,
                channel_tags=channel_tags,
            ),
            "Playbook created.",
            "Apply this playbook to a matching active bet when tags or evidence line up.",
        )

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def extract_win(
        slug: str,
        name: str,
        steps: list[str],
        rationale: str,
        summary: str = "",
        source_exposure_id: int | None = None,
        source_signal_id: int | None = None,
        audience_tags: list[str] | None = None,
        channel_tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Extract a reusable playbook from a bet win."""
        return tool_result(
            lambda: service.extract_win(
                slug=slug,
                name=name,
                steps=steps,
                rationale=rationale,
                summary=summary,
                source_exposure_id=source_exposure_id,
                source_signal_id=source_signal_id,
                audience_tags=audience_tags,
                channel_tags=channel_tags,
            ),
            "Win extracted.",
            "Apply this playbook to a similar active bet before making a new plan.",
        )

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def apply_playbook(slug: str, playbook_slug: str, notes: str) -> dict[str, Any]:
        """Record playbook application notes for a bet."""
        return tool_result(
            lambda: service.apply_playbook(slug=slug, playbook_slug=playbook_slug, notes=notes),
            "Playbook applied.",
            "Turn the applied playbook into the bet's next marketing action.",
        )
