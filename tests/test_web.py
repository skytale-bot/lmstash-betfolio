from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.helpers import CsrfTestClient as TestClient


def test_today_empty_state(web_app):
    client = TestClient(web_app)

    response = client.get("/today")

    assert response.status_code == 200
    assert "No bets yet" in response.text


def test_board_create_and_detail_flow(web_app):
    client = TestClient(web_app)

    response = client.post(
        "/bets",
        data={"name": "Launch Radar", "slug": ""},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/bets/launch-radar"
    detail = client.get("/bets/launch-radar")
    assert "Launch Radar" in detail.text
    assert "Tiny-build gate" in detail.text


def test_detail_stage_gate_failure_preserves_page(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Quiet Builder", "slug": ""})

    response = client.post("/bets/quiet-builder/advance", data={"stage": "tiny-build"})

    assert response.status_code == 200
    assert "Stage gate requirements missing" in response.text
    assert "price_hypothesis" in response.text


def test_detail_logs_exposure_and_signal(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Signal Board", "slug": ""})

    exposure = client.post(
        "/bets/signal-board/exposures",
        data={"channel": "reddit", "audience": "", "reference": "", "notes": "", "count": "2"},
        follow_redirects=False,
    )
    signal = client.post(
        "/bets/signal-board/signals",
        data={"kind": "revenue", "source": "stripe", "notes": "", "value": "$9", "weight": ""},
        follow_redirects=False,
    )
    detail = client.get("/bets/signal-board")

    assert exposure.status_code == 303
    assert signal.status_code == 303
    assert "reddit" in detail.text
    assert "revenue" in detail.text


def test_detail_manages_build_log_entries_and_preserves_invalid_form(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Build Log Web", "slug": ""})
    service = web_app.state.betfolio_service

    invalid = client.post(
        "/bets/build-log-web/build-log",
        data={"title": "", "body": "Typed body"},
    )
    created = client.post(
        "/bets/build-log-web/build-log",
        data={"title": "Public update", "body": "Public body"},
        follow_redirects=False,
    )
    entry = service.list_build_log_entries("build-log-web")[0]
    published = client.post(
        f"/bets/build-log-web/build-log/{entry['id']}/publish",
        follow_redirects=False,
    )
    detail = client.get("/bets/build-log-web")

    assert invalid.status_code == 200
    assert "Build-log entry needs title and body" in invalid.text
    assert "Typed body" in invalid.text
    assert created.status_code == 303
    assert published.status_code == 303
    assert "Public update" in detail.text
    assert "published" in detail.text


def test_detail_creates_build_log_draft_from_source_event(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Source Build Log", "slug": ""})
    client.post(
        "/bets/source-build-log/exposures",
        data={
            "channel": "reddit",
            "audience": "",
            "reference": "private ref",
            "notes": "private note",
            "count": "2",
        },
    )
    service = web_app.state.betfolio_service
    exposure = service.list_exposures("source-build-log")[0]

    created = client.post(
        "/bets/source-build-log/build-log/source",
        data={"source_type": "exposure", "source_id": str(exposure["id"])},
        follow_redirects=False,
    )
    detail = client.get("/bets/source-build-log")

    assert created.status_code == 303
    assert "Reached 2 people through reddit." in detail.text
    assert "private note" not in detail.text
    assert "private ref" not in detail.text


def test_detail_logs_build_session_and_preserves_invalid_form(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Build Session Web", "slug": ""})

    invalid = client.post(
        "/bets/build-session-web/build-sessions",
        data={"minutes": "0", "summary": "Typed build", "notes": "Typed notes"},
    )
    created = client.post(
        "/bets/build-session-web/build-sessions",
        data={"minutes": "180", "summary": "Built onboarding", "notes": ""},
        follow_redirects=False,
    )
    detail = client.get("/bets/build-session-web")

    assert invalid.status_code == 200
    assert "Build session minutes must be positive" in invalid.text
    assert "Typed build" in invalid.text
    assert "Typed notes" in invalid.text
    assert created.status_code == 303
    assert "Build/marketing ratio" in detail.text
    assert "Built onboarding" in detail.text
    assert "warning / 180 build minutes and 0 exposures" in detail.text


def test_assets_page_manages_assets_and_filters(web_app):
    client = TestClient(web_app)
    service = web_app.state.betfolio_service
    service.create_bet("Asset Web")

    invalid = client.post(
        "/assets",
        data={"kind": "copy", "name": "", "summary": "", "content": "Typed content"},
    )
    created = client.post(
        "/assets",
        data={
            "kind": "copy",
            "name": "SEO Snippet",
            "summary": "Snippet for SEO page.",
            "content": "Use the exact search phrase.",
            "reference_url": "",
            "audience_tags": "founders",
            "channel_tags": "seo",
            "source_bet_slug": "asset-web",
            "source_playbook_slug": "",
        },
        follow_redirects=False,
    )
    filtered = client.get("/assets?kind=copy&tag=seo")
    archived = client.post("/assets/seo-snippet/archive", follow_redirects=False)
    archived_page = client.get("/assets?status=archived")

    assert invalid.status_code == 200
    assert "Asset has missing or invalid fields" in invalid.text
    assert "Typed content" in invalid.text
    assert created.status_code == 303
    assert "SEO Snippet" in filtered.text
    assert "#seo" in filtered.text
    assert archived.status_code == 303
    assert "SEO Snippet" in archived_page.text


def test_bet_detail_creates_linked_asset_and_preserves_invalid_form(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Detail Asset", "slug": ""})

    invalid = client.post(
        "/bets/detail-asset/assets",
        data={"kind": "copy", "name": "", "summary": "", "content": "Draft body"},
    )
    created = client.post(
        "/bets/detail-asset/assets",
        data={
            "kind": "template",
            "name": "Outreach Template",
            "summary": "DM copy for this bet.",
            "content": "Saw your launch.",
            "reference_url": "",
            "audience_tags": "founders",
            "channel_tags": "direct outreach",
        },
        follow_redirects=False,
    )
    detail = client.get("/bets/detail-asset")

    assert invalid.status_code == 200
    assert "Asset has missing or invalid fields" in invalid.text
    assert "Draft body" in invalid.text
    assert created.status_code == 303
    assert "Outreach Template" in detail.text
    assert "#direct-outreach" in detail.text


def test_today_renders_build_marketing_ratio_warning(web_app):
    service = web_app.state.betfolio_service
    service.create_bet("Ratio Warning", next_marketing_action="Send ten DMs")
    service.create_bet("Balanced Ratio", next_marketing_action="Keep talking")
    service.log_build_session("ratio-warning", minutes=180, summary="Built too much")
    service.log_build_session("balanced-ratio", minutes=180, summary="Built demo")
    service.log_exposure("balanced-ratio", channel="direct-outreach")
    client = TestClient(web_app)

    response = client.get("/today")

    assert response.status_code == 200
    assert "Build/marketing warning" in response.text
    assert "180 build minutes and 0 exposures" in response.text
    assert "Send ten DMs" in response.text
    assert response.text.index("Ratio Warning") < response.text.index("Balanced Ratio")


def test_today_renders_money_signal_clocks_and_keeps_existing_context(web_app):
    old = (datetime.now(UTC) - timedelta(days=45)).isoformat()
    service = web_app.state.betfolio_service
    service.create_bet("Stale Clock", next_marketing_action="Ask for paid pilot")
    service.create_bet("Missing Clock", next_marketing_action="Ask for preorder")
    service.record_signal("stale-clock", kind="revenue", value="$19", occurred_at=old)
    service.log_build_session("stale-clock", minutes=180, summary="Built too much")
    client = TestClient(web_app)

    response = client.get("/today")

    assert response.status_code == 200
    assert "Money signal stale" in response.text
    assert "Money signal missing" in response.text
    assert "Seek paid proof this week" in response.text
    assert "Ask for payment, preorder, or a paid pilot" in response.text
    assert "Build/marketing warning" in response.text
    assert "Ask for paid pilot" in response.text


def test_detail_renders_money_signal_clock_and_active_hypothesis_boundary(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Money Detail", "slug": ""})
    client.post(
        "/bets/money-detail/signals",
        data={
            "kind": "revenue",
            "source": "Stripe",
            "notes": "",
            "value": "$29",
            "weight": "",
        },
    )
    fresh = client.get("/bets/money-detail")
    client.post(
        "/bets/money-detail/pivot",
        data={
            "pivot_reason": "New segment",
            "outcome": "",
            "audience": "operators",
            "audience_tags": "",
            "pain": "",
            "price_hypothesis": "",
            "primary_channel": "",
            "channel_tags": "",
            "next_marketing_action": "",
            "next_build_action": "",
        },
        follow_redirects=False,
    )
    missing = client.get("/bets/money-detail")

    assert fresh.status_code == 200
    assert "Money signal clock" in fresh.text
    assert "revenue $29 from Stripe" in fresh.text
    assert "Follow up and look for the next repeatable paid signal" in fresh.text
    assert missing.status_code == 200
    assert "No active-hypothesis money signal recorded" in missing.text


def test_detail_edits_and_displays_tags(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Tagged Web", "slug": ""})

    response = client.post(
        "/bets/tagged-web/update",
        data={
            "name": "Tagged Web",
            "audience": "solo founders",
            "audience_tags": "Solo Founders, Indie Hackers",
            "pain": "launching quietly",
            "price_hypothesis": "$19/mo",
            "primary_channel": "seo",
            "channel_tags": "SEO",
            "next_marketing_action": "Publish comparison page",
            "next_build_action": "",
            "build_budget": "",
            "build_spent": "0",
            "visibility": "private",
        },
        follow_redirects=False,
    )
    detail = client.get("/bets/tagged-web")
    board = client.get("/bets")
    today = client.get("/today")

    assert response.status_code == 303
    assert "#solo-founders" in detail.text
    assert "#indie-hackers" in board.text
    assert "#seo" in today.text


def test_detail_logs_tagged_exposure_and_signal(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Tagged Activity", "slug": ""})

    client.post(
        "/bets/tagged-activity/exposures",
        data={
            "channel": "reddit",
            "audience": "",
            "audience_tags": "Indie Hackers",
            "channel_tags": "Reddit",
            "reference": "",
            "notes": "",
            "count": "2",
        },
    )
    client.post(
        "/bets/tagged-activity/signals",
        data={
            "kind": "signup",
            "source": "",
            "notes": "",
            "value": "",
            "weight": "",
            "audience_tags": "Indie Hackers",
            "channel_tags": "Reddit",
        },
    )
    detail = client.get("/bets/tagged-activity")

    assert "#indie-hackers" in detail.text
    assert "#reddit" in detail.text


def test_detail_pivots_and_shows_history(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Pivot Web", "slug": ""})

    response = client.post(
        "/bets/pivot-web/pivot",
        data={
            "pivot_reason": "Sharper buyer found",
            "outcome": "Original audience was noisy",
            "audience": "micro SaaS founders",
            "audience_tags": "Micro SaaS",
            "pain": "launching quietly",
            "price_hypothesis": "$19/mo",
            "primary_channel": "seo",
            "channel_tags": "SEO",
            "next_marketing_action": "Publish comparison page",
            "next_build_action": "",
        },
        follow_redirects=False,
    )
    detail = client.get("/bets/pivot-web")

    assert response.status_code == 303
    assert "hypothesis 2" in detail.text
    assert "Sharper buyer found" in detail.text
    assert "micro SaaS founders" in detail.text
    assert "#micro-saas" in detail.text


def test_detail_invalid_pivot_preserves_entered_data(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Invalid Web Pivot", "slug": ""})

    response = client.post(
        "/bets/invalid-web-pivot/pivot",
        data={
            "pivot_reason": "",
            "outcome": "Typed outcome",
            "audience": "typed audience",
            "audience_tags": "typed tag",
            "pain": "",
            "price_hypothesis": "",
            "primary_channel": "",
            "channel_tags": "",
            "next_marketing_action": "",
            "next_build_action": "",
        },
    )

    assert response.status_code == 200
    assert "Pivot reason is required" in response.text
    assert "typed audience" in response.text
    assert "typed tag" in response.text


def test_today_prioritizes_neglected_marketing(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Exposed Bet", "slug": ""})
    client.post("/bets", data={"name": "Neglected Bet", "slug": ""})
    client.post(
        "/bets/exposed-bet/exposures",
        data={"channel": "x", "audience": "", "reference": "", "notes": "", "count": "1"},
    )

    response = client.get("/today")

    assert response.text.index("Neglected Bet") < response.text.index("Exposed Bet")


def test_web_extracts_lists_edits_and_applies_playbook(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Playbook Web", "slug": ""})
    client.post(
        "/bets/playbook-web/update",
        data={
            "name": "Playbook Web",
            "audience": "solo founders",
            "audience_tags": "Solo Founders",
            "pain": "launching quietly",
            "price_hypothesis": "$19/mo",
            "primary_channel": "seo",
            "channel_tags": "SEO",
            "next_marketing_action": "Publish utility",
            "next_build_action": "",
            "build_budget": "",
            "build_spent": "0",
            "visibility": "private",
        },
    )

    extracted = client.post(
        "/bets/playbook-web/extract-win",
        data={
            "name": "Web SEO Win",
            "summary": "Search worked",
            "steps": "Publish page\nAsk for payment",
            "rationale": "Signup came from search intent",
            "source_exposure_id": "",
            "source_signal_id": "",
            "audience_tags": "",
            "channel_tags": "",
        },
        follow_redirects=False,
    )
    page = client.get("/playbooks")
    edited = client.post(
        "/playbooks/web-seo-win/edit",
        data={
            "name": "Web SEO Win Edited",
            "summary": "Search worked better",
            "steps": "Publish page\nMeasure paid clicks",
            "audience_tags": "Solo Founders",
            "channel_tags": "SEO",
        },
        follow_redirects=False,
    )
    applied = client.post(
        "/bets/playbook-web/apply-playbook",
        data={"playbook_slug": "web-seo-win", "notes": "Reuse for pricing page"},
        follow_redirects=False,
    )
    detail = client.get("/bets/playbook-web")

    assert extracted.status_code == 303
    assert page.status_code == 200
    assert "Web SEO Win" in page.text
    assert edited.status_code == 303
    assert applied.status_code == 303
    assert "Reuse for pricing page" in detail.text


def test_flywheel_page_renders_navigation_and_filters(web_app):
    service = web_app.state.betfolio_service
    service.create_bet("SEO Win")
    service.update_bet(
        "seo-win",
        audience="solo founders",
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        next_marketing_action="Publish utility",
        build_budget=8,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    service.log_exposure("seo-win", channel="seo", channel_tags=["SEO"])
    service.record_signal("seo-win", kind="revenue", value="$19", channel_tags=["SEO"])
    service.extract_win(
        "seo-win",
        name="SEO Win Loop",
        steps=["Publish utility", "Ask for payment"],
        rationale="Revenue came from search intent",
    )
    service.apply_playbook("seo-win", "seo-win-loop", "Reuse on pricing page")
    service.pivot_bet("seo-win", pivot_reason="Narrower buyer needed", audience="micro SaaS")
    service.create_bet("Launch Bet")
    service.update_bet(
        "launch-bet",
        audience="solo founders",
        pain="manual launches",
        price_hypothesis="$29/mo",
        primary_channel="seo",
        next_marketing_action="Publish launch page",
        build_budget=4,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    service.log_exposure("launch-bet", channel="seo", channel_tags=["SEO"])
    service.advance_stage("launch-bet", "launch")
    service.record_signal("launch-bet", kind="signup", weight="high", channel_tags=["SEO"])
    client = TestClient(web_app)

    page = client.get("/flywheel")
    tagged = client.get("/flywheel?tag=seo")
    launch = client.get("/flywheel?stage=launch")

    assert page.status_code == 200
    assert '<a class="active" href="/flywheel">Flywheel</a>' in page.text
    assert "SEO Win Loop" in page.text
    assert "Narrower buyer needed" in page.text
    assert "Reuse on pricing page" in page.text
    assert tagged.status_code == 200
    assert 'value="seo" selected' in tagged.text
    assert "#seo" in tagged.text
    assert launch.status_code == 200
    assert "Launch Bet" in launch.text
    assert "Apply `SEO Win Loop` to the next marketing action." in launch.text


def test_web_recommendations_render_apply_dismiss_and_validate(web_app):
    service = web_app.state.betfolio_service
    _seed_web_recommendation_fixture(service)
    client = TestClient(web_app)

    today = client.get("/today")
    flywheel = client.get("/flywheel")
    playbook = next(
        nudge
        for nudge in service.recommendations()
        if nudge["target"]["bet"]["slug"] == "web-launch-bet" and nudge["type"] == "playbook"
    )
    warning = next(
        nudge
        for nudge in service.recommendations()
        if nudge["target"]["bet"]["slug"] == "web-launch-bet" and nudge["type"] == "warning"
    )
    applied = client.post(
        "/recommendations/apply",
        data={
            "nudge_key": playbook["key"],
            "notes": "Use search loop",
            "return_to": "/today",
        },
        follow_redirects=False,
    )
    detail = client.get("/bets/web-launch-bet")
    dismissed = client.post(
        "/recommendations/dismiss",
        data={
            "nudge_key": warning["key"],
            "reason": "Not now",
            "return_to": "/flywheel",
        },
        follow_redirects=False,
    )
    invalid = client.post(
        "/recommendations/apply",
        data={"nudge_key": "bad-key", "notes": "Nope", "return_to": "/today"},
    )
    after = client.get("/today")

    assert today.status_code == 200
    assert "Recommendation nudges" not in today.text
    assert "SEO Win Loop" in today.text
    assert "Original ICP was interested but slow" in today.text
    assert "Recommendation nudges" in flywheel.text
    assert applied.status_code == 303
    assert detail.status_code == 200
    assert "Use search loop" in detail.text
    assert dismissed.status_code == 303
    assert invalid.status_code == 200
    assert "Recommendation nudge key is invalid" in invalid.text
    assert playbook["key"] not in {nudge["key"] for nudge in service.recommendations()}
    assert warning["key"] not in {nudge["key"] for nudge in service.recommendations()}
    assert "SEO Win Loop" not in after.text


def test_web_playbook_validation_preserves_entered_data(web_app):
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Invalid Extraction", "slug": ""})

    response = client.post(
        "/bets/invalid-extraction/extract-win",
        data={
            "name": "Typed playbook",
            "summary": "Typed summary",
            "steps": "",
            "rationale": "",
            "source_exposure_id": "",
            "source_signal_id": "",
            "audience_tags": "Typed Audience",
            "channel_tags": "",
        },
    )
    apply_response = client.post(
        "/bets/invalid-extraction/apply-playbook",
        data={"playbook_slug": "", "notes": "Typed notes"},
    )

    assert response.status_code == 200
    assert "Extraction rationale is required" in response.text
    assert "Typed playbook" in response.text
    assert "Typed Audience" in response.text
    assert apply_response.status_code == 200
    assert "Playbook is required" in apply_response.text
    assert "Typed notes" in apply_response.text


def _seed_web_recommendation_fixture(service):
    service.create_bet("Web SEO Win")
    service.update_bet(
        "web-seo-win",
        audience="solo founders",
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        next_marketing_action="Publish utility",
        build_budget=8,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    signal = service.record_signal("web-seo-win", kind="revenue", value="$19", channel_tags=["SEO"])
    service.extract_win(
        "web-seo-win",
        name="SEO Win Loop",
        steps=["Publish utility", "Ask for payment"],
        rationale="Revenue came from search intent",
        source_signal_id=signal["signal"]["id"],
    )
    service.pivot_bet(
        "web-seo-win",
        pivot_reason="Narrower buyer needed",
        outcome="Original ICP was interested but slow",
        audience="micro SaaS",
    )
    service.create_bet("Web Launch Bet")
    service.update_bet(
        "web-launch-bet",
        audience="solo founders",
        pain="manual launches",
        price_hypothesis="$29/mo",
        primary_channel="seo",
        next_marketing_action="Publish launch page",
        build_budget=4,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
