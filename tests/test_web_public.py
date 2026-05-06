from __future__ import annotations

from tests.helpers import CsrfTestClient as TestClient


def test_public_profile_disabled_and_unknown_handles_hide_private_data(web_app):
    service = web_app.state.betfolio_service
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=False)
    service.create_bet("Private Strategy", visibility="public")
    service.update_bet("private-strategy", pain="Secret evidence")
    client = TestClient(web_app)

    disabled = client.get("/u/sergey")
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    unknown = client.get("/u/unknown")

    assert disabled.status_code == 404
    assert unknown.status_code == 404
    assert "Private Strategy" not in disabled.text
    assert "Secret evidence" not in unknown.text


def test_public_profile_renders_identity_links_and_grouped_visible_bets(web_app):
    service = web_app.state.betfolio_service
    service.update_public_profile(
        "sergey",
        display_name="Sergey Parfenyuk",
        bio="Small bets in public",
        links="Home | https://example.com",
        public_enabled=True,
    )
    service.create_bet("Live Public", visibility="public")
    service.update_bet(
        "live-public",
        audience="solo founders",
        audience_tags=["Solo Founders"],
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        channel_tags=["SEO"],
        next_marketing_action="Publish utility",
        build_budget=8,
    )
    service.log_exposure("live-public", channel="seo")
    service.advance_stage("live-public", "launch")
    service.create_bet("Building Teaser", visibility="teaser")
    service.create_bet("Parked Log", visibility="build-log")
    service.decide_bet("parked-log", "park", "Later")
    client = TestClient(web_app)

    page = client.get("/u/sergey")

    assert page.status_code == 200
    assert "Sergey Parfenyuk" in page.text
    assert "Small bets in public" in page.text
    assert "https://example.com" in page.text
    assert "Live" in page.text
    assert "Building" in page.text
    assert "Parked" in page.text
    assert "Live Public" in page.text
    assert "Building Teaser" in page.text
    assert "Parked Log" in page.text
    assert "solo founders" in page.text
    assert "#seo" in page.text


def test_public_profile_visibility_levels_bound_card_detail(web_app):
    service = web_app.state.betfolio_service
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    service.create_bet("Hidden Private", visibility="private")
    service.update_bet("hidden-private", pain="Private hidden pain")
    service.create_bet("Limited Teaser", visibility="teaser")
    service.update_bet("limited-teaser", pain="Teaser hidden pain")
    service.create_bet("Selected Build Log", visibility="build-log")
    service.update_bet("selected-build-log", pain="Build log hidden pain")
    service.create_bet("Detailed Public", visibility="public")
    service.update_bet(
        "detailed-public",
        audience="operators",
        pain="manual reporting",
        price_hypothesis="$49/mo",
        primary_channel="direct outreach",
    )
    client = TestClient(web_app)

    page = client.get("/u/sergey")

    assert "Hidden Private" not in page.text
    assert "Private hidden pain" not in page.text
    assert "Limited Teaser" in page.text
    assert "Teaser hidden pain" not in page.text
    assert "Selected Build Log" in page.text
    assert "Build log selected; entries not published yet." in page.text
    assert "Build log hidden pain" not in page.text
    assert "Detailed Public" in page.text
    assert "manual reporting" in page.text
    assert "$49/mo" in page.text


def test_public_profile_renders_only_allowed_published_build_logs(web_app):
    service = web_app.state.betfolio_service
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    service.create_bet("Build Log Bet", visibility="build-log")
    service.create_bet("Public Log Bet", visibility="public")
    service.create_bet("Teaser Log Bet", visibility="teaser")
    service.create_bet("Private Log Bet", visibility="private")
    service.create_build_log_entry(
        "build-log-bet",
        title="Published build note",
        body="Public build body",
        status="published",
    )
    service.create_build_log_entry(
        "build-log-bet",
        title="Draft build note",
        body="Draft body",
    )
    service.create_build_log_entry(
        "public-log-bet",
        title="Published public note",
        body="Public visibility body",
        status="published",
    )
    service.create_build_log_entry(
        "teaser-log-bet",
        title="Hidden teaser note",
        body="Teaser body",
        status="published",
    )
    service.create_build_log_entry(
        "private-log-bet",
        title="Hidden private note",
        body="Private body",
        status="published",
    )
    client = TestClient(web_app)

    page = client.get("/u/sergey")

    assert "Published build note" in page.text
    assert "Public build body" in page.text
    assert "Published public note" in page.text
    assert "Public visibility body" in page.text
    assert "Draft build note" not in page.text
    assert "Hidden teaser note" not in page.text
    assert "Hidden private note" not in page.text


def test_profile_settings_save_and_validation_preserve_form_data(web_app):
    client = TestClient(web_app)

    settings = client.get("/profile")
    saved = client.post(
        "/profile",
        data={
            "handle": "Sergey",
            "display_name": "Sergey P",
            "bio": "Shipping bets",
            "links": "Site | https://example.com",
            "public_enabled": "on",
        },
        follow_redirects=False,
    )
    after = client.get("/profile")
    invalid = client.post(
        "/profile",
        data={
            "handle": "!!!",
            "display_name": "Typed Name",
            "bio": "Typed Bio",
            "links": "Typed | https://typed.example",
            "public_enabled": "on",
        },
    )

    assert settings.status_code == 200
    assert "Profile settings" in settings.text
    assert saved.status_code == 303
    assert "/u/sergey" in after.text
    assert "Sergey P" in after.text
    assert invalid.status_code == 200
    assert "Profile handle is invalid" in invalid.text
    assert "Typed Name" in invalid.text
    assert "Typed | https://typed.example" in invalid.text


def test_detail_rejects_invalid_visibility_and_keeps_bet_unpublished(web_app):
    service = web_app.state.betfolio_service
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    client = TestClient(web_app)
    client.post("/bets", data={"name": "Invalid Visibility Web", "slug": ""})

    response = client.post(
        "/bets/invalid-visibility-web/update",
        data={
            "name": "Invalid Visibility Web",
            "audience": "",
            "audience_tags": "",
            "pain": "Should stay private",
            "price_hypothesis": "",
            "primary_channel": "",
            "channel_tags": "",
            "next_marketing_action": "",
            "next_build_action": "",
            "build_budget": "",
            "build_spent": "0",
            "visibility": "friends-only",
        },
    )
    public_page = client.get("/u/sergey")

    assert response.status_code == 200
    assert "Bet visibility is invalid" in response.text
    assert service.get_bet("invalid-visibility-web")["visibility"] == "private"
    assert "Invalid Visibility Web" not in public_page.text
    assert "Should stay private" not in public_page.text
