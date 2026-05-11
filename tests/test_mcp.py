from __future__ import annotations

import json

import pytest
from fastmcp import Client

from betfolio.app import _tool_result
from betfolio.mcp_auth import mcp_scope_context
from betfolio.mcp_guidance import validate_next_action
from betfolio.mcp_read_tools import _bet_summary


@pytest.mark.asyncio
async def test_mcp_lists_tools_resources_and_prompts(mcp_server):
    async with Client(mcp_server) as client:
        tools = await client.list_tools()
        prompts = await client.list_prompts()
        resources = await client.list_resources()
        templates = await client.list_resource_templates()

    assert {tool.name for tool in tools} >= {
        "list_bets",
        "get_bet",
        "get_today_queue",
        "list_tags",
        "list_recommendations",
        "get_flywheel",
        "list_playbooks",
        "list_assets",
        "get_asset",
        "create_bet",
        "log_exposure",
        "advance_stage",
        "set_hypothesis_tags",
        "create_playbook",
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
async def test_mcp_read_tools_return_context_and_preserve_privacy(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Read Tools MCP"})
        await client.call_tool(
            "update_bet",
            {
                "slug": "read-tools-mcp",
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
        exposure = await client.call_tool(
            "log_exposure",
            {
                "slug": "read-tools-mcp",
                "channel": "reddit",
                "reference": "private ref",
                "notes": "private notes",
            },
        )
        await client.call_tool(
            "record_signal",
            {
                "slug": "read-tools-mcp",
                "kind": "revenue",
                "value": "$19",
                "source": "Stripe",
                "notes": "private signal notes",
                "channel_tags": ["SEO"],
            },
        )
        await client.call_tool(
            "create_asset",
            {
                "kind": "copy",
                "name": "Read Tool Asset",
                "summary": "Reply copy that worked.",
                "content": "Reusable asset content.",
                "source_links": [
                    {
                        "target_type": "exposure",
                        "target_id": exposure.data["data"]["exposure"]["id"],
                    }
                ],
            },
        )
        await client.call_tool(
            "extract_win",
            {
                "slug": "read-tools-mcp",
                "name": "Read Tool Playbook",
                "steps": ["Publish utility", "Ask for payment"],
                "rationale": "Paid search intent",
                "source_exposure_id": exposure.data["data"]["exposure"]["id"],
            },
        )
        await client.call_tool(
            "apply_playbook",
            {
                "slug": "read-tools-mcp",
                "playbook_slug": "read-tool-playbook",
                "notes": "Reuse on next launch",
            },
        )

        bets = await client.call_tool("list_bets", {"tag": "seo"})
        bet = await client.call_tool("get_bet", {"slug": "read-tools-mcp"})
        today = await client.call_tool("get_today_queue", {"limit": 1})
        tags = await client.call_tool("list_tags", {"kind": "audience"})
        playbooks = await client.call_tool("list_playbooks", {"tag": "seo"})
        assets = await client.call_tool("list_assets", {"kind": "copy"})
        asset = await client.call_tool("get_asset", {"asset_slug": "read-tool-asset"})

    assert bets.data["ok"] is True
    assert validate_next_action(bets.data["next_action"])
    assert validate_next_action(bet.data["next_action"])
    assert validate_next_action(today.data["next_action"])
    assert validate_next_action(tags.data["next_action"])
    assert validate_next_action(playbooks.data["next_action"])
    assert validate_next_action(assets.data["next_action"])
    assert validate_next_action(asset.data["next_action"])
    assert bets.data["data"]["bets"][0]["slug"] == "read-tools-mcp"
    assert bets.data["data"]["bets"][0]["next_action"] == "Publish utility"
    assert bet.data["data"]["bet"]["slug"] == "read-tools-mcp"
    assert bet.data["data"]["active_hypothesis"]["version"] == 1
    assert today.data["data"]["items"][0]["bet"]["slug"] == "read-tools-mcp"
    assert any(tag["slug"] == "solo-founders" for tag in tags.data["data"]["tags"])
    assert any(
        playbook["slug"] == "read-tool-playbook" for playbook in playbooks.data["data"]["playbooks"]
    )
    assert assets.data["data"]["assets"][0]["slug"] == "read-tool-asset"
    assert "content" not in assets.data["data"]["assets"][0]
    assert asset.data["data"]["content"] == "Reusable asset content."

    read_payloads = [bets.data, bet.data, today.data, playbooks.data, assets.data, asset.data]
    assert not _contains_private_read_key(read_payloads)
    assert "private notes" not in json.dumps(read_payloads)
    assert "private ref" not in json.dumps(read_payloads)


@pytest.mark.asyncio
async def test_mcp_read_tools_filter_bound_and_return_structured_errors(mcp_server):
    async with Client(mcp_server) as client:
        await client.call_tool("create_bet", {"name": "Read Filter A"})
        await client.call_tool("create_bet", {"name": "Read Filter B"})
        await client.call_tool(
            "set_hypothesis_tags",
            {"slug": "read-filter-a", "audience_tags": ["Operators"]},
        )

        limited = await client.call_tool("list_bets", {"limit": 1})
        tagged = await client.call_tool("list_bets", {"tag": "operators"})
        invalid_stage = await client.call_tool("list_bets", {"stage": "missing-stage"})
        invalid_limit = await client.call_tool("get_today_queue", {"limit": 0})
        missing_bet = await client.call_tool("get_bet", {"slug": "missing"})
        missing_asset = await client.call_tool("get_asset", {"asset_slug": "missing"})
        invalid_asset_kind = await client.call_tool("list_assets", {"kind": "bad"})
        invalid_flywheel = await client.call_tool("get_flywheel", {"weight": "bad"})

    assert len(limited.data["data"]["bets"]) == 1
    assert [bet["slug"] for bet in tagged.data["data"]["bets"]] == ["read-filter-a"]
    assert invalid_stage.data["ok"] is False
    assert invalid_stage.data["missing"] == ["stage"]
    assert invalid_limit.data["ok"] is False
    assert invalid_limit.data["missing"] == ["limit"]
    assert missing_bet.data["ok"] is False
    assert missing_bet.data["missing"] == ["slug"]
    assert missing_asset.data["ok"] is False
    assert missing_asset.data["missing"] == ["asset_slug"]
    assert invalid_asset_kind.data["ok"] is False
    assert invalid_asset_kind.data["missing"] == ["kind"]
    assert invalid_flywheel.data["ok"] is False
    assert invalid_flywheel.data["missing"] == ["weight"]


@pytest.mark.parametrize(
    "tool_name",
    [
        "list_bets",
        "list_playbooks",
        "list_assets",
        "list_recommendations",
        "get_flywheel",
    ],
)
@pytest.mark.asyncio
async def test_mcp_read_tools_reject_empty_tag_filters(mcp_server, tool_name):
    async with Client(mcp_server) as client:
        result = await client.call_tool(tool_name, {"tag": "#"})

    assert result.data["ok"] is False
    assert result.data["missing"] == ["tag"]
    assert result.data["next_action"] == "Adjust the read filters and try again."


@pytest.mark.parametrize("tag", ["   ", "!!!"])
@pytest.mark.asyncio
async def test_mcp_read_tools_reject_blank_or_punctuation_only_tag_filter(mcp_server, tag):
    async with Client(mcp_server) as client:
        result = await client.call_tool("list_playbooks", {"tag": tag})

    assert result.data["ok"] is False
    assert result.data["missing"] == ["tag"]


@pytest.mark.asyncio
async def test_mcp_recommendation_and_flywheel_read_tools(mcp_server):
    async with Client(mcp_server) as client:
        await _seed_mcp_recommendation_fixture(client)
        recommendations = await client.call_tool("list_recommendations", {"tag": "seo"})
        flywheel = await client.call_tool("get_flywheel", {"tag": "seo", "weight": "high"})

    assert recommendations.data["ok"] is True
    assert recommendations.data["data"]["recommendations"][0]["target"]["bet"]["slug"] == (
        "mcp-launch-bet"
    )
    assert flywheel.data["ok"] is True
    assert flywheel.data["data"]["strong_signals"][0]["weight"] == "high"
    assert not _contains_private_read_key(recommendations.data)
    assert not _contains_private_read_key(flywheel.data)


@pytest.mark.asyncio
async def test_mcp_tool_behavior_annotations(mcp_server):
    async with Client(mcp_server) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}

    read_tool = tools["list_bets"]
    write_tool = tools["create_bet"]

    assert read_tool.meta["securitySchemes"][0]["scopes"] == ["betfolio.read"]
    assert _annotation(read_tool, "readOnlyHint") is True
    assert _annotation(read_tool, "destructiveHint") is False
    assert _annotation(read_tool, "openWorldHint") is False
    assert write_tool.meta["securitySchemes"][0]["scopes"] == [
        "betfolio.read",
        "betfolio.write",
    ]
    assert _annotation(write_tool, "readOnlyHint") is False
    assert _annotation(write_tool, "destructiveHint") is False
    assert _annotation(write_tool, "openWorldHint") is False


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
    assert created.data["next_action"] == (
        "Fill audience, pain, price, and one concrete next marketing action."
    )
    assert blocked.data["ok"] is False
    assert "price_hypothesis" in blocked.data["missing"]


def test_mcp_write_tool_result_requires_write_scope_when_oauth_scopes_are_present():
    with mcp_scope_context(("betfolio.read",)):
        blocked = _tool_result(lambda: {"created": True}, "Created.", "Check the created item.")
    with mcp_scope_context(("betfolio.read", "betfolio.write")):
        allowed = _tool_result(lambda: {"created": True}, "Created.", "Check the created item.")

    assert blocked["ok"] is False
    assert blocked["missing"] == ["betfolio.write"]
    assert allowed["ok"] is True
    assert allowed["next_action"] == "Check the created item."


def test_mcp_tool_guidance_rejects_missing_or_generic_next_actions():
    for guide in ["", "Define the next marketing action.", "Retry.", "Check the item"]:
        with pytest.raises(ValueError):
            validate_next_action(guide)

    assert validate_next_action("Check the item.") == "Check the item."


def test_mcp_bet_summary_hides_unknown_fields_by_default():
    payload = _bet_summary(
        {
            "slug": "safe-bet",
            "name": "Safe Bet",
            "status": "active",
            "stage": "problem",
            "stripe_customer_key": "cus_secret",
            "billing_email": "user@example.com",
            "private_draft": "do not leak",
            "source": {
                "bet": {
                    "slug": "source-bet",
                    "name": "Source Bet",
                    "internal_token": "secret",
                }
            },
        }
    )

    serialized = json.dumps(payload)

    assert payload["slug"] == "safe-bet"
    assert payload["name"] == "Safe Bet"
    assert "cus_secret" not in serialized
    assert "user@example.com" not in serialized
    assert "do not leak" not in serialized
    assert "secret" not in serialized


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
    assert logged.data["next_action"] == "Log distribution exposure before adding more build time."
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
    assert created.data["next_action"] == (
        "Reuse this asset in the next distribution action or link it to a source bet."
    )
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
async def test_mcp_creates_playbook(mcp_server):
    async with Client(mcp_server) as client:
        created = await client.call_tool(
            "create_playbook",
            {
                "name": "MCP Manual Playbook",
                "summary": "A reusable launch loop.",
                "steps": ["Publish utility", "Ask for payment"],
                "audience_tags": ["Founders"],
                "channel_tags": ["SEO"],
            },
        )
        listed = await client.call_tool("list_playbooks", {"tag": "seo"})
        resource = await client.read_resource("betfolio://playbooks")

    playbook_payload = json.loads(resource[0].text)
    serialized = json.dumps([created.data, listed.data, playbook_payload])

    assert created.data["ok"] is True
    assert created.data["message"] == "Playbook created."
    assert created.data["next_action"] == (
        "Apply this playbook to a matching active bet when tags or evidence line up."
    )
    assert created.data["data"]["slug"] == "mcp-manual-playbook"
    assert created.data["data"]["steps"] == ["Publish utility", "Ask for payment"]
    assert {tag["slug"] for tag in created.data["data"]["tags"]} == {"founders", "seo"}
    assert any(
        playbook["slug"] == "mcp-manual-playbook" for playbook in listed.data["data"]["playbooks"]
    )
    assert any(
        playbook["slug"] == "mcp-manual-playbook" for playbook in playbook_payload["playbooks"]
    )
    assert not _contains_key(created.data["data"], "id")
    assert "playbook_id" not in serialized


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
        created = await client.call_tool(
            "create_playbook",
            {
                "name": "",
                "steps": [],
            },
        )
        missing_steps = await client.call_tool(
            "create_playbook",
            {
                "name": "Missing Steps Playbook",
                "steps": [],
            },
        )
        result = await client.call_tool(
            "extract_win",
            {
                "slug": "bad-playbook-mcp",
                "name": "",
                "steps": [],
                "rationale": "",
            },
        )

    assert created.data["ok"] is False
    assert "name" in created.data["missing"]
    assert missing_steps.data["ok"] is False
    assert "steps" in missing_steps.data["missing"]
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
    assert dismissed.data["next_action"] == (
        "Review remaining recommendations before changing this bet manually."
    )
    assert applied.data["next_action"] == (
        "Turn the applied recommendation into a logged marketing action."
    )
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


def _contains_private_read_key(value) -> bool:
    if isinstance(value, dict):
        return any(
            key in {"id", "user_id", "reference"}
            or key.endswith("_id")
            or _contains_private_read_key(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_private_read_key(item) for item in value)
    return False


def _annotation(tool, key: str):
    return getattr(tool.annotations, key)
