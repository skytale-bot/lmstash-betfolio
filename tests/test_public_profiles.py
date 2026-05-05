from __future__ import annotations

import pytest

from betfolio.domain import ValidationError


def test_bet_visibility_is_validated_and_defaults_private(service):
    default = service.create_bet("Private Default")
    teaser = service.create_bet("Teaser Bet", visibility="teaser")
    public = service.update_bet("teaser-bet", visibility="public")

    with pytest.raises(ValidationError) as create_error:
        service.create_bet("Bad Visibility", visibility="friends-only")
    with pytest.raises(ValidationError) as update_error:
        service.update_bet("teaser-bet", visibility="friends-only")

    assert default["visibility"] == "private"
    assert teaser["visibility"] == "teaser"
    assert public["visibility"] == "public"
    assert "visibility" in create_error.value.missing
    assert "visibility" in update_error.value.missing


def test_public_profile_treats_legacy_unknown_visibility_as_private(service):
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    bet = service.create_bet("Legacy Visible")
    with service.db.connect() as conn:
        conn.execute("UPDATE bets SET visibility = 'legacy-public' WHERE id = ?", (bet["id"],))

    profile = service.public_profile("sergey")

    assert not profile["has_bets"]
    assert "Legacy Visible" not in str(profile)


def test_public_profile_read_model_redacts_operational_evidence(service):
    service.update_public_profile("sergey", display_name="Sergey", public_enabled=True)
    service.create_bet("Public Redaction", visibility="public")
    service.update_bet(
        "public-redaction",
        audience="solo founders",
        audience_tags=["Solo Founders"],
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        channel_tags=["SEO"],
        next_marketing_action="Private next marketing",
        next_build_action="Private next build",
    )
    service.log_exposure(
        "public-redaction",
        channel="seo",
        reference="https://private.example/exposure",
        notes="Private exposure note",
    )
    service.record_signal(
        "public-redaction",
        kind="signup",
        source="private source",
        notes="Private signal note",
    )
    service.pivot_bet(
        "public-redaction",
        pivot_reason="Private pivot reason",
        outcome="Private pivot outcome",
        audience="bootstrapped founders",
    )

    profile = service.public_profile("sergey")
    rendered = str(profile)

    assert "Public Redaction" in rendered
    assert "bootstrapped founders" in rendered
    assert "Private next marketing" not in rendered
    assert "Private next build" not in rendered
    assert "Private exposure note" not in rendered
    assert "Private signal note" not in rendered
    assert "https://private.example/exposure" not in rendered
    assert "Private pivot reason" not in rendered
    assert "Private pivot outcome" not in rendered
