from __future__ import annotations

import json

import pytest
from fastmcp import Client


@pytest.mark.asyncio
async def test_mcp_lists_tools_resources_and_prompts(mcp_server):
    async with Client(mcp_server) as client:
        tools = await client.list_tools()
        prompts = await client.list_prompts()
        resources = await client.list_resources()
        templates = await client.list_resource_templates()

    assert {tool.name for tool in tools} >= {"create_bet", "log_exposure", "advance_stage"}
    assert {prompt.name for prompt in prompts} >= {"weekly_retro", "launch_plan", "pricing_review"}
    assert {str(resource.uri) for resource in resources} >= {
        "betfolio://today",
        "betfolio://bets",
        "betfolio://playbooks",
    }
    assert {str(template.uriTemplate) for template in templates} >= {"betfolio://bets/{slug}"}


@pytest.mark.asyncio
async def test_mcp_tools_return_structured_success_and_validation_error(mcp_server):
    async with Client(mcp_server) as client:
        created = await client.call_tool("create_bet", {"name": "MCP Bet"})
        blocked = await client.call_tool(
            "advance_stage",
            {"slug": "mcp-bet", "stage": "tiny-build"},
        )

    assert created.data["ok"] is True
    assert created.data["data"]["slug"] == "mcp-bet"
    assert blocked.data["ok"] is False
    assert "price_hypothesis" in blocked.data["missing"]


@pytest.mark.asyncio
async def test_mcp_today_resource_includes_prioritized_context(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Needs Marketing"})
        resource = await client.read_resource("betfolio://today")

    payload = json.loads(resource[0].text)
    assert payload["items"][0]["bet"]["slug"] == "needs-marketing"
    assert payload["items"][0]["next_action"] == "Define the next marketing action"


@pytest.mark.asyncio
async def test_mcp_prompt_text_guides_weekly_retro(mcp_server):
    async with Client(mcp_server) as client:
        prompt = await client.get_prompt("weekly_retro")

    text = prompt.messages[0].content.text
    assert "neglected marketing" in text
