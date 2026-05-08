from __future__ import annotations

import json

import pytest
from fastmcp import Client

from betfolio.app import _tool_result
from betfolio.mcp_auth import mcp_scope_context


@pytest.mark.asyncio
async def test_mcp_lists_tools_resources_and_prompts(mcp_server):
    async with Client(mcp_server) as client:
        tools = await client.list_tools()
        prompts = await client.list_prompts()
        resources = await client.list_resources()
        templates = await client.list_resource_templates()

    assert {tool.name for tool in tools} >= {
        "create_bet",
        "log_exposure",
        "advance_stage",
        "set_hypothesis_tags",
        "extract_win",
        "apply_playbook",
        "create_asset",
        "edit_asset",
        "archive_asset",
        "log_build_session",
        "dismiss_recommendation_nudge",
        "apply_recommendation_nudge",
    }
    assert {prompt.name for prompt in prompts} >= {"weekly_retro", "launch_plan", "pricing_review"}
    assert {str(resource.uri) for resource in resources} >= {
        "betfolio://today",
        "betfolio://bets",
        "betfolio://playbooks",
        "betfolio://assets",
        "betfolio://tags",
        "betfolio://flywheel",
        "betfolio://recommendations",
    }
    assert {str(template.uriTemplate) for template in templates} >= {
        "betfolio://bets/{slug}",
        "betfolio://assets/{slug}",
    }


@pytest.mark.asyncio
async def test_mcp_tools_return_structured_success_and_validation_error(mcp_server):
    async with Client(mcp_server) as client:
        created = await client.call_tool("create_bet", {"name": "MCP Bet"})
        blocked = await client.call_tool(
            "advance_stage",
            {"slug": "mcp-bet", "stage": "tiny-build"},
        )

    assert created.data["ok"] is True
    assert created.data["data"]["bet"]["slug"] == "mcp-bet"
    assert created.data["data"]["active_hypothesis"]["version"] == 1
    assert blocked.data["ok"] is False
    assert "price_hypothesis" in blocked.data["missing"]


def test_mcp_write_tool_result_requires_write_scope_when_oauth_scopes_are_present():
    with mcp_scope_context(("betfolio.read",)):
        blocked = _tool_result(lambda: {"created": True}, "Created.")
    with mcp_scope_context(("betfolio.read", "betfolio.write")):
        allowed = _tool_result(lambda: {"created": True}, "Created.")

    assert blocked["ok"] is False
    assert blocked["missing"] == ["betfolio.write"]
    assert allowed["ok"] is True


@pytest.mark.asyncio
async def test_mcp_pivot_tool_and_resource_include_hypotheses(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Pivot MCP"})
        pivot = await client.call_tool(
            "pivot_bet",
            {
                "slug": "pivot-mcp",
                "pivot_reason": "Narrowing the ICP",
                "outcome": "First ICP was too broad",
                "fields": {"audience": "micro SaaS founders"},
            },
        )
        resource = await client.read_resource("betfolio://bets/pivot-mcp")

    payload = json.loads(resource[0].text)
    assert pivot.data["ok"] is True
    assert pivot.data["data"]["active_hypothesis"]["version"] == 2
    assert payload["active_hypothesis"]["version"] == 2
    assert len(payload["hypotheses"]) == 2


@pytest.mark.asyncio
async def test_mcp_pivot_validation_error(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Bad Pivot"})
        result = await client.call_tool(
            "pivot_bet",
            {"slug": "bad-pivot", "pivot_reason": "", "fields": {"audience": "founders"}},
        )

    assert result.data["ok"] is False
    assert "pivot_reason" in result.data["missing"]


@pytest.mark.asyncio
async def test_mcp_today_resource_includes_prioritized_context(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Needs Marketing"})
        resource = await client.read_resource("betfolio://today")

    payload = json.loads(resource[0].text)
    assert payload["items"][0]["bet"]["slug"] == "needs-marketing"
    assert payload["items"][0]["next_action"] == "Define the next marketing action"


@pytest.mark.asyncio
async def test_mcp_logs_build_session_and_resources_include_ratio(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Build MCP"})
        logged = await client.call_tool(
            "log_build_session",
            {"slug": "build-mcp", "minutes": 180, "summary": "Built onboarding"},
        )
        invalid = await client.call_tool(
            "log_build_session",
            {"slug": "build-mcp", "minutes": 0, "summary": ""},
        )
        today = await client.read_resource("betfolio://today")
        bet_resource = await client.read_resource("betfolio://bets/build-mcp")

    today_payload = json.loads(today[0].text)
    bet_payload = json.loads(bet_resource[0].text)
    assert logged.data["ok"] is True
    assert logged.data["data"]["build_session"]["minutes"] == 180
    assert logged.data["data"]["build_marketing_ratio"]["status"] == "warning"
    assert invalid.data["ok"] is False
    assert "minutes" in invalid.data["missing"]
    assert today_payload["items"][0]["build_marketing_ratio"]["status"] == "warning"
    assert bet_payload["build_marketing_ratio"]["recent_build_minutes"] == 180
    assert bet_payload["build_sessions"][0]["summary"] == "Built onboarding"


@pytest.mark.asyncio
async def test_mcp_resources_include_money_signal_clocks_and_preserve_pivot(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "MCP Paid Clock"})
        await client.call_tool(
            "record_signal",
            {"slug": "mcp-paid-clock", "kind": "revenue", "value": "$19", "source": "Stripe"},
        )
        await client.call_tool("create_bet", {"name": "MCP Pivot Clock"})
        await client.call_tool(
            "record_signal",
            {"slug": "mcp-pivot-clock", "kind": "preorder", "value": "$49"},
        )
        await client.call_tool(
            "pivot_bet",
            {
                "slug": "mcp-pivot-clock",
                "pivot_reason": "New buyer",
                "fields": {"audience": "operators"},
            },
        )
        today = await client.read_resource("betfolio://today")
        paid_resource = await client.read_resource("betfolio://bets/mcp-paid-clock")
        pivot_resource = await client.read_resource("betfolio://bets/mcp-pivot-clock")

    today_payload = json.loads(today[0].text)
    paid_payload = json.loads(paid_resource[0].text)
    pivot_payload = json.loads(pivot_resource[0].text)
    today_paid = next(
        item for item in today_payload["items"] if item["bet"]["slug"] == "mcp-paid-clock"
    )

    assert today_paid["money_signal_clock"]["status"] == "fresh"
    assert paid_payload["money_signal_clock"]["last_money_signal_summary"] == (
        "revenue $19 from Stripe"
    )
    assert pivot_payload["money_signal_clock"]["status"] == "missing"
    assert not _contains_key(paid_payload["money_signal_clock"], "id")
    assert not _contains_key(pivot_payload["money_signal_clock"], "id")


@pytest.mark.asyncio
async def test_mcp_tags_resource_and_hypothesis_tool(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Tagged MCP"})
        result = await client.call_tool(
            "set_hypothesis_tags",
            {
                "slug": "tagged-mcp",
                "audience_tags": ["Solo Founders"],
                "channel_tags": ["SEO"],
            },
        )
        resource = await client.read_resource("betfolio://tags")
        bet_resource = await client.read_resource("betfolio://bets/tagged-mcp")

    taxonomy = json.loads(resource[0].text)
    bet_payload = json.loads(bet_resource[0].text)
    assert result.data["ok"] is True
    assert {tag["slug"] for tag in result.data["data"]["tags"]} == {"solo-founders", "seo"}
    assert any(tag["slug"] == "solo-founders" for tag in taxonomy["tags"]["audience"])
    assert "id" not in bet_payload["active_hypothesis"]["tags"][0]


@pytest.mark.asyncio
async def test_mcp_tag_validation_and_tagged_ledger_tools(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Tagged Ledger MCP"})
        invalid = await client.call_tool("create_tag", {"kind": "topic", "name": "bad"})
        exposure = await client.call_tool(
            "log_exposure",
            {
                "slug": "tagged-ledger-mcp",
                "channel": "reddit",
                "audience_tags": ["Indie Hackers"],
                "channel_tags": ["Reddit"],
            },
        )
        signal = await client.call_tool(
            "record_signal",
            {
                "slug": "tagged-ledger-mcp",
                "kind": "signup",
                "audience_tags": ["Indie Hackers"],
                "channel_tags": ["Reddit"],
            },
        )

    assert invalid.data["ok"] is False
    assert "tag_kind" in invalid.data["missing"]
    assert {tag["slug"] for tag in exposure.data["data"]["exposure"]["tags"]} == {
        "indie-hackers",
        "reddit",
    }
    assert {tag["slug"] for tag in signal.data["data"]["signal"]["tags"]} == {
        "indie-hackers",
        "reddit",
    }


@pytest.mark.asyncio
async def test_mcp_asset_tools_resources_and_privacy(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Asset MCP"})
        exposure = await client.call_tool(
            "log_exposure",
            {
                "slug": "asset-mcp",
                "channel": "reddit",
                "reference": "private ref",
                "notes": "private notes",
            },
        )
        created = await client.call_tool(
            "create_asset",
            {
                "kind": "copy",
                "name": "Reddit Reply",
                "summary": "Reply pattern that got signal.",
                "content": "Tiny direct reply.",
                "audience_tags": ["solo founders"],
                "channel_tags": ["reddit"],
                "source_links": [
                    {
                        "target_type": "exposure",
                        "target_id": exposure.data["data"]["exposure"]["id"],
                    }
                ],
            },
        )
        invalid = await client.call_tool(
            "create_asset",
            {"kind": "bad", "name": "", "summary": "", "content": ""},
        )
        list_resource = await client.read_resource("betfolio://assets")
        detail_resource = await client.read_resource("betfolio://assets/reddit-reply")
        archived = await client.call_tool("archive_asset", {"asset_slug": "reddit-reply"})

    list_payload = json.loads(list_resource[0].text)
    detail_payload = json.loads(detail_resource[0].text)
    list_asset = list_payload["assets"][0]

    assert created.data["ok"] is True
    assert created.data["data"]["slug"] == "reddit-reply"
    assert invalid.data["ok"] is False
    assert "kind" in invalid.data["missing"]
    assert list_asset["slug"] == "reddit-reply"
    assert "content" not in list_asset
    assert "private notes" not in json.dumps(list_payload)
    assert "private ref" not in json.dumps(list_payload)
    assert detail_payload["content"] == "Tiny direct reply."
    assert not _contains_key(detail_payload, "id")
    assert archived.data["data"]["status"] == "archived"


@pytest.mark.asyncio
async def test_mcp_prompt_text_guides_weekly_retro(mcp_server):
    async with Client(mcp_server) as client:
        prompt = await client.get_prompt("weekly_retro")

    text = prompt.messages[0].content.text
    assert "neglected marketing" in text


@pytest.mark.asyncio
async def test_mcp_extracts_and_applies_playbook(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "MCP Win"})
        await client.call_tool(
            "set_hypothesis_tags",
            {"slug": "mcp-win", "audience_tags": ["Founders"], "channel_tags": ["SEO"]},
        )
        extracted = await client.call_tool(
            "extract_win",
            {
                "slug": "mcp-win",
                "name": "MCP SEO Win",
                "steps": ["Publish utility", "Ask for payment"],
                "rationale": "Paid interest came from search",
            },
        )
        applied = await client.call_tool(
            "apply_playbook",
            {
                "slug": "mcp-win",
                "playbook_slug": "mcp-seo-win",
                "notes": "Reuse on next landing page",
            },
        )
        playbooks = await client.read_resource("betfolio://playbooks")
        bet_resource = await client.read_resource("betfolio://bets/mcp-win")

    playbook_payload = json.loads(playbooks[0].text)
    bet_payload = json.loads(bet_resource[0].text)
    assert extracted.data["ok"] is True
    assert applied.data["ok"] is True
    assert extracted.data["data"]["playbook"]["source"]["bet"]["slug"] == "mcp-win"
    assert "id" not in extracted.data["data"]["playbook"]
    assert any(playbook["slug"] == "mcp-seo-win" for playbook in playbook_payload["playbooks"])
    assert bet_payload["playbook_applications"][0]["notes"] == "Reuse on next landing page"


@pytest.mark.asyncio
async def test_mcp_playbook_validation_error(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Bad Playbook MCP"})
        result = await client.call_tool(
            "extract_win",
            {
                "slug": "bad-playbook-mcp",
                "name": "",
                "steps": [],
                "rationale": "",
            },
        )

    assert result.data["ok"] is False
    assert "rationale" in result.data["missing"]


@pytest.mark.asyncio
async def test_mcp_flywheel_resource_summarizes_learning_without_internal_ids(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Flywheel MCP"})
        await client.call_tool(
            "update_bet",
            {
                "slug": "flywheel-mcp",
                "fields": {
                    "audience": "solo founders",
                    "pain": "launching quietly",
                    "price_hypothesis": "$19/mo",
                    "primary_channel": "seo",
                    "next_marketing_action": "Publish utility",
                },
            },
        )
        await client.call_tool(
            "set_hypothesis_tags",
            {"slug": "flywheel-mcp", "audience_tags": ["Solo Founders"], "channel_tags": ["SEO"]},
        )
        await client.call_tool(
            "record_signal",
            {"slug": "flywheel-mcp", "kind": "revenue", "value": "$19", "channel_tags": ["SEO"]},
        )
        await client.call_tool(
            "extract_win",
            {
                "slug": "flywheel-mcp",
                "name": "MCP Flywheel Win",
                "steps": ["Publish utility", "Ask for payment"],
                "rationale": "Paid search intent",
            },
        )
        await client.call_tool(
            "apply_playbook",
            {
                "slug": "flywheel-mcp",
                "playbook_slug": "mcp-flywheel-win",
                "notes": "Reuse search page",
            },
        )
        await client.call_tool(
            "pivot_bet",
            {
                "slug": "flywheel-mcp",
                "pivot_reason": "Narrower buyer",
                "fields": {"audience": "micro SaaS founders"},
            },
        )
        resource = await client.read_resource("betfolio://flywheel")

    payload = json.loads(resource[0].text)
    assert payload["strong_signals"][0]["kind"] == "revenue"
    assert payload["failed_hypotheses"][0]["pivot_reason"] == "Narrower buyer"
    assert any(playbook["slug"] == "mcp-flywheel-win" for playbook in payload["reusable_playbooks"])
    assert payload["applications"][0]["notes"] == "Reuse search page"
    assert not _contains_key(payload, "id")


@pytest.mark.asyncio
async def test_mcp_recommendations_resource_today_and_actions(mcp_server):
    async with Client(mcp_server) as client:
        await _seed_mcp_recommendation_fixture(client)
        recommendations_resource = await client.read_resource("betfolio://recommendations")
        today_resource = await client.read_resource("betfolio://today")

        recommendations_payload = json.loads(recommendations_resource[0].text)
        today_payload = json.loads(today_resource[0].text)
        launch_nudges = [
            nudge
            for nudge in recommendations_payload["recommendations"]
            if nudge["target"]["bet"]["slug"] == "mcp-launch-bet"
        ]
        playbook = next(nudge for nudge in launch_nudges if nudge["type"] == "playbook")
        warning = next(nudge for nudge in launch_nudges if nudge["type"] == "warning")
        dismissed = await client.call_tool(
            "dismiss_recommendation_nudge",
            {"nudge_key": warning["key"], "reason": "Not now"},
        )
        applied = await client.call_tool(
            "apply_recommendation_nudge",
            {"nudge_key": playbook["key"], "notes": "Use the proven search loop"},
        )
        invalid = await client.call_tool(
            "apply_recommendation_nudge",
            {"nudge_key": warning["key"], "notes": "Try warning"},
        )
        after = await client.read_resource("betfolio://recommendations")

    after_payload = json.loads(after[0].text)
    assert playbook["source"]["signal"]["weight"] == "high"
    assert today_payload["items"][0]["recommendations"]
    assert dismissed.data["ok"] is True
    assert applied.data["ok"] is True
    assert invalid.data["ok"] is False
    assert "nudge" in invalid.data["missing"]
    assert playbook["key"] not in {nudge["key"] for nudge in after_payload["recommendations"]}
    assert warning["key"] not in {nudge["key"] for nudge in after_payload["recommendations"]}
    assert not _contains_key(recommendations_payload["recommendations"], "id")


async def _seed_mcp_recommendation_fixture(client: Client) -> None:
    await client.call_tool("create_bet", {"name": "MCP SEO Win"})
    await client.call_tool(
        "update_bet",
        {
            "slug": "mcp-seo-win",
            "fields": {
                "audience": "solo founders",
                "pain": "launching quietly",
                "price_hypothesis": "$19/mo",
                "primary_channel": "seo",
                "next_marketing_action": "Publish utility",
                "audience_tags": ["Solo Founders"],
                "channel_tags": ["SEO"],
            },
        },
    )
    signal = await client.call_tool(
        "record_signal",
        {"slug": "mcp-seo-win", "kind": "revenue", "value": "$19", "channel_tags": ["SEO"]},
    )
    await client.call_tool(
        "extract_win",
        {
            "slug": "mcp-seo-win",
            "name": "MCP SEO Loop",
            "steps": ["Publish utility", "Ask for payment"],
            "rationale": "Paid search intent",
            "source_signal_id": signal.data["data"]["signal"]["id"],
        },
    )
    await client.call_tool(
        "pivot_bet",
        {
            "slug": "mcp-seo-win",
            "pivot_reason": "Narrower buyer",
            "outcome": "Solo founders liked it but did not pay",
            "fields": {"audience": "micro SaaS founders"},
        },
    )
    await client.call_tool("create_bet", {"name": "MCP Launch Bet"})
    await client.call_tool(
        "update_bet",
        {
            "slug": "mcp-launch-bet",
            "fields": {
                "audience": "solo founders",
                "pain": "manual launches",
                "price_hypothesis": "$29/mo",
                "primary_channel": "seo",
                "next_marketing_action": "Publish launch page",
                "audience_tags": ["Solo Founders"],
                "channel_tags": ["SEO"],
            },
        },
    )


def _contains_key(value, key: str) -> bool:
    if isinstance(value, dict):
        return key in value or any(_contains_key(item, key) for item in value.values())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False
