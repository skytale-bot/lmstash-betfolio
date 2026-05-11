from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from betfolio.domain import BetfolioService
from betfolio.mcp_auth import MCP_WRITE_ANNOTATIONS, MCP_WRITE_META
from betfolio.mcp_guidance import ToolResult


def register_asset_tools(
    mcp: FastMCP,
    service: BetfolioService,
    tool_result: ToolResult,
) -> None:
    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def create_asset(
        kind: str,
        name: str,
        summary: str = "",
        content: str = "",
        reference_url: str = "",
        audience_tags: list[str] | None = None,
        channel_tags: list[str] | None = None,
        source_links: list[dict[str, Any]] | None = None,
        source_bet_slug: str = "",
        source_playbook_slug: str = "",
    ) -> dict[str, Any]:
        """Create a reusable asset."""
        return tool_result(
            lambda: service.create_asset(
                kind=kind,
                name=name,
                summary=summary,
                content=content,
                reference_url=reference_url,
                audience_tags=audience_tags,
                channel_tags=channel_tags,
                source_links=source_links,
                source_bet_slug=source_bet_slug,
                source_playbook_slug=source_playbook_slug,
            ),
            "Asset created.",
            "Reuse this asset in the next distribution action or link it to a source bet.",
        )

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def edit_asset(
        asset_slug: str,
        kind: str,
        name: str,
        summary: str = "",
        content: str = "",
        reference_url: str = "",
        status: str = "active",
        audience_tags: list[str] | None = None,
        channel_tags: list[str] | None = None,
        source_links: list[dict[str, Any]] | None = None,
        source_bet_slug: str = "",
        source_playbook_slug: str = "",
    ) -> dict[str, Any]:
        """Edit a reusable asset."""
        return tool_result(
            lambda: service.edit_asset(
                asset_slug=asset_slug,
                kind=kind,
                name=name,
                summary=summary,
                content=content,
                reference_url=reference_url,
                status=status,
                audience_tags=audience_tags,
                channel_tags=channel_tags,
                source_links=source_links,
                source_bet_slug=source_bet_slug,
                source_playbook_slug=source_playbook_slug,
            ),
            "Asset updated.",
            "Reuse the updated asset or archive it once it stops helping active bets.",
        )

    @mcp.tool(meta=MCP_WRITE_META, annotations=MCP_WRITE_ANNOTATIONS)
    def archive_asset(asset_slug: str) -> dict[str, Any]:
        """Archive a reusable asset."""
        return tool_result(
            lambda: service.archive_asset(asset_slug),
            "Asset archived.",
            "Review active assets before reusing launch material.",
        )
