from __future__ import annotations

import pytest

from betfolio.domain import ValidationError


def test_create_and_update_bet(service):
    bet = service.create_bet("Launch Radar")

    assert bet["slug"] == "launch-radar"
    assert bet["stage"] == "problem"
    assert bet["audience"] == ""

    updated = service.update_bet(
        "launch-radar",
        audience="solo founders",
        pain="launching into silence",
        price_hypothesis="$19/mo",
        primary_channel="direct-outreach",
        next_marketing_action="DM 20 builders",
    )

    assert updated["audience"] == "solo founders"
    assert updated["primary_channel"] == "direct-outreach"


def test_stage_gate_blocks_build_without_market_evidence(service):
    service.create_bet("Quiet Builder")

    with pytest.raises(ValidationError) as exc:
        service.advance_stage("quiet-builder", "tiny-build")

    assert "price_hypothesis" in exc.value.missing
    assert "primary_channel" in exc.value.missing
    assert "exposure evidence" in exc.value.missing


def test_stage_gate_allows_build_after_required_evidence(service):
    service.create_bet("Launch Radar")
    service.update_bet(
        "launch-radar",
        audience="solo founders",
        pain="launching into silence",
        price_hypothesis="$19/mo",
        primary_channel="direct-outreach",
        next_marketing_action="DM 20 builders",
        build_budget=8,
    )
    service.log_exposure("launch-radar", channel="direct-outreach")

    advanced = service.advance_stage("launch-radar", "tiny-build")

    assert advanced["stage"] == "tiny-build"


def test_log_exposure_updates_last_exposure(service):
    service.create_bet("Exposure Test")
    result = service.log_exposure("exposure-test", channel="reddit", count=3)

    assert result["exposure"]["channel"] == "reddit"
    assert result["bet"]["last_exposure_at"] is not None


def test_revenue_signal_defaults_to_high(service):
    service.create_bet("Paid Signal")
    result = service.record_signal("paid-signal", kind="revenue", value="$10")

    assert result["signal"]["weight"] == "high"


def test_decision_updates_status(service):
    service.create_bet("Maybe Kill")
    result = service.decide_bet("maybe-kill", decision_type="kill", reason="No replies")

    assert result["decision"]["decision_type"] == "kill"
    assert result["bet"]["status"] == "closed"
    assert result["bet"]["stage"] == "decision"


def test_default_playbooks_are_seeded(service):
    playbooks = service.list_playbooks()

    assert len(playbooks) >= 3
    assert {playbook["name"] for playbook in playbooks} >= {
        "Cold DM Validation",
        "Free Utility SEO",
        "Build-in-Public Launch",
    }
